#!/usr/bin/env python3
"""Stage 8, Part A0: what the calibration and ambient pass returned, read back and put into one results file.

Usage:  python3 src/stage8/a0_ambient_check.py FOLDER [OUT.json]

FOLDER holds calibration.csv and ambient_tests.csv, and ambient_steps.csv if it came, as a0_calibration.py and
a0_ambient.py wrote them where the archive is (DECISIONS, D127). Each file that is there is named by its size and
SHA-256, so the result says which files it was made from. Then, as they come and with nothing judged:

of the calibration, for each of the eight Hall sensors its module and position, its rows, the range of its current,
its supply voltage, the straight line of the current on the output and the scatter about it, and the scatter about
the line of the current on the output divided by the supply voltage; for each module the root sum of squares of
its four sensors' scatter about the first line and three times it (D118 (7)); and which of the two forms leaves
the smaller scatter, sensor by sensor (a tie is counted with the first form);

of the ambient thermocouple, the tests by the ambient of their label; for every measure of ambient_tests.csv, by
that ambient and over all tests, how many tests have it, its smallest, median and largest value, in how many tests
it is above and below zero, and which tests hold the smallest and the largest; and of the first rest, the mean
over its last ten minutes less the mean over the ten minutes before, with the tests in which that difference is
larger in size than 0.05 K (D118 (2)'s tolerance; a difference within 1e-9 K of the tolerance is not counted as
beyond it, the table being written to seven digits), and their number at each ambient.

No cell temperature and no branch current of a module test is in any of these files.
"""
import csv
import hashlib
import json
import math
import os
import re
import statistics
import sys

FILES = ("calibration.csv", "ambient_tests.csv")
MAY_COME = ("ambient_steps.csv",)
SENSOR = ("rows", "slope_A_per_V", "intercept_A", "rms_A", "largest_abs_A", "ratio_rms_A", "supply_mean_V", "supply_sd_V",
          "current_min_A", "current_max_A")
TOLERANCE_K = 0.05
ROUNDING_K = 1e-9
FORMS = ("current_on_output", "current_on_output_over_supply")


def table(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def named(folder, name):
    raw = open(os.path.join(folder, name), "rb").read()
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def spread(pairs):
    """Of (value, label) pairs: how many tests have the measure, its smallest, median and largest value, in how many
    tests it is above and below zero, and the tests that hold the smallest and the largest (of equal values, the
    first label in order)."""
    v = sorted((float(x), lab) for x, lab in pairs if x not in ("", None))
    if not v:
        return {"tests": 0}
    top = max(v, key=lambda q: (q[0], [-ord(c) for c in q[1]]))
    return {"tests": len(v), "smallest": v[0][0], "median": statistics.median(q[0] for q in v), "largest": top[0],
            "above_zero": sum(q[0] > 0.0 for q in v), "below_zero": sum(q[0] < 0.0 for q in v),
            "smallest_in": v[0][1], "largest_in": top[1]}


def calibration(rows):
    if len(rows) != 8 or sorted(int(r["sensor"]) for r in rows) != list(range(1, 9)):
        raise SystemExit("STOP: the calibration table does not hold the eight sensors 1 to 8, each once (%d rows)" % len(rows))
    by, modules, smaller = {}, {}, {k: [] for k in FORMS}
    for r in sorted(rows, key=lambda r: int(r["sensor"])):
        k, m, p = int(r["sensor"]), int(r["module"]), int(r["position"])
        if (m, p) != ((1, k) if k <= 4 else (2, k - 4)):
            raise SystemExit("STOP: sensor %d is given module %d, position %d" % (k, m, p))
        d = {"module": m, "position": p}
        for c in SENSOR:
            d[c] = int(r[c]) if c == "rows" else float(r[c])
        by[str(k)] = d
        modules.setdefault(str(m), []).append(k)
        smaller[FORMS[1] if d["ratio_rms_A"] < d["rms_A"] else FORMS[0]].append(k)
    out = {}
    for m, S in sorted(modules.items()):
        rss = math.sqrt(sum(by[str(k)]["rms_A"] ** 2 for k in S))
        out[m] = {"sensors": S, "root_sum_of_squares_A": rss, "tolerance_A": 3.0 * rss}
    return {"sensors": len(by), "by_sensor": by, "modules": out, "sensors_with_smaller_scatter": smaller}


def ambient(rows):
    if not rows:
        raise SystemExit("STOP: the ambient table holds no test")
    head = [c for c in rows[0] if c != "label"]
    groups = {}
    for r in rows:
        m = re.search(r"_T(\d+)$", r["label"])
        if not m:
            raise SystemExit("STOP: no ambient at the end of the label %r" % r["label"])
        groups.setdefault(m.group(1), []).append(r)
    order = sorted(groups, key=int)
    diff = [(float(r["r1_last600_mean_C"]) - float(r["r1_before600_mean_C"]), r["label"]) for r in rows]
    first = spread(diff)
    beyond = sorted(lab for d, lab in diff if abs(d) > TOLERANCE_K + ROUNDING_K)
    first["tolerance_K"] = TOLERANCE_K
    first["tests_beyond_the_tolerance"] = beyond
    first["tests_beyond_the_tolerance_by_ambient"] = {T: sum(r["label"] in beyond for r in groups[T]) for T in order}
    return {"tests": len(rows), "tests_by_ambient": {T: len(groups[T]) for T in order},
            "by_ambient": {T: {c: spread([(r[c], r["label"]) for r in groups[T]]) for c in head} for T in order},
            "all": {c: spread([(r[c], r["label"]) for r in rows]) for c in head},
            "first_rest_last_ten_minutes_less_the_ten_before_K": first}


def check(folder):
    for name in FILES:
        if not os.path.isfile(os.path.join(folder, name)):
            raise SystemExit("STOP: %s is not in %s" % (name, folder))
    files = {name: named(folder, name) for name in FILES + MAY_COME if os.path.isfile(os.path.join(folder, name))}
    return {"files": files, "calibration": calibration(table(os.path.join(folder, "calibration.csv"))),
            "ambient": ambient(table(os.path.join(folder, "ambient_tests.csv")))}


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: python3 src/stage8/a0_ambient_check.py FOLDER [OUT.json]")
    out = check(sys.argv[1])
    if len(sys.argv) == 3:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
