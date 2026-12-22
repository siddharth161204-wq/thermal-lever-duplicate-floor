#!/usr/bin/env python3
"""Stage 9, the independent recomputation, the part that runs where the archive is (verification/stage9/SPEC.md,
sections 1 and 2).

Written from that SPEC, DECISIONS.md D107, D118, D126, D131 and D150 to D159, predictions_stage9.md and
verification/stage8/SPEC.md alone; the study's own Stage 9 code was not seen. The archive's reader, the manifest check,
the steps, the temperatures and the currents are those of Stage 8's independent code (ind8_laptop.py, frozen),
imported unchanged. It is looked for beside this file first, then in ../../stage8/independent/, so that all files may
lie flat in one folder. It needs numpy and, through ind8_laptop.py, scipy; nothing is installed.

Usage:
  python -I ind9_laptop.py --archive ZIP --manifest MANIFEST_CSV --table5 CSV --calibration CSV --out DIR [--workers N]

One process and one thread unless --workers asks for more (at most 4). Before anything else is read, the archive's
size and SHA-256 are checked against the manifest's first line; each processed file's are checked as it is read. A
mismatch prints a line starting "STOP:", exits with code 3 and writes nothing. A file that does not fit the
definitions (test time that decreases, a broken step, a value that is not finite) prints the same and exits with
code 2, again with nothing written.

Written into --out after all 54 files have been read, derived numbers only, floats with repr:
  ind9_tests.csv     one row a test:   F, the flags, the windows' lengths
  ind9_cells.csv     one row a cell a test:   rest reading, scatter, the channel's zero
  ind9_windows.csv   one row a cell a test a window:   the two means, the effective length, the rests' part of a weight
  ind9_run.json      hashes, versions, time
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"

import argparse
import csv
import json
import platform
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor

sys.dont_write_bytecode = True          # nothing is left beside the frozen files
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(os.path.dirname(os.path.dirname(HERE)), "stage8", "independent")):
    if os.path.isfile(os.path.join(_p, "ind8_laptop.py")):
        if _p not in sys.path:
            sys.path.insert(0, _p)
        break
else:
    raise SystemExit("ind8_laptop.py (Stage 8's independent code) is needed beside this file")

import numpy as np

import ind8_laptop as I8

Stop = I8.Stop

# SPEC 2.2: each window as runs of whole steps, (first step, last step)
RUNS = {"cycle": ((2, 8),), "discharge": ((5, 5),), "charge_after": ((7, 8),), "charges": ((2, 3), (7, 8)),
        "loaded": ((2, 3), (5, 5), (7, 8)), "repeated": ((5, 8),)}
WEIGHTED = ("throughput_own", "throughput_module")
WINDOWS = tuple(RUNS) + WEIGHTED
WEIGHT_RUN = (2, 8)
REST_STEPS = (4, 6)


# ================================================================================================ integrals and windows
def integral(y, t):
    """The trapezoidal integral of y over t, both along the rows."""
    return float(np.dot(0.5 * (y[1:] + y[:-1]), t[1:] - t[:-1]))


def rows_of(st, first, last):
    """SPEC 2.2: every row from the first step's first to the last step's last."""
    return slice(st[first].start, st[last].stop)


def plain_mean(x, t, runs):
    """SPEC 2.3: the runs' integrals summed over the runs' lengths summed. runs: slices."""
    length = sum(float(t[r.stop - 1] - t[r.start]) for r in runs)
    return sum(integral(x[r], t[r]) for r in runs) / length


def runs_length(t, runs):
    return sum(float(t[r.stop - 1] - t[r.start]) for r in runs)


def weighted(xs, w, t, run, rests):
    """SPEC 2.4: the weighted means of the series xs, the effective length and the rests' part of the weight."""
    ww, tt = w[run], t[run]
    whole = integral(ww, tt)
    if not whole > 0:
        raise Stop(2, "a weight whose integral over the cycle is not above zero")
    means = [integral(ww * x[run], tt) / whole for x in xs]
    return means, whole ** 2 / integral(ww * ww, tt), sum(integral(w[r], t[r]) for r in rests) / whole


# ================================================================================================ one test
def test_numbers(col, module, cal):
    """Everything of SPEC section 2 for one test's fifteen columns."""
    for nm in I8.COLUMNS:
        if not np.all(np.isfinite(col[nm])):
            raise Stop(2, "a value of %s is not finite" % nm)
    t = col["Test_Times"]
    st = I8.steps_of(col["Step_Index"], col["Cycle_Index"], t)
    if any(st[k].stop != st[k + 1].start for k in range(1, 8)):
        raise Stop(2, "the eight steps do not follow one another in the file's order")
    tem = I8.temperatures(t, col, st)
    cur = I8.currents(t, col, st, module, cal)
    Ta = col["Ambient_TemperatureC"]
    cor = [tem["theta"][:, i] for i in range(4)]
    unc = [col["TemperatureC_Cell_%d" % (i + 1)] - Ta for i in range(4)]
    out = {"F_K": tem["F_K"], "settled_rises": tem["settled_rises"], "flag_registered": cur["flag_registered"],
           "usable": cur["usable"], "rest_ambient_C": tem["rest_ambient_C"], "k": cur["k"],
           "rest_C": tem["rest_C"], "scatter_K": tem["scatter_K"], "zero_A": cur["zero_A"], "length_s": {},
           "windows": {}}
    for name, spans in RUNS.items():
        runs = [rows_of(st, a, b) for a, b in spans]
        length = runs_length(t, runs)
        if not length > 0:
            raise Stop(2, "window %s has no length in time" % name)
        out["length_s"][name] = length
        out["windows"][name] = [{"cor": plain_mean(cor[i], t, runs), "unc": plain_mean(unc[i], t, runs),
                                 "effective_s": length, "rest_part": None} for i in range(4)]
    run = rows_of(st, *WEIGHT_RUN)
    rests = [st[k] for k in REST_STEPS]
    for name in WEIGHTED:
        out["length_s"][name] = runs_length(t, [run])
        cells = []
        for i in range(4):
            if name == "throughput_own" and not cur["usable"]:
                cells.append({"cor": None, "unc": None, "effective_s": None, "rest_part": None})
                continue
            w = np.abs(cur["Ip"][:, i]) if name == "throughput_own" else np.abs(col["CurrentA"])
            (c, u), eff, part = weighted((cor[i], unc[i]), w, t, run, rests)
            cells.append({"cor": c, "unc": u, "effective_s": eff, "rest_part": part})
        out["windows"][name] = cells
    return out


def one_file(job):
    """One processed file, read from the zip and checked against its row (SPEC 1.1). Runs in a worker or in place."""
    try:
        with zipfile.ZipFile(job["archive"]) as zf:
            blob = I8.read_entry(zf, job["entry"], job["manifest"])
        res = test_numbers(I8.read_table_columns(blob), job["module"], job["cal"])
        res.update({k: job[k] for k in ("label", "number", "module", "chemistry", "ageing", "r_mohm", "temp_c")})
        return {"ok": True, "result": res}
    except Stop as e:
        return {"ok": False, "code": e.code, "msg": "%s: %s" % (job["label"], e.msg)}


# ================================================================================================ the run
def jobs_of(names, archive, manifest, table5, cal):
    """The 54 processed files, each matched to its row of Table 5 by its label (Stage 8's SPEC 1.2)."""
    found = sorted(x for x in names if "3_Module_level_experiments/Processed_data/" in x and x.endswith(".mat"))
    if len(found) != 54:
        raise Stop(2, "expected 54 processed module files, found %d" % len(found))
    jobs, used = [], set()
    for x in found:
        if x not in manifest:
            raise Stop(3, "entry not in the manifest: %s" % x)
        label = x.rsplit("/", 1)[1][:-4]
        m = I8.LABEL.match(label)
        if not m:
            raise Stop(2, "unexpected processed file name: %s" % label)
        want = (int(m["module"]), m["chem"], m["age"], int(m["r"]), int(m["T"]))
        hit = [r for r in table5 if (int(r["module_no"]), r["chemistry"], r["ageing"], int(r["r_int_mohm"]),
                                     int(r["temp_c"])) == want]
        if len(hit) != 1 or hit[0]["test_no"] in used:
            raise Stop(2, "%s does not match one row of Table 5" % label)
        used.add(hit[0]["test_no"])
        jobs.append({"archive": archive, "entry": x, "manifest": {x: manifest[x]}, "cal": cal, "label": label,
                     "number": int(hit[0]["test_no"]), "module": want[0], "chemistry": want[1], "ageing": want[2],
                     "r_mohm": want[3], "temp_c": want[4]})
    return jobs


def run(args):
    t0 = time.time()
    want_bytes, want_sha, manifest = I8.load_manifest(args.manifest)
    n, h = I8.sha_file(args.archive)
    if n != want_bytes or h != want_sha:
        raise Stop(3, "the archive differs from the manifest: %d bytes, sha256 %s" % (n, h))
    table5, cal = I8.load_table5(args.table5), I8.load_cal(args.calibration)
    with zipfile.ZipFile(args.archive) as zf:
        jobs = jobs_of(zf.namelist(), args.archive, manifest, table5, cal)
    workers = max(1, min(4, args.workers))
    results = []
    if workers == 1:
        for j in jobs:
            results.append(one_file(j))
            if not results[-1]["ok"]:
                break
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(one_file, jobs))
    bad = [r for r in results if not r["ok"]]
    if bad:
        raise Stop(max(r["code"] for r in bad), "; ".join(r["msg"] for r in bad))
    tests = sorted((r["result"] for r in results), key=lambda r: r["number"])
    write(args.out, tests)
    meta = {"spec": "verification/stage9/SPEC.md", "archive_bytes": n, "archive_sha256": h, "files_read": len(tests),
            "manifest_sha256": I8.sha_file(args.manifest)[1], "table5_sha256": I8.sha_file(args.table5)[1],
            "calibration_sha256": I8.sha_file(args.calibration)[1], "code_sha256": I8.sha_file(__file__)[1],
            "ind8_laptop_sha256": I8.sha_file(I8.__file__)[1], "python": platform.python_version(),
            "numpy": np.__version__, "scipy": I8.scipy.__version__, "workers": workers,
            "seconds": round(time.time() - t0, 3)}
    with open(os.path.join(args.out, "ind9_run.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1, sort_keys=True)
    return meta


def write(out, tests):
    os.makedirs(out, exist_ok=True)

    def table(name, head, rows):
        with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(head)
            w.writerows([[x if isinstance(x, str) else I8.fmt(x) for x in r] for r in rows])

    keys = ["number", "module", "chemistry", "ageing", "r_mohm", "temp_c", "F_K", "settled_rises", "flag_registered",
            "usable", "k", "rest_ambient_C"]
    table("ind9_tests.csv", ["label"] + keys + ["length_s_" + w for w in WINDOWS],
          [[r["label"]] + [r[k] for k in keys] + [r["length_s"][w] for w in WINDOWS] for r in tests])
    table("ind9_cells.csv", ["label", "position", "rest_C", "scatter_K", "zero_A"],
          [[r["label"], i + 1, r["rest_C"][i], r["scatter_K"][i], r["zero_A"][i]] for r in tests for i in range(4)])
    table("ind9_windows.csv", ["label", "window", "position", "mean_corrected_K", "mean_uncorrected_K", "effective_s",
                               "rest_part"],
          [[r["label"], w, i + 1] + [r["windows"][w][i][k] for k in ("cor", "unc", "effective_s", "rest_part")]
           for r in tests for w in WINDOWS for i in range(4)])


def main():
    ap = argparse.ArgumentParser(description="Stage 9, the independent recomputation: the part where the archive is")
    for a in ("--archive", "--manifest", "--table5", "--calibration", "--out"):
        ap.add_argument(a, required=True)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    try:
        meta = run(args)
    except Stop as e:
        print("STOP: " + e.msg, flush=True)
        sys.exit(e.code)
    print("done: %d processed files, %.1f s" % (meta["files_read"], meta["seconds"]))


if __name__ == "__main__":
    main()
