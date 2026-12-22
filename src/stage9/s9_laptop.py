#!/usr/bin/env python3
"""Stage 9: the laptop part (D158). Runs where the archive is, on CPython with the standard library and numpy; it
installs nothing and extracts nothing. Stage 8's frozen reader (s8_read.py with a0_structure.py, a0_cellnames.py,
a0_read.py and a0_processed.py) checks the archive's size and SHA-256 against the manifest before anything is read,
and each of the 54 processed module files as it is read, straight from the zip. A mismatch prints a line starting
STOP: and ends with exit code 3 before anything is written.

Usage:
  python -I s9_laptop.py --archive ZIP --manifest manifest_files.csv --table5 table5_test_matrix.csv
                         --calibration calibration.csv --out OUT_DIR

Writes, only once every test has been read, derived numbers only: windows.csv (one row a cell a test a window),
cells.csv (one row a cell a test), tests.csv (one row a test), run.json. No column of the dataset is written whole.
"""
import argparse
import csv
import json
import os
import platform
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(os.path.dirname(HERE), "stage8")):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)
import s8_read as RD                                       # noqa: E402  (Stage 8, frozen)
import s8_test as TS                                       # noqa: E402
import s9_windows as W                                     # noqa: E402


def table5(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(l for l in f if not l.startswith("#"))]
    return {"M%s_%s_%s_R%s_T%s" % (r["module_no"], r["chemistry"], r["ageing"], r["r_int_mohm"], r["temp_c"]): r
            for r in rows}


def cal_rms(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {int(r["sensor"]): float(r["rms_A"]) for r in csv.DictReader(f)}


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: "" if v is None else repr(float(v)) if isinstance(v, float) else v for k, v in r.items()})


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("archive", "manifest", "table5", "calibration", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args(argv)
    t0 = time.time()
    arc = RD.Archive(a.archive, a.manifest)
    known, rms = table5(a.table5), cal_rms(a.calibration)
    tests, cells, windows = [], [], []
    for m in arc.processed():
        label = m.rsplit("/", 1)[-1][:-4]
        if label not in known:
            raise RD.Stop("%s is not in Table 5" % label)
        r = known[label]
        cols = RD.processed_table(arc.read(m), label)
        test, cs, rows = W.analyse(cols, int(r["module_no"]), rms)
        del cols
        tests.append(dict({"label": label, "number": int(r["test_no"])}, **test))
        cells += [dict({"label": label, "cell": r["pos%d" % c["position"]]}, **c) for c in cs]
        windows += [dict({"label": label, "cell": r["pos%d" % x["position"]]}, **x) for x in rows]
        print("%s: %d rows read" % (label, test["rows"]), flush=True)
    if len(tests) != 54:
        raise RD.Stop("%d processed module files, not 54" % len(tests))
    os.makedirs(a.out, exist_ok=True)
    for name, rows in (("tests.csv", tests), ("cells.csv", cells), ("windows.csv", windows)):
        write(os.path.join(a.out, name), rows)
    nbytes, _, _ = RD.read_manifest(a.manifest)
    with open(os.path.join(a.out, "run.json"), "w", encoding="utf-8") as f:
        json.dump({"archive_bytes": nbytes, "tests": len(tests), "python": sys.version, "numpy": np.__version__,
                   "platform": platform.platform(), "seconds": round(time.time() - t0, 1)}, f, indent=1)
    print("%d tests written in %.0f s" % (len(tests), time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RD.Stop, TS.Stop) as err:
        print("STOP: %s" % err, flush=True)
        sys.exit(3)
