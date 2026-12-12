#!/usr/bin/env python3
"""Stage 8, Part A0: the kept columns of each module test, the processed file's against the raw file's.

Standard library only; meant to run where the two passes wrote their series:
  python -I a0_compare.py OUT_PROCESSED OUT_RAW COMPARE.csv

For each test that both a0_processed.py and a0_read.py wrote, row against row in the files' own order: the number
of rows in each, and for the test time, the step and cycle indices, the module's voltage, its total current and
the ambient thermocouple, the largest absolute difference and the number of rows that differ at all. Where the two
files have different numbers of rows, the rows compared are the leading ones they share, and that is said. Nothing
is judged here: the numbers are written as they come. Only the series the two passes kept are opened, so no cell
temperature and no branch current is read.
"""
import csv
import gzip
import os
import sys

COLS = ("test_time_s", "step_index", "cycle_index", "voltage_V", "current_A", "ambient_C")


def series(path):
    with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        head = next(rd)
        ix = [head.index(c) for c in COLS]
        return [[float(r[i]) for i in ix] for r in rd]


def compare(a, b):
    n = min(len(a), len(b))
    out = {"rows_processed": len(a), "rows_raw": len(b), "rows_compared": n}
    for k, c in enumerate(COLS):
        d = [abs(a[i][k] - b[i][k]) for i in range(n)]
        out["max_abs_diff_" + c] = max(d) if d else float("nan")
        out["rows_that_differ_" + c] = sum(1 for x in d if x != 0.0)
    return out


def main(dir_p, dir_r, out_csv):
    sp, sr = os.path.join(dir_p, "series"), os.path.join(dir_r, "series")
    labels_p = {f[:-7] for f in os.listdir(sp) if f.endswith(".csv.gz")}
    labels_r = {f[:-7] for f in os.listdir(sr) if f.endswith(".csv.gz")}
    rows = []
    for label in sorted(labels_p & labels_r):
        c = compare(series(os.path.join(sp, label + ".csv.gz")), series(os.path.join(sr, label + ".csv.gz")))
        rows.append(dict(label=label, **c))
        print("%s: %d and %d rows; largest differences: voltage %.3g V, current %.3g A, ambient %.3g" % (
            label, c["rows_processed"], c["rows_raw"], c["max_abs_diff_voltage_V"], c["max_abs_diff_current_A"],
            c["max_abs_diff_ambient_C"]), flush=True)
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        names = ["label", "rows_processed", "rows_raw", "rows_compared"] + \
                [p + c for c in COLS for p in ("max_abs_diff_", "rows_that_differ_")]
        w = csv.DictWriter(f, fieldnames=names)
        w.writeheader()
        for r in rows:
            w.writerow({k: (("%.10g" % v) if isinstance(v, float) else v) for k, v in r.items()})
    print("%d tests compared; only in the processed pass: %d; only in the raw pass: %d" % (
        len(rows), len(labels_p - labels_r), len(labels_r - labels_p)))
    return 0 if rows else 1


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: python -I a0_compare.py OUT_PROCESSED OUT_RAW COMPARE.csv")
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3]))
