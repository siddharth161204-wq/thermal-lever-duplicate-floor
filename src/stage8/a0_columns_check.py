#!/usr/bin/env python3
"""Stage 8, Part A0: what the columns pass returned, read back and put into one results file.

Usage:  python3 src/stage8/a0_columns_check.py FOLDER [OUT.json]

FOLDER holds processed/tests.csv, raw/tests.csv, compare.csv and the two steps.csv as a0_processed.py, a0_read.py
and a0_compare.py wrote them where the archive is (DECISIONS, D124). Each file is named by its size and SHA-256, so
the result says which files it was made from. Then, as they come and with nothing judged: the number of tests, the
range of their rows, the number of steps a test, the sampling, whether the two sources' tables agree, and the
comparison of the processed file's kept columns against the raw file's, row against row. Of the steps: whether the
two sources' steps tables are equal byte for byte; for each step in the order it comes, across the tests, its
index and cycle, its duration, samples, currents and voltages, and for a step with no current its durations
counted by the minute; and by the ambient of the test's label, the step's duration and the ambient thermocouple's
mean, extremes and range within the step.
"""
import csv
import hashlib
import json
import os
import re
import statistics
import sys

FILES = ("processed/tests.csv", "raw/tests.csv", "compare.csv")
STEPS = ("processed/steps.csv", "raw/steps.csv")
RANGED = ("samples", "current_mean_A", "current_first_A", "current_last_A", "voltage_start_V", "voltage_end_V")
COLS = ("test_time_s", "step_index", "cycle_index", "voltage_V", "current_A", "ambient_C")


def table(path):
    return list(csv.DictReader(open(path, newline="", encoding="utf-8")))


def span(v, middle=False):
    out = {"smallest": min(v), "largest": max(v)}
    if middle:
        out = {"smallest": min(v), "median": statistics.median(v), "largest": max(v)}
    return out


def one_step(S):
    """One step in the order it comes, across the tests that have it."""
    dur = [float(s["t_end_s"]) - float(s["t_start_s"]) for s in S]
    out = {"tests": len(S), "step_index": sorted({int(s["step_index"]) for s in S}),
           "cycle_index": sorted({int(s["cycle_index"]) for s in S}), "duration_s": span(dur, True)}
    for k in RANGED:
        out[k] = span([(int if k == "samples" else float)(s[k]) for s in S])
    if all(float(s[k]) == 0.0 for s in S for k in ("current_mean_A", "current_first_A", "current_last_A")):
        mins = [round(d / 60.0) for d in dur]
        out["duration_min_counted"] = {str(m): mins.count(m) for m in sorted(set(mins))}
    return out


def one_step_by_ambient(S):
    dur = [float(s["t_end_s"]) - float(s["t_start_s"]) for s in S]
    return {"tests": len(S), "duration_s": span(dur, True),
            "ambient_mean_C": span([float(s["ambient_mean_C"]) for s in S]),
            "ambient_min_C": min(float(s["ambient_min_C"]) for s in S),
            "ambient_max_C": max(float(s["ambient_max_C"]) for s in S),
            "ambient_range_in_step_C": span([float(s["ambient_max_C"]) - float(s["ambient_min_C"]) for s in S], True)}


def steps(folder, P):
    """What the steps tables say, as they come. P is the processed tests table, for the count of steps a test."""
    a, b = (open(os.path.join(folder, *f.split("/")), "rb").read() for f in STEPS)
    S = table(os.path.join(folder, *STEPS[0].split("/")))
    res = {"steps_tables_equal": a == b}
    counted = {}
    for s in S:
        counted[s["label"]] = counted.get(s["label"], 0) + 1
    res["tests_whose_steps_differ_from_their_table"] = sorted(
        p["label"] for p in P if counted.get(p["label"], 0) != int(p["steps"]))
    orders = sorted({int(s["order"]) for s in S})
    res["steps"] = {str(k): one_step([s for s in S if int(s["order"]) == k]) for k in orders}
    amb = {}
    for s in S:
        m = re.search(r"_T(\d+)$", s["label"])
        amb.setdefault(m.group(1) if m else "not in the label", []).append(s)
    res["steps_by_ambient"] = {T: {str(k): one_step_by_ambient([s for s in L if int(s["order"]) == k])
                                   for k in orders if any(int(s["order"]) == k for s in L)}
                               for T, L in sorted(amb.items(), key=lambda x: (len(x[0]), x[0]))}
    return res


def check(folder):
    res = {"files": {}}
    for f in FILES + STEPS:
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
    res.update(steps(folder, P))
    return res


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: python3 a0_columns_check.py FOLDER [OUT.json]")
    out = check(sys.argv[1])
    if len(sys.argv) == 3:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
