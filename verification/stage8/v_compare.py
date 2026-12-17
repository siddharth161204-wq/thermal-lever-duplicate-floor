#!/usr/bin/env python3
"""Stage 8, check V2: the study's results file and the independent recomputation's, set side by side by the classes
of verification/stage8/SPEC.md section 10 (D112's lesson: what is simulated is judged within the spread of repeated
runs of each code, everything else exactly).

Usage:
  python3 -I verification/stage8/v_compare.py MAIN.json IND.json [--main-reps DIR --ind-reps DIR] [--out REPORT.json]

Classes, by key:
  fitted   (1e-6 relative): the time constants and their intervals, the loss coefficients, their medians and P9's value;
  fe       (1e-6 relative): Part B's resolved numbers, its ratios and their medians, and P10's values;
  analytic (1e-9 relative): Part C's analytic shares and v_T;
  simulated: every other Part C number (compared to 1e-9 first; where they differ, within three standard deviations
             of the difference over the replicate runs in --main-reps and --ind-reps, each a folder of results files
             written with --replicate r --partc-only; with no replicates given, a difference is reported as
             unresolved and counts as a failure);
  exact    (1e-9 relative, 1e-12 absolute at zero; equality for what is not a number): everything else.
Only keys both files write are compared; keys one writes and the other does not are listed. meta/ keys are skipped.
A failure of any comparison is a strike on V2 (SPEC 10.6). Exit code 0 if none failed, 1 otherwise.
"""
import argparse
import glob
import json
import math
import os
import sys

SIM = ("share_simulated", "median_gap_without", "median_gap_with", "median_gap_diff_points", "mean_gap_diff_points",
       "p95_gap_diff_points", "delta", "sd_pair", "pairs_needed")


def klass(key):
    last = key.rsplit("/", 1)[-1]
    if key.startswith("meta/"):
        return None
    if "/partC/" in key:
        if last in ("share_analytic", "v_T_K2"):
            return "analytic"
        if last in SIM:
            return "simulated"
    if "/partB/" in key or last in ("inside_dT_K", "mean_less_tc_K") or key.startswith("B/check_") or \
            key.startswith("B/median_ratio") or (key.startswith(("P/10/", "Pbeside/tol_1pct/10/", "Pbeside/settled/10/"))
                                                 and last == "value"):
        return "fe"
    if last.startswith("tau") or last.startswith("h_") or key.startswith("B/median_h") or \
            (("/9/a/" in key) and last == "value"):
        return "fitted"
    return "exact"


def close(a, b, rel, ab=1e-12):
    if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        return a == b
    if a is None or b is None:
        return a == b
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= max(ab, rel * max(abs(a), abs(b)))


def reps(folder):
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.json"))):
        out.append(json.load(open(p)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("main")
    ap.add_argument("ind")
    ap.add_argument("--main-reps")
    ap.add_argument("--ind-reps")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    M, I = json.load(open(a.main)), json.load(open(a.ind))
    mr = reps(a.main_reps) if a.main_reps else []
    ir = reps(a.ind_reps) if a.ind_reps else []
    rel = {"exact": 1e-9, "analytic": 1e-9, "fitted": 1e-6, "fe": 1e-6, "simulated": 1e-9}
    counts, fails, unresolved, by_reps = {}, [], [], []
    for k in sorted(set(M) & set(I)):
        c = klass(k)
        if c is None:
            continue
        counts[c] = counts.get(c, 0) + 1
        if close(M[k], I[k], rel[c]):
            continue
        if c != "simulated":
            fails.append({"key": k, "class": c, "main": M[k], "ind": I[k]})
            continue
        # SPEC 10.5: within three standard deviations of the difference over the replicate runs
        rk = k  # the replicate files carry the same keys
        vm = [r[rk] for r in mr if isinstance(r.get(rk), (int, float)) and not isinstance(r.get(rk), bool)]
        vi = [r[rk] for r in ir if isinstance(r.get(rk), (int, float)) and not isinstance(r.get(rk), bool)]
        if len(vm) < 2 or len(vi) < 2 or not isinstance(M[k], (int, float)) or not isinstance(I[k], (int, float)):
            unresolved.append({"key": k, "main": M[k], "ind": I[k], "main_reps": len(vm), "ind_reps": len(vi)})
            continue
        def var(v):
            m = sum(v) / len(v)
            return sum((x - m) ** 2 for x in v) / (len(v) - 1)
        sd = math.sqrt(var(vm) + var(vi))
        ok = abs(M[k] - I[k]) <= 3.0 * sd
        by_reps.append({"key": k, "main": M[k], "ind": I[k], "sd_difference": sd, "agree": ok})
        if not ok:
            fails.append({"key": k, "class": c, "main": M[k], "ind": I[k], "sd_difference": sd})
    only_m = sorted(k for k in set(M) - set(I) if not k.startswith("meta/"))
    only_i = sorted(k for k in set(I) - set(M) if not k.startswith("meta/"))
    report = {"compared": counts, "failed": fails, "unresolved_simulated": unresolved, "judged_by_replicates": by_reps,
              "only_in_main": only_m, "only_in_independent": only_i}
    if a.out:
        with open(a.out, "w") as f:
            json.dump(report, f, indent=1)
    print("compared:", json.dumps(counts, sort_keys=True))
    print("failed: %d; simulated unresolved: %d; judged by replicates: %d (%d agree)" % (
        len(fails), len(unresolved), len(by_reps), sum(1 for r in by_reps if r["agree"])))
    print("keys only in the study's file: %d; only in the independent file: %d" % (len(only_m), len(only_i)))
    for f in fails[:30]:
        print("FAIL", json.dumps(f))
    for u in unresolved[:10]:
        print("UNRESOLVED", json.dumps(u))
    return 0 if not fails and not unresolved else 1


if __name__ == "__main__":
    sys.exit(main())
