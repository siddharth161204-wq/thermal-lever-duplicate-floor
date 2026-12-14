#!/usr/bin/env python3
"""Stage 8, Part A0: the ambient thermocouple's course within the steps of each module test.

Reads the series the columns pass left where the archive is (series/<test>.csv.gz, written by a0_processed.py
from the processed files, the registered source; DECISIONS, D124), and of them the test time, the step and cycle
indices and the ambient thermocouple, by the name of the column. It opens no other column and does not open the
archive. Standard library only:  python -I a0_ambient.py SERIES_DIR OUT_DIR

Why: the steps table gives the ambient's extremes within a step, 0.5 to 3.8 K apart in the discharge and in the
rest after it (D126 (5)), and not whether the ambient cycles, drifts or holds single readings apart. The
registered rise takes the ambient's reading sample by sample (D118 (3)). This pass describes the ambient and
fixes nothing.

Every test must have the eight steps with step index 1 to 8 in turn (D126 (3)): 1 the first rest, 4 the rest
before the discharge, 5 the discharge, 6 the rest after it. For a step or a window, over its samples as they come
(plain means, not weighted by time): the mean, the standard deviation, the extremes, the 5th and 95th percentile
(the value at rank ceil(p n) of the sorted readings), the straight line fitted by least squares against the test
time and its change over the stretch (its slope times the stretch's length; times 600 s for a window of ten
minutes, as D118 (2) has it), the standard deviation about that line, the correlation of neighbouring residuals
(near 1 for a smooth course, near 0 for scatter), the number of cycles (half the number of times the residual
passes beyond half its standard deviation on the side opposite to its last such passage) and the period they
give, the largest change from one sample to the next, and the smallest difference between two distinct readings.
The windows: the last ten minutes of a rest (the 600 s that end at its last sample), the ten minutes before them
in the first rest, and the rest after the discharge from 1,200 s after the discharge's last sample to its end
(D118 (1), (2), (6) and (10)).

Writes, in OUT_DIR: ambient_steps.csv (one line a step and a test) and ambient_tests.csv (one line a test: the
windows, the discharge and the rest after it), to seven significant digits.
"""
import csv
import glob
import gzip
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a0_read as RD                # noqa: E402  (Stop)

COLS = ("test_time_s", "step_index", "cycle_index", "ambient_C")
STEPS = list(range(1, 9))
TINY = 1e-9                         # a scatter below this, in kelvin, is rounding and is not described
STEP_HEAD = ("samples", "duration_s", "mean_C", "sd_K", "min_C", "max_C", "p05_C", "p95_C", "line_change_K",
             "sd_about_line_K", "ac1", "cycles", "period_s", "largest_jump_K", "resolution_K")
PART = ("mean_C", "sd_K", "line_change_K", "sd_about_line_K", "ac1", "cycles", "period_s", "largest_jump_K", "p05_p95_K")
TEST_HEAD = ["r1_last600_mean_C", "r1_before600_mean_C", "r1_last600_sd_K", "r1_last600_line_change_K", "r1_resolution_K",
             "r2_last600_mean_C", "r2_last600_sd_K"] + ["dis_" + k for k in PART] + ["r3_" + k for k in PART] + \
            ["r3_last600_samples", "r3_last600_mean_C", "r3_last600_sd_K", "r3_last600_line_change_K",
             "r3_from1200_samples", "r3_from1200_mean_C", "r3_from1200_sd_K", "r3_from1200_line_change_K",
             "r3_from1200_sd_about_line_K", "r3_from1200_cycles"]


def read_series(path, label):
    """The wanted columns of one series, as lists of numbers."""
    with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        head = next(rd, None)
        if head is None or any(c not in head for c in COLS):
            raise RD.Stop("%s: the series lacks one of %s" % (label, ", ".join(COLS)))
        ix = [head.index(c) for c in COLS]
        out = [[] for _ in COLS]
        for row in rd:
            for k, j in enumerate(ix):
                out[k].append(float(row[j]))
    if not out[0]:
        raise RD.Stop("%s: an empty series" % label)
    return out


def segments(step, cycle, label):
    """(first row, one past the last row) of each step, the steps being 1 to 8 in turn."""
    seg, start = [], 0
    for i in range(1, len(step) + 1):
        if i == len(step) or (cycle[i], step[i]) != (cycle[start], step[start]):
            seg.append((start, i))
            start = i
    found = [int(step[a]) for a, _ in seg]
    if found != STEPS:
        raise RD.Stop("%s: its steps are %s, not 1 to 8 in turn" % (label, found))
    return seg


def describe(t, y, length=None):
    """What the docstring lists, for one stretch. length: the stretch's length for the line's change (its own if None)."""
    n = len(y)
    mean = math.fsum(y) / n
    dur = t[-1] - t[0]
    mt = math.fsum(t) / n
    stt = math.fsum((a - mt) ** 2 for a in t)
    slope = math.fsum((a - mt) * (b - mean) for a, b in zip(t, y)) / stt if stt > 0.0 else 0.0
    res = [b - mean - slope * (a - mt) for a, b in zip(t, y)]
    ss = math.fsum(r * r for r in res)
    sd_line = math.sqrt(ss / n)
    srt = sorted(y)
    d = {"samples": n, "duration_s": dur, "mean_C": mean, "sd_K": math.sqrt(math.fsum((b - mean) ** 2 for b in y) / n),
         "min_C": srt[0], "max_C": srt[-1], "p05_C": srt[max(0, math.ceil(0.05 * n) - 1)], "p95_C": srt[max(0, math.ceil(0.95 * n) - 1)],
         "line_change_K": slope * (dur if length is None else length), "sd_about_line_K": sd_line,
         "ac1": None, "cycles": 0, "period_s": None,
         "largest_jump_K": max((abs(b - a) for a, b in zip(y, y[1:])), default=0.0), "resolution_K": None}
    d["p05_p95_K"] = d["p95_C"] - d["p05_C"]
    steps = [b - a for a, b in zip(srt, srt[1:]) if b > a]
    if steps:
        d["resolution_K"] = min(steps)
    if sd_line > TINY:
        d["ac1"] = math.fsum(a * b for a, b in zip(res, res[1:])) / ss
        side, passes = 0, 0
        for r in res:
            now = 1 if r > 0.5 * sd_line else (-1 if r < -0.5 * sd_line else 0)
            if now and now != side:
                passes += 1
                side = now
        d["cycles"] = passes / 2.0
        if passes:
            d["period_s"] = dur / d["cycles"]
    return d


def window(t, y, lo, hi, length=None):
    """The samples with lo < test time <= hi."""
    pick = [i for i, a in enumerate(t) if lo < a <= hi]
    if len(pick) < 2:
        raise RD.Stop("a window of fewer than two samples")
    return describe([t[i] for i in pick], [y[i] for i in pick], length)


def one(label, t, step, cycle, amb):
    seg = segments(step, cycle, label)
    S = [describe(t[a:b], amb[a:b]) for a, b in seg]
    for d, (a, _) in zip(S, seg):
        d["step_index"] = int(step[a])
    end = {k: t[b - 1] for k, (a, b) in zip(STEPS, seg)}
    first = {k: t[a] for k, (a, b) in zip(STEPS, seg)}
    if end[1] - first[1] < 1200.0:
        raise RD.Stop("%s: a first rest of %.0f s, shorter than the two windows of ten minutes" % (label, end[1] - first[1]))
    if end[6] - end[5] <= 1200.0:
        raise RD.Stop("%s: the rest after the discharge ends within 1,200 s of the discharge's end" % label)
    r1 = window(t, amb, end[1] - 600.0, end[1], 600.0)
    r0 = window(t, amb, end[1] - 1200.0, end[1] - 600.0, 600.0)
    r2 = window(t, amb, end[4] - 600.0, end[4], 600.0)
    r3 = window(t, amb, end[6] - 600.0, end[6], 600.0)
    a6, b6 = seg[5]
    lo = end[5] + 1200.0
    pick = [i for i in range(a6, b6) if t[i] >= lo]
    cool = describe([t[i] for i in pick], [amb[i] for i in pick])
    T = {"r1_last600_mean_C": r1["mean_C"], "r1_before600_mean_C": r0["mean_C"], "r1_last600_sd_K": r1["sd_K"],
         "r1_last600_line_change_K": r1["line_change_K"], "r1_resolution_K": S[0]["resolution_K"],
         "r2_last600_mean_C": r2["mean_C"], "r2_last600_sd_K": r2["sd_K"],
         "r3_last600_samples": r3["samples"], "r3_last600_mean_C": r3["mean_C"], "r3_last600_sd_K": r3["sd_K"],
         "r3_last600_line_change_K": r3["line_change_K"],
         "r3_from1200_samples": cool["samples"], "r3_from1200_mean_C": cool["mean_C"], "r3_from1200_sd_K": cool["sd_K"],
         "r3_from1200_line_change_K": cool["line_change_K"], "r3_from1200_sd_about_line_K": cool["sd_about_line_K"],
         "r3_from1200_cycles": cool["cycles"]}
    for name, d in (("dis_", S[4]), ("r3_", S[5])):
        for k in PART:
            T[name + k] = d[k]
    return S, T


def g7(x):
    if x is None:
        return ""
    return ("%d" % x) if isinstance(x, int) else ("%.7g" % x)


def main(series_dir, out_dir):
    files = sorted(glob.glob(os.path.join(series_dir, "*.csv.gz")))
    if not files:
        raise RD.Stop("no series found in %s" % series_dir)
    os.makedirs(out_dir, exist_ok=True)
    steps, tests = [], []
    for path in files:
        label = os.path.basename(path)[:-len(".csv.gz")]
        t, step, cycle, amb = read_series(path, label)
        S, T = one(label, t, step, cycle, amb)
        steps.append((label, S))
        tests.append((label, T))
        print("%s: %d samples" % (label, len(t)), flush=True)
    with open(os.path.join(out_dir, "ambient_steps.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(("label", "order", "step_index") + STEP_HEAD)
        for label, S in steps:
            for k, d in enumerate(S, 1):
                w.writerow([label, k, d["step_index"]] + [g7(d[c]) for c in STEP_HEAD])
    with open(os.path.join(out_dir, "ambient_tests.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label"] + TEST_HEAD)
        for label, T in tests:
            w.writerow([label] + [g7(T[c]) for c in TEST_HEAD])
    print("%d tests read" % len(tests))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python -I a0_ambient.py SERIES_DIR OUT_DIR")
    try:
        sys.exit(main(sys.argv[1], sys.argv[2]))
    except RD.Stop as err:
        print("STOP: %s" % err, file=sys.stderr)
        sys.exit(2)
