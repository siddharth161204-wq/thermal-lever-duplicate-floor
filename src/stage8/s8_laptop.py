#!/usr/bin/env python3
"""Stage 8: the laptop part of the study's analysis (verification/stage8/SPEC.md sections 1 to 6, 8 and 11).

Runs where the archive is, on CPython with the standard library, numpy and scipy only; installs nothing and extracts
nothing. Checks the archive against the manifest first (a mismatch prints a line starting STOP: and exits with 3
before anything is written), then reads the 54 processed module files, the 39 C/20 files and, where the archive has
them, the 54 raw files, each straight from the zip and checked against its manifest row.

Usage:
  python -I s8_laptop.py --archive ZIP --manifest manifest_files.csv --table5 table5_test_matrix.csv
                         --calibration calibration.csv --out OUT_DIR [--only LABEL ...] [--no-raw]

Writes in OUT_DIR, derived numbers only: laptop.json (every number, full precision), tests.csv (one row a test),
cells.csv (one row a cell a test), raw_check.csv (the currents' check), figure_series.csv (60 s bins of the rises
and the spread through the cycle of M1_NMC_Unaged_R0_T10, _T25 and _T40) and run.json (inputs, versions, times).
No column of the dataset is written whole.
"""
import argparse
import csv
import json
import os
import platform
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s8_read as RD                # noqa: E402
import s8_test as TS                # noqa: E402

FIGURE = ("M1_NMC_Unaged_R0_T10", "M1_NMC_Unaged_R0_T25", "M1_NMC_Unaged_R0_T40")


def table5(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(l for l in f if not l.startswith("#"))]


def label_of(r):
    return "M%s_%s_%s_R%s_T%s" % (r["module_no"], r["chemistry"], r["ageing"], r["r_int_mohm"], r["temp_c"])


def calibration(path):
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[int(r["sensor"])] = {k: float(r[k]) for k in ("slope_A_per_V", "intercept_A", "ratio_slope_A",
                                                                "ratio_intercept_A", "rms_A")}
    return out


def flat(prefix, d, out):
    for k, v in d.items():
        if isinstance(v, dict):
            flat(prefix + k + "/", v, out)
        elif isinstance(v, list):
            out[prefix + k] = json.dumps(v)
        else:
            out[prefix + k] = v
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--table5", required=True)
    ap.add_argument("--calibration", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--no-raw", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    try:
        arc = RD.Archive(a.archive, a.manifest)
    except RD.Stop as err:
        print("STOP: %s" % err, flush=True)
        return 3
    rows = {label_of(r): r for r in table5(a.table5)}
    cal = calibration(a.calibration)
    os.makedirs(a.out, exist_ok=True)
    curves = {}
    for name in arc.ocv():
        cell = name.rsplit("/", 1)[-1][len("OCVDis_"):-4]
        if cell in curves:
            print("STOP: two C/20 files for %s" % cell, flush=True)
            return 3
        curves[cell] = TS.ocv_curve(RD.ocv_file(arc.read(name), cell))
    raws = {} if a.no_raw else {m.rsplit("/", 1)[-1][:-5]: m for m in arc.raw()}
    tests, figure, rawrows = {}, [], []
    for m in arc.processed():
        label = m.rsplit("/", 1)[-1][:-4]
        if a.only and label not in a.only:
            continue
        if label not in rows:
            print("STOP: %s is not in Table 5" % label, flush=True)
            return 3
        r = rows[label]
        cells = [r["pos%d" % i] for i in (1, 2, 3, 4)]
        missing = [c for c in cells if c not in curves]
        if missing:
            print("STOP: %s: no C/20 file for %s" % (label, missing), flush=True)
            return 3
        cols = RD.processed_table(arc.read(m), label)
        raw = RD.raw_sheet(arc.read(raws[label]), label) if label in raws else None
        test, cs, extra = TS.analyse(cols, r, [curves[c] for c in cells], cal, figure=label in FIGURE, raw=raw)
        del cols, raw
        test["number"] = int(r["test_no"])
        test["module"], test["chemistry"], test["ageing"] = int(r["module_no"]), r["chemistry"], r["ageing"]
        test["R_mohm"], test["T_C"] = int(r["r_int_mohm"]), int(r["temp_c"])
        test["raw_status"] = extra.get("raw_status", {"status": "no raw file read"})["status"]
        test["cells"] = cs
        tests[label] = test
        for row in extra.get("figure", []):
            figure.append([label] + row)
        for row in extra.get("raw", []):
            rawrows.append(dict(label=label, **row))
        print("%s: %d rows, S_mean %.4f K, currents %s" % (label, test["rows"], test["S_mean_K"],
                                                           "usable" if test["currents"]["usable"] else "unusable"),
              flush=True)
    with open(os.path.join(a.out, "laptop.json"), "w", encoding="utf-8") as f:
        json.dump({"tests": tests, "curves": {c: {"points": int(q.size), "Q_end_Ah": float(q[-1]),
                                                  "U_first_V": float(u[0]), "U_last_V": float(u[-1]),
                                                  "contiguous": ok} for c, (q, u, ok) in curves.items()}},
                  f, indent=0, sort_keys=True)
    trow = [flat("", {k: v for k, v in t.items() if k != "cells"}, {"label": l}) for l, t in sorted(tests.items())]
    crow = []
    for l, t in sorted(tests.items()):
        for i, c in enumerate(t["cells"]):
            crow.append(flat("", c, {"label": l, "position": i + 1}))
    for name, data in (("tests.csv", trow), ("cells.csv", crow), ("raw_check.csv", rawrows)):
        keys = []
        for d in data:
            for k in d:
                if k not in keys:
                    keys.append(k)
        with open(os.path.join(a.out, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for d in data:
                w.writerow({k: repr(v) if isinstance(v, float) else v for k, v in d.items()})
    with open(os.path.join(a.out, "figure_series.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label", "cycle_time_s", "theta_1_K", "theta_2_K", "theta_3_K", "theta_4_K", "S_K"])
        for row in figure:
            w.writerow([row[0]] + [repr(float(x)) for x in row[1:]])
    import scipy
    nbytes, sha = RD.sha256_file(a.archive)
    with open(os.path.join(a.out, "run.json"), "w", encoding="utf-8") as f:
        json.dump({"archive_bytes": nbytes, "archive_sha256": sha, "tests": len(tests), "c20_files": len(curves),
                   "raw_files_read": sum(1 for t in tests.values() if t["raw_status"] != "no raw file read"),
                   "python": sys.version, "numpy": np.__version__, "scipy": scipy.__version__,
                   "platform": platform.platform(), "seconds": round(time.time() - t0, 1)}, f, indent=1)
    print("%d tests written to %s in %.0f s" % (len(tests), a.out, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RD.Stop, TS.Stop) as err:
        print("STOP: %s" % err, flush=True)
        sys.exit(3)
