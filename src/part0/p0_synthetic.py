#!/usr/bin/env python3
"""Part 0 of Brief 39 (D135): checks of the Part 0 code on a made-up archive with planted answers.

Usage: python3 -I src/part0/p0_synthetic.py WORK_DIR

Builds Stage 8's made-up archive (tests/stage8_fixture.py, without raw files), adds made-up pulse files
HPPC_MultiSine_<cell>.mat for Y1 and the nineteen P-numbered cells, each with planted 10 s discharge and charge
pulses of known resistance and decoys that D135 (3) must not take (a 6 minute discharge, a 10 s pulse without 60 s
at rest before it, an unsteady 10 s stretch), writes a new manifest, and runs p0_laptop.py on it. Checks:
  1. every planted discharge pulse found, no decoy taken (nor a charge pulse with 40 s at rest before it), R10 and
     R0 equal to the planted values;
  2. each cell's capacity equals its made-up C/20 curve's;
  3. the recomputed shares equal the fixture's planted shares;
  4. the ladder's shares at one instant equal those of a separate nodal analysis of the same circuit, and the
     simulated shares over a discharge equal, within 2e-4, the exact solution of the linear case (matrix exponential);
  5. the rule of D135 (6) on planted cases;
  6. a wrong archive stops the run with exit code 3.
Nothing here comes from the dataset. Ends with ALL CHECKS PASSED or the failures.
"""
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(ROOT, "src", "stage8"))
import stage8_fixture as FX            # noqa: E402
import stage8_a0_synthetic as SY       # noqa: E402
import p0_laptop as PL                 # noqa: E402
import p0_verdict as PV                # noqa: E402

FAILS, COUNT = [], [0]


def check(name, ok, detail=""):
    COUNT[0] += 1
    if not ok:
        FAILS.append("%s %s" % (name, detail))


def planted_R(cell):
    return 0.020 + 0.0005 * (sum(ord(c) for c in cell) % 23) + (0.010 if cell == "Y1" else 0.0)


def hppc_mat(cell):
    """Rows every 1 s. Ten blocks: 3,600 s rest, a 10 s discharge pulse (11 rows at 2 A x 2.4), 40 s rest, a 10 s
    charge pulse (0.75 of it), 60 s rest, a 360 s discharge at 4.85 A. Decoys: a 10 s pulse 30 s after the 6 minute
    discharge (no 60 s at rest before it), and an unsteady 10 s stretch after 3,600 s of rest at the end."""
    R = planted_R(cell)
    t, I, V, K = [], [], [], []
    tt, ocv, step = 0.0, 4.18, 1

    def add(n, cur, volt, k):
        nonlocal tt
        for _ in range(n):
            t.append(tt); I.append(cur); V.append(volt); K.append(k)
            tt += 1.0
    Ip = 4.8
    for b in range(10):
        add(3600, 0.0, ocv, step); step += 1
        add(11, -Ip, ocv - R * Ip, step); step += 1          # discharge negative in this made-up file
        add(40, 0.0, ocv, step); step += 1
        add(11, 0.75 * Ip, ocv + R * 0.75 * Ip, step); step += 1
        add(60, 0.0, ocv, step); step += 1
        add(361, -4.85, ocv - 0.05, step); step += 1
        ocv -= 0.1
        add(30, 0.0, ocv, step); step += 1
        add(11, -Ip, ocv - 0.5, step); step += 1             # decoy: only 30 s at rest before it
    add(3600, 0.0, ocv, step); step += 1
    for j in range(11):
        add(1, -(1.0 + 0.5 * (j % 3)), ocv - 0.03, step)      # decoy: unsteady
    step += 1
    add(100, 0.0, ocv, step)
    n = len(t)
    return SY.mat_file([SY.dbl("TimeData", n, 1, t), SY.dbl("CurrentData", n, 1, I), SY.dbl("VoltageData", n, 1, V),
                        SY.dbl("StepIndex", n, 1, [float(k) for k in K]), SY.dbl("CycleIndex", n, 1, [1.0] * n),
                        SY.dbl("TempData", n, 1, [23.0] * n)])


def hppc_folder(cell):
    if cell in ("Y1", "GS3"):
        return FX.TOP + "1_Single_cell_characterisation/Aged_cells/HPPC_MS/"
    return FX.TOP + "1_Single_cell_characterisation/NMC_cells/HPPC_MS/"


def build(work):
    arc = os.path.join(work, "archive")
    FX.build(arc, raw=False)
    z = os.path.join(arc, "archive.zip")
    with zipfile.ZipFile(z, "a", zipfile.ZIP_DEFLATED) as zf:
        for c in PL.CELLS:
            zf.writestr(hppc_folder(c) + "HPPC_MultiSine_%s.mat" % c, hppc_mat(c))
    blob = open(z, "rb").read()
    rows = []
    with zipfile.ZipFile(z) as zf:
        for i in zf.infolist():
            data = zf.read(i.filename)
            rows.append([i.filename, len(data), hashlib.sha256(data).hexdigest()])
    with open(os.path.join(arc, "manifest_files.csv"), "w", newline="") as f:
        f.write("# zip=archive.zip; bytes=%d; sha256=%s; manifest_created=synthetic\n" % (len(blob), hashlib.sha256(blob).hexdigest()))
        w = csv.writer(f)
        w.writerow(["path", "bytes", "sha256"])
        for r in sorted(rows):
            w.writerow(r)
    return arc


def nodal(U, r_cells, R, Im):
    """A separate formulation: node potentials of both rails, terminal at position 1's side; returns cell currents."""
    # unknowns: p1..p4 (0..3), n1..n4 (4..7), T+ (8); T- = 0
    G = np.zeros((9, 9))
    b = np.zeros(9)

    def res(a, c, g):
        for x, y in ((a, c), (c, a)):
            if x is not None:
                G[x, x] += g
                if y is not None:
                    G[x, y] -= g
    res(8, 0, 1.0 / R)
    res(None, 4, 1.0 / R)
    for k in range(3):
        res(k, k + 1, 1.0 / R)
        res(4 + k, 4 + k + 1, 1.0 / R)
    for k in range(4):                     # cell k: emf U_k from n_k to p_k through r_k; current into p_k
        g = 1.0 / r_cells[k]
        G[k, k] += g; G[k, 4 + k] -= g; b[k] += g * U[k]
        G[4 + k, 4 + k] += g; G[4 + k, k] -= g; b[4 + k] -= g * U[k]
    b[8] -= Im                             # the load draws I_m out of T+
    x = np.linalg.solve(G, b)
    return np.array([(U[k] - (x[k] - x[4 + k])) / r_cells[k] for k in range(4)]), x[8]


def main(work):
    if os.path.exists(work):
        shutil.rmtree(work)
    arc = build(work)
    out = os.path.join(work, "out")
    cmd = [sys.executable, "-I", os.path.join(HERE, "p0_laptop.py"), "--archive", os.path.join(arc, "archive.zip"),
           "--manifest", os.path.join(arc, "manifest_files.csv"),
           "--table5", os.path.join(ROOT, "inputs", "piombo2024", "table5_test_matrix.csv"),
           "--calibration", os.path.join(ROOT, "results", "stage8_a0_ambient_calibration", "calibration.csv"),
           "--out", out]
    p = subprocess.run(cmd, capture_output=True, text=True)
    check("exit 0", p.returncode == 0, (p.stdout + p.stderr)[-3000:])
    if p.returncode != 0:
        return finish()
    L = json.load(open(os.path.join(out, "p0_laptop.json")))
    truth = json.load(open(os.path.join(arc, "truth.json")))["tests"]
    # 1 and 2
    for c in PL.CELLS:
        cc = L["cells"][c]
        R = planted_R(c)
        check(c + " 10 discharge pulses", cc["n_discharge_pulses"] == 10, str(cc["n_discharge_pulses"]))
        check(c + " no charge pulse (40 s at rest before each)", cc["n_charge_pulses"] == 0, str(cc["n_charge_pulses"]))
        check(c + " R10", abs(cc["R10_dis_ohm"] - R) < 1e-12, "%r %r" % (cc["R10_dis_ohm"], R))
        check(c + " R0", abs(cc["R0_dis_ohm"] - R) < 1e-12)
        check(c + " no decoy", all(abs(p["I_A"] - 4.8) < 1e-12 for p in cc["pulses"]))
        u0, sl = FX.ocv_curve(c)
        q_end = (FX.C20 * (10.0 * 7299 - 10.0 * 5) - 0.5 * FX.C20 * 0) / 3600.0
        check(c + " Q_end", abs(cc["Q_end_Ah"] - q_end) < 1e-9, "%r %r" % (cc["Q_end_Ah"], q_end))
    # 3
    for k, t in L["tests"].items():
        tr = truth[t["label"]]
        if "share" in tr:
            check(t["label"] + " recomputed shares", max(abs(a - b) for a, b in zip(t["recomputed_shares"], tr["share"])) < 1e-9)
        check(t["label"] + " V_rest", abs(t["V_rest_V"] - FX.V_REST) < 1e-9)
    check("16 substitutes", len(L["tests"]["32"]["substitutes"]) == 16)
    # 4: one instant, against the nodal analysis, at every resistance level
    rng = np.random.default_rng(20261221)
    for lvl in (0, 1, 3):
        for _ in range(5):
            Rc = 0.02 + 0.02 * rng.random(4)
            U = 3.6 + 0.05 * rng.random(4)
            Im = 14.55
            x = np.linalg.solve(PL.ladder_matrix(Rc, lvl), np.concatenate([U, [Im]]))
            In, Vt = nodal(U, Rc + FX.R_C, PL.TS.R_OHM[lvl], Im)
            check("nodal currents %d" % lvl, np.max(np.abs(x[:4] - In)) < 1e-9, str(np.max(np.abs(x[:4] - In))))
            check("nodal voltage %d" % lvl, abs(x[4] - Vt) < 1e-9)
        st = PL.static_shares([0.03] * 4, lvl)
        In, _ = nodal(np.zeros(4), np.array([0.03] * 4) + FX.R_C, PL.TS.R_OHM[lvl], 1.0)
        check("static %d" % lvl, np.max(np.abs(np.array(st) - In / In.sum())) < 1e-12)
    # 4: over a discharge, the linear case against the exact solution
    from scipy.linalg import expm
    sl = 0.28
    for lvl in (1, 3):
        Rc = np.array([0.025, 0.027, 0.024, 0.035])
        u0 = np.array([4.19, 4.195, 4.188, 4.17])
        Qc = np.linspace(0.0, 7.0, 701)
        curves = [(Qc, u - sl * Qc) for u in u0]
        q0 = np.array([0.3, 0.25, 0.33, 0.2])
        T = 4400.0
        tg = np.arange(0.0, T + 1e-9, 5.0)
        Im = 14.55
        sh, held = PL.simulate(tg, np.full(tg.size, Im), curves, q0, Rc, lvl)
        # exact: dz/dt = A z + c from the nodal map I = P U + p Im
        P = np.column_stack([nodal(np.eye(4)[j], Rc + FX.R_C, PL.TS.R_OHM[lvl], 0.0)[0] for j in range(4)])
        pI = nodal(np.zeros(4), Rc + FX.R_C, PL.TS.R_OHM[lvl], 1.0)[0]
        A = -sl * P / 3600.0
        c = (P @ u0 + pI * Im) / 3600.0
        Mx = np.zeros((5, 5)); Mx[:4, :4] = A; Mx[:4, 4] = c
        zT = (expm(Mx * T) @ np.concatenate([q0, [1.0]]))[:4]
        ex = (zT - q0) / (zT - q0).sum()
        check("exact shares %d" % lvl, np.max(np.abs(np.array(sh) - ex)) < 2e-4, str(np.max(np.abs(np.array(sh) - ex))))
        check("no held rows %d" % lvl, held == 0)
    # 5: the rule
    v = PV.verdict(0.2372, 0.2380, 0.2500, 0.0075, 0.002)
    check("rule Y1", v["verdict"] == "Y1 in position 4", str(v))
    v = PV.verdict(0.2490, 0.2380, 0.2500, 0.0075, 0.002)
    check("rule fresh", v["verdict"] == "a fresh cell in position 4", str(v))
    v = PV.verdict(0.2372, 0.2380, 0.2440, 0.0075, 0.002)
    check("rule bar w", v["verdict"] == "not decided", str(v))
    v = PV.verdict(0.2372, 0.2380, 0.2500, 0.0075, 0.007)
    check("rule bar 2e", v["verdict"] == "not decided", str(v))
    # 6: a wrong archive
    bad = os.path.join(work, "bad.zip")
    shutil.copy(os.path.join(arc, "archive.zip"), bad)
    with open(bad, "ab") as f:
        f.write(b"x")
    cmd2 = list(cmd)
    cmd2[cmd2.index("--archive") + 1] = bad
    cmd2[cmd2.index("--out") + 1] = os.path.join(work, "out_bad")
    p = subprocess.run(cmd2, capture_output=True, text=True)
    check("wrong archive stops", p.returncode == 3 and "STOP" in p.stdout, p.stdout[-500:])
    return finish()


def finish():
    print("%d checks, %d failed" % (COUNT[0], len(FAILS)))
    for f in FAILS[:40]:
        print("FAIL", f)
    print("ALL CHECKS PASSED" if not FAILS else "FAILURES")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    raise SystemExit(main(sys.argv[1]))
