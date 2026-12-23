#!/usr/bin/env python3
"""Stage 9: the study's results and the independent recomputation's, set side by side by SPEC section 8 (and 9).

Usage: python3 -I verification/stage9/v_compare9.py MAIN.json IND.json [--main-reps DIR --ind-reps DIR]
                                                    [--experiments 10000] [--out REPORT.json]
Exit code 0 if nothing failed, 1 otherwise. A failure is a strike (SPEC 8.7).
"""
import argparse
import glob
import json
import math
import os
import sys

SAME_DRAWS = ("share_simulated", "share_simulated_mcse", "median_gap_without", "median_gap_with", "median_gap_diff_points",
              "median_gap_diff_points_mcse", "delta", "delta_mcse", "sd_pair")
KELVIN = ("rise_1", "rise_2", "rise_3", "rise_4", "offset_1", "offset_2", "offset_3", "offset_4", "sd_K", "F_K",
          "scatter_K", "rest_C", "length_s", "effective_s")


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def klass(k):
    last = k.rsplit("/", 1)[-1]
    if k.startswith("meta/"):
        return None
    if last == "power_simulated" or ("/8/a/" in k and last == "value"):
        return "own draws"
    if last in ("N", "pairs_needed") or k.endswith("8/b/N/value"):
        return "search"
    if last in ("modules_ratio", "pairs_needed_mcse") or k.endswith("smallest_ratio/value"):
        return "from a search"
    if last in SAME_DRAWS:
        return "same draws"
    if last in KELVIN:
        return "temperature or length"
    return "computed"


def close(a, b, rel, ab):
    if not is_num(a) or not is_num(b):
        return type(a) is type(b) and a == b
    return abs(a - b) <= max(ab, rel * max(abs(a), abs(b)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("main")
    ap.add_argument("ind")
    ap.add_argument("--main-reps")
    ap.add_argument("--ind-reps")
    ap.add_argument("--experiments", type=int, default=10_000)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    M, I = json.load(open(a.main)), json.load(open(a.ind))
    reps = [[json.load(open(p)) for p in sorted(glob.glob(os.path.join(d, "*.json")))] if d else [] for d in (a.main_reps, a.ind_reps)]
    count, fails, listed, by_reps, edge = {}, [], [], [], []
    both = sorted(k for k in set(M) & set(I) if klass(k))
    moved = {k.rsplit("/", 1)[0] for k in both if klass(k) == "search" and M[k] != I[k]}

    def made_from_moved(k):
        """SPEC 9 (6): made from an N or a number of pairs that differs within 8.2."""
        base = k.rsplit("/", 1)[0]
        near = {base, base.replace("/within/", "/sim/"), base.replace("/sim/", "/within/")}
        last = k.rsplit("/", 1)[-1]
        if last in ("modules_ratio", "pairs_needed_mcse", "power_formula", "power_simulated", "clause_pairs"):
            return bool(near & moved)
        return bool(moved) and ("/8/a/" in k and last == "value" or k.endswith("smallest_ratio/value"))
    for k in both:
        c, x, y = klass(k), M[k], I[k]
        count[c] = count.get(c, 0) + 1
        if c == "own draws" and is_num(x) and is_num(y):
            ok = abs(x - y) <= 4.5 * math.sqrt((x * (1 - x) + y * (1 - y)) / a.experiments)
        elif c == "search" and is_num(x) and is_num(y):
            ok = abs(x - y) <= max(1.0, 1e-6 * max(x, y))
        else:
            rel, ab = {"from a search": (1e-3, 0.0), "temperature or length": (1e-9, 1e-9)}.get(c, (1e-8, 1e-12))
            ok = close(x, y, rel, ab)
        if ok:
            continue
        rec = {"key": k, "class": c, "main": x, "ind": y}
        if made_from_moved(k):
            listed.append(rec)
        elif "/8/" in k and k.endswith("verdict"):
            edge.append(rec)
        elif c == "same draws" and all(len(r) >= 2 for r in reps):
            v = [[r[k] for r in rs if is_num(r.get(k))] for rs in reps]
            sd = math.sqrt(sum(sum((z - sum(q) / len(q)) ** 2 for z in q) / (len(q) - 1) for q in v))
            by_reps.append(dict(rec, sd_difference=sd))
            if abs(x - y) > 3.0 * sd:
                fails.append(dict(rec, sd_difference=sd))
        else:
            fails.append(rec)
    for r in edge:                                          # SPEC 8.5: a P8 verdict may turn on a power at its edge
        powers = [f for f in fails if f["class"] == "own draws"]
        cases = [k for k in both if "/8/a/" in k and k.endswith("/value") and k.split("/8/")[0] == r["key"].split("/8/")[0]]
        turned = any(M[k[:-5] + "verdict"] != I.get(k[:-5] + "verdict") for k in cases)
        (listed if not powers and turned and "/8/b" not in r["key"] else fails).append(r)
    om = sorted(k for k in set(M) - set(I) if klass(k))
    oi = sorted(k for k in set(I) - set(M) if klass(k))
    if a.out:
        with open(a.out, "w") as f:
            json.dump({"compared": count, "failed": fails, "listed_not_compared": listed, "judged_by_replicates": by_reps,
                       "only_in_main": om, "only_in_independent": oi}, f, indent=1)
            f.write("\n")
    print("compared: %d, %s" % (sum(count.values()), json.dumps(count, sort_keys=True)))
    print("failed: %d; listed and not compared: %d; judged by replicates: %d" % (len(fails), len(listed), len(by_reps)))
    print("keys only in the study's file: %d; only in the independent file: %d" % (len(om), len(oi)))
    for r in fails[:40]:
        print("FAIL", json.dumps(r))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
