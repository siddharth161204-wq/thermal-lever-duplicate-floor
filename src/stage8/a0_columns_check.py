#!/usr/bin/env python3
"""Stage 8, Part A0: what the columns pass returned, read back and put into one results file.

Usage:  python3 src/stage8/a0_columns_check.py FOLDER [OUT.json]

FOLDER holds processed/tests.csv, raw/tests.csv and compare.csv as a0_processed.py, a0_read.py and a0_compare.py
wrote them where the archive is (DECISIONS, D124). Each file is named by its size and SHA-256, so the result says
which files it was made from. Then, as they come and with nothing judged: the number of tests, the range of their
rows, the number of steps a test, the sampling, whether the two sources' tables agree, and the comparison of the
processed file's kept columns against the raw file's, row against row.
"""
import csv
import hashlib
import json
import os
import sys

FILES = ("processed/tests.csv", "raw/tests.csv", "compare.csv")
COLS = ("test_time_s", "step_index", "cycle_index", "voltage_V", "current_A", "ambient_C")


def table(path):
    return list(csv.DictReader(open(path, newline="", encoding="utf-8")))


def check(folder):
    res = {"files": {}}
    for f in FILES:
        raw = open(os.path.join(folder, *f.split("/")), "rb").read()
        res["files"][f] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    P, R, C = (table(os.path.join(folder, *f.split("/"))) for f in FILES)
    rows = [int(p["rows"]) for p in P]
    res["tests"] = len(P)
    res["rows"] = {"smallest": min(rows), "largest": max(rows)}
    by_steps = {}
    for p in P:
        by_steps.setdefault(p["steps"], []).append(p["label"])
    usual = max(by_steps, key=lambda k: len(by_steps[k]))
    res["steps_a_test"] = {k: (len(v) if k == usual else sorted(v)) for k, v in sorted(by_steps.items())}
    strip = [[{k: v for k, v in x.items() if k != "columns_not_kept"} for x in T] for T in (P, R)]
    res["processed_and_raw_tables_agree"] = strip[0] == strip[1]
    res["columns_not_kept"] = {"processed": sorted({int(p["columns_not_kept"]) for p in P}),
                               "raw": sorted({int(r["columns_not_kept"]) for r in R})}
    small = [float(p["sampling_smallest_s"]) for p in P]
    large = [float(p["sampling_largest_s"]) for p in P]
    res["sampling"] = {"median_s": sorted({float(p["sampling_median_s"]) for p in P}),
                       "smallest_s": {"smallest": min(small), "largest": max(small)},
                       "largest_s": {"smallest": min(large), "largest": max(large)},
                       "tests_with_a_step_of_2_s_or_more": sorted(p["label"] for p in P if float(p["sampling_largest_s"]) >= 2.0)}
    first = [float(p["test_time_first_s"]) for p in P]
    last = [float(p["test_time_last_s"]) for p in P]
    res["test_time_s"] = {"first": {"smallest": min(first), "largest": max(first)},
                          "last": {"smallest": min(last), "largest": max(last)}}
    seen = {c["label"] for c in C}
    res["compare"] = {
        "tests": len(C), "tests_not_compared": sorted(p["label"] for p in P if p["label"] not in seen),
        "tests_with_unequal_rows": sorted(c["label"] for c in C if not c["rows_processed"] == c["rows_raw"] == c["rows_compared"]),
        "tests_with_any_difference": sorted(c["label"] for c in C if any(
            float(c["max_abs_diff_" + k]) != 0.0 or int(c["rows_that_differ_" + k]) != 0 for k in COLS)),
        "largest_abs_diff": {k: max(float(c["max_abs_diff_" + k]) for c in C) for k in COLS}}
    return res


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: python3 a0_columns_check.py FOLDER [OUT.json]")
    out = check(sys.argv[1])
    if len(sys.argv) == 3:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
