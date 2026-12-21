#!/usr/bin/env python3
"""Part 0 of Brief 39 (DECISIONS.md D135): test 32's position 4, the laptop part. Post hoc throughout.

Runs where the archive of doi:10.17632/zh58byr53c.2 is, on CPython with the standard library, numpy and scipy only;
installs nothing and extracts nothing. The archive and every entry read are checked against the manifest with
Stage 8's reader (src/stage8/s8_read.py, unchanged); a mismatch prints a line starting STOP: and exits with 3.

Reads: the C/20 files (OCVDis_<cell>.mat) and the pulse files (HPPC_MultiSine_<cell>.mat) of Y1 and the nineteen
P-numbered cells; the processed files of the six NMC tests at 25 C (tests 3, 27, 28, 32, 53, 54).

Computes (D135): each cell's capacity from its C/20 curve (Stage 8's ocv_curve, unchanged) and its resistance from
its 10 s discharge pulses (D135 (3)); for each of the six tests, the four shares of throughput recomputed with Stage
8's code (a check against results/stage8_tests.csv) and the shares that the ladder's circuit gives with the cells'
own curves and resistances (D135 (4)); for test 32, the same with each of the sixteen other P-numbered cells in
position 4 in place of Y1; and beside, the static divider of the resistances alone.

Usage:
  python -I p0_laptop.py --archive ZIP --manifest manifest_files.csv --table5 table5_test_matrix.csv
                         --calibration calibration.csv --out OUT_DIR

Writes in OUT_DIR, derived numbers only: p0_laptop.json (every number) and p0_run.json (inputs, versions, times).
No column of the dataset is written whole.
"""
import argparse
import csv
import io
import json
import os
import platform
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "..", "stage8")):
    if os.path.isdir(p):
        sys.path.insert(0, p)
import s8_read as RD                # noqa: E402  (unchanged, Stage 8)
import s8_test as TS                # noqa: E402  (unchanged, Stage 8)

TESTS = (3, 27, 28, 32, 53, 54)                 # D135 (5): the six NMC tests at 25 C
NMC = ["P%d" % i for i in range(2, 21)]
CELLS = NMC + ["Y1"]
REST_A, PULSE_A = 0.05, 0.2                     # D135 (3)
DUR_LO, DUR_HI, REST_BEFORE_S, STEADY = 8.0, 12.0, 60.0, 0.05


class Stop(Exception):
    pass


def table5(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(l for l in f if not l.startswith("#"))]


def label_of(r):
    return "M%s_%s_%s_R%s_T%s" % (r["module_no"], r["chemistry"], r["ageing"], r["r_int_mohm"], r["temp_c"])


def calibration(path):
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[int(r["sensor"])] = float(r["rms_A"])
    return out


def hppc_file(data, label):
    import scipy.io
    m = scipy.io.loadmat(io.BytesIO(data))
    out = {}
    for k in ("TimeData", "CurrentData", "VoltageData", "StepIndex"):
        if k not in m:
            raise Stop("%s: no %s" % (label, k))
        out[k] = np.asarray(m[k], dtype=float).ravel()
    n = out["TimeData"].size
    if any(v.size != n for v in out.values()):
        raise Stop("%s: the columns differ in length" % label)
    if np.any(np.diff(out["TimeData"]) < 0):
        raise Stop("%s: the time decreases" % label)
    return out


def step_table(f):
    """Each run of one StepIndex: index, duration, mean current, first and last voltage (derived; D135 (3))."""
    k, t, I, V = f["StepIndex"], f["TimeData"], f["CurrentData"], f["VoltageData"]
    cut = np.concatenate([[0], np.where(np.diff(k) != 0)[0] + 1, [k.size]])
    out = []
    for a, b in zip(cut[:-1], cut[1:]):
        out.append([int(k[a]), float(t[b - 1] - t[a]), float(np.mean(I[a:b])), float(V[a]), float(V[b - 1]),
                    int(b - a)])
    return out


def pulses(f):
    """D135 (3): the 10 s pulses, each preceded by 60 s at rest, and their resistances."""
    t, I, V = f["TimeData"], f["CurrentData"], f["VoltageData"]
    a = np.abs(I)
    on = a > PULSE_A
    cut = np.concatenate([[0], np.where(np.diff(on.astype(int)) != 0)[0] + 1, [on.size]])
    out = []
    for s, e in zip(cut[:-1], cut[1:]):
        if not on[s] or s == 0:
            continue
        dur = t[e - 1] - t[s]
        if not (DUR_LO <= dur <= DUR_HI):
            continue
        before = np.where((t >= t[s] - REST_BEFORE_S) & (t < t[s]))[0]
        if before.size < 2 or np.any(a[before] > REST_A) or t[s] - t[before[0]] < REST_BEFORE_S - 2.0:
            continue
        inner = a[s + 1:e - 1] if e - s > 2 else a[s:e]
        Ip = float(np.median(a[s:e]))
        if inner.size and (inner.max() - inner.min()) > STEADY * Ip:
            continue
        v0, v1, vf = float(V[s - 1]), float(V[e - 1]), float(V[s])
        kind = "discharge" if v1 < v0 else "charge"
        out.append({"t_start_s": float(t[s]), "duration_s": float(dur), "I_A": Ip, "V_before_V": v0,
                    "V_end_V": v1, "kind": kind, "R10_ohm": abs(v0 - v1) / Ip, "R0_ohm": abs(v0 - vf) / float(a[s])})
    return out


def ladder_matrix(R_cells, r_level):
    """D135 (4): A I + V_m 1 = U, with A[k,l] = (R_k + R_c) delta_kl + 2 R min(k,l) (SPEC 5.4), and sum I = I_m."""
    R = TS.R_OHM[r_level]
    M = np.zeros((5, 5))
    for k in range(4):
        for l in range(4):
            M[k, l] = 2.0 * R * min(k + 1, l + 1) + ((R_cells[k] + TS.R_C) if k == l else 0.0)
        M[k, 4] = 1.0
        M[4, k] = 1.0
    return M


def simulate(t, Im, curves, q0, R_cells, r_level):
    """D135 (4): explicit steps over the recorded discharge rows; returns the four shares and the rows held."""
    M = ladder_matrix(R_cells, r_level)
    Minv = np.linalg.inv(M)
    z = np.array(q0, dtype=float)
    Ik = np.empty((t.size, 4))
    held = 0
    for j in range(t.size):
        U = np.array([np.interp(z[i], curves[i][0], curves[i][1]) for i in range(4)])
        held += int(np.count_nonzero([(z[i] < curves[i][0][0]) or (z[i] > curves[i][0][-1]) for i in range(4)]))
        x = Minv @ np.concatenate([U, [Im[j]]])
        Ik[j] = x[:4]
        if j + 1 < t.size:
            z = z + Ik[j] * (t[j + 1] - t[j]) / 3600.0
    thr = np.array([np.trapezoid(Ik[:, i], t) for i in range(4)])
    return (thr / thr.sum()).tolist(), held


def static_shares(R_cells, r_level):
    """D135 (4), beside: the resistances alone, every cell at one open-circuit voltage."""
    x = np.linalg.solve(ladder_matrix(R_cells, r_level), np.array([0.0, 0.0, 0.0, 0.0, 1.0]))
    return (x[:4] / x[:4].sum()).tolist()


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("archive", "manifest", "table5", "calibration", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args(argv)
    t0 = time.time()
    arc = RD.Archive(a.archive, a.manifest)
    rows = {int(r["test_no"]): r for r in table5(a.table5)}
    cal = calibration(a.calibration)
    os.makedirs(a.out, exist_ok=True)
    names = {}
    for n in arc.names:
        base = n.rsplit("/", 1)[-1]
        if "/1_Single_cell_characterisation/" in n and base.lower().endswith(".mat"):
            for pre in ("OCVDis_", "HPPC_MultiSine_"):
                if base.startswith(pre):
                    key = (pre, base[len(pre):-4])
                    if key in names:
                        raise Stop("two files for %s%s" % key)
                    names[key] = n
    cells, curves = {}, {}
    for c in CELLS:
        for pre in ("OCVDis_", "HPPC_MultiSine_"):
            if (pre, c) not in names:
                raise Stop("no %s file for %s" % (pre, c))
        Q, U, contiguous = TS.ocv_curve(RD.ocv_file(arc.read(names[("OCVDis_", c)]), c))
        curves[c] = (Q, U)
        f = hppc_file(arc.read(names[("HPPC_MultiSine_", c)]), c)
        ps = pulses(f)
        dis = [p["R10_ohm"] for p in ps if p["kind"] == "discharge"]
        chg = [p["R10_ohm"] for p in ps if p["kind"] == "charge"]
        cells[c] = {"Q_end_Ah": float(Q[-1]), "curve_contiguous": contiguous, "steps": step_table(f), "pulses": ps,
                    "n_discharge_pulses": len(dis), "n_charge_pulses": len(chg),
                    "R10_dis_ohm": float(np.median(dis)) if dis else None,
                    "R10_chg_ohm": float(np.median(chg)) if chg else None,
                    "R0_dis_ohm": float(np.median([p["R0_ohm"] for p in ps if p["kind"] == "discharge"])) if dis else None}
        print("%s: Q %.4f Ah, %d discharge and %d charge pulses, R10 %s" % (
            c, Q[-1], len(dis), len(chg), "%.5f ohm" % cells[c]["R10_dis_ohm"] if dis else "none"), flush=True)
    short = [c for c in CELLS if cells[c]["n_discharge_pulses"] < 5]
    if short:
        with open(os.path.join(a.out, "p0_laptop.json"), "w", encoding="utf-8") as f:
            json.dump({"cells": cells, "tests": {}, "stopped": "fewer than five discharge pulses: %s" % short},
                      f, indent=0, sort_keys=True)
        raise Stop("fewer than five discharge pulses found for %s (D135 (3)); the step tables are in "
                   "p0_laptop.json" % short)
    R10 = {c: cells[c]["R10_dis_ohm"] for c in CELLS}
    procs = {n.rsplit("/", 1)[-1][:-4]: n for n in arc.processed()}
    tests = {}
    for tn in TESTS:
        r = rows[tn]
        lab = label_of(r)
        if lab not in procs:
            raise Stop("no processed file for %s" % lab)
        cols = RD.processed_table(arc.read(procs[lab]), lab)
        st = TS.steps_of(cols)
        tc, cc, _ = TS.currents(cols, st, int(r["module_no"]), cal)
        t = cols["Test_Times"]
        d = np.arange(st[5].start, st[5].stop)
        Im = -cols["CurrentA"][d]
        w4 = TS.last_ten(t, st[4])
        V_rest = TS.tmean(cols["VoltageV"][w4], t[w4])
        lvl = int(r["r_int_mohm"])
        four = [r["pos%d" % i] for i in (1, 2, 3, 4)]

        def run(cs):
            q0 = [TS.q_start(V_rest, *curves[c]) for c in cs]
            sh, held = simulate(t[d], Im, [curves[c] for c in cs], q0, [R10[c] for c in cs], lvl)
            return {"cells": cs, "Q0_Ah": q0, "shares": sh, "held_cell_rows": held,
                    "static_shares": static_shares([R10[c] for c in cs], lvl)}
        res = {"number": tn, "label": lab, "R_mohm": lvl, "V_rest_V": V_rest, "discharge_s": float(t[d][-1] - t[d][0]),
               "Im_mean_A": TS.tmean(Im, t[d]), "recomputed_shares": [c.get("share_registered") for c in cc],
               "flag_registered": tc["flag_registered"], "as_recorded": run(four)}
        if tn == 32:
            res["substitutes"] = {s: run(four[:3] + [s]) for s in NMC if s not in four}
        tests[str(tn)] = res
        print("%s: recorded share 4 %.5f, simulated %.5f" % (lab, res["recomputed_shares"][3],
                                                              res["as_recorded"]["shares"][3]), flush=True)
        del cols
    with open(os.path.join(a.out, "p0_laptop.json"), "w", encoding="utf-8") as f:
        json.dump({"cells": cells, "tests": tests}, f, indent=0, sort_keys=True)
    import scipy
    nbytes, sha = RD.sha256_file(a.archive)
    with open(os.path.join(a.out, "p0_run.json"), "w", encoding="utf-8") as f:
        json.dump({"archive_bytes": nbytes, "archive_sha256": sha, "python": sys.version, "numpy": np.__version__,
                   "scipy": scipy.__version__, "platform": platform.platform(),
                   "seconds": round(time.time() - t0, 1)}, f, indent=1)
    print("Part 0 written to %s in %.0f s" % (a.out, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RD.Stop, TS.Stop, Stop) as err:
        print("STOP: %s" % err, flush=True)
        sys.exit(3)
