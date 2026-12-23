#!/usr/bin/env python3
"""Stage 9, Part A0 item 7 (D156): the within-module design and the registered pair design, at the two windows Stage 8
committed (the registered cycle and the discharge: NOT BLIND), for the nine registered modules, at the band's median
and at the lever measured inside packs, under the registered floor.

The modules needed are the formula's. The simulated power at the calculated N is not run here for any registered
module: prediction 8 scores it, and it is run after the push with the seeds fixed in D156. What is run here is the
design's behaviour on evenly spaced made-up offsets, to know how far D107 (2)'s heavy-tailed noise moves the power at
small N.

Writes results/stage9_a0_design.json.    Usage: python3 -I src/stage9/a0_design.py [--workers 4]
"""
import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s9_core as K                                        # noqa: E402

WINDOW_NO = {"cycle": 0, "discharge": 1, "charge_after": 2, "charges": 3, "loaded": 4, "repeated": 5,
             "throughput_own": 6, "throughput_module": 7}
FLOOR_NO = {"point": 0, "lo": 1, "hi": 2, "KIT": 3}
GAP, PAIRS, WITHIN = 1, 2, 3                                # the seeds' first index after SEED


def seed(kind, window, corrected, floor, test_no, j):
    """D156: [20261222, kind, window, 0 corrected or 1 not, floor, test number, lever]."""
    return [K.SEED, kind, WINDOW_NO[window], 0 if corrected else 1, FLOOR_NO[floor], int(test_no), int(j)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    tests, _ = K.stage8_tables()
    nine = json.load(open(os.path.join(K.ROOT, "results", "stage9_a0_seen.json")))["nine"]
    S, f = K.levers(), K.floors()["point"]
    jobs, keys = [], []
    for l in K.NINE:
        tn, med = tests[l]["number"], K.MEDIAN[K.band_of(tests[l]["T_C"])]
        for w in ("cycle", "discharge"):
            for j in (med, K.PACK):
                keys.append((l, w, "median" if j == med else "pack", j))
                jobs.append((nine[l][w + "/corrected"]["offsets_K"], S[j], f, 100_000, 1_000_000,
                             seed(GAP, w, True, "point", tn, j), seed(PAIRS, w, True, "point", tn, j)))
    out = {l: {"cycle": {}, "discharge": {}} for l in K.NINE}
    even = np.array([-0.5, -1 / 6, 1 / 6, 0.5])
    shape = []
    with ProcessPoolExecutor(max_workers=max(1, min(4, a.workers))) as ex:
        for (l, w, name, j), r in zip(keys, ex.map(K.gap_and_pairs, jobs)):
            v = nine[l][w + "/corrected"]["v_T_K2"]
            n = K.within_n(S[j], v)
            r.update({"lever_j": j, "within_modules": n, "within_power_formula": K.within_power(n, S[j], v),
                      "pair_modules": None if r["pairs_needed"] is None else 2 * r["pairs_needed"],
                      "pair_over_within": None if r["pairs_needed"] is None else 2 * r["pairs_needed"] / n,
                      "P11_clauses": list(K.clauses(r))})
            out[l][w][name] = r
        # evenly spaced made-up offsets whose calculated N is the N named
        cases = []
        for N in (2, 3, 4, 6, 10, 20, 50, 200):
            lo, hi = 1e-4, 1.0                              # the smallest s sd_T (in ln L) that N modules see at 0.80
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                lo, hi = (lo, mid) if K.within_power(N, 100.0, mid * mid) >= K.POWER else (mid, hi)
            t = even * hi / float(np.std(even))
            for part in range(4):
                cases.append((N, (100.0, t, N, f, 2500, [K.SEED, 9, N, part])))
        got = {}
        for (N, _), r in zip(cases, ex.map(K.within_sim, [c[1] for c in cases])):
            got.setdefault(N, []).append(r)
        for N, rs in got.items():
            p = sum(r[0] for r in rs) / sum(r[1] for r in rs)
            shape.append({"N": N, "power_formula": 0.80, "power_simulated": p, "mcse": math.sqrt(p * (1 - p) / 10_000)})
    with open(os.path.join(K.ROOT, "results", "stage9_a0_design.json"), "w") as g:
        json.dump({"what": "not blind: the registered cycle and the discharge from Stage 8's committed tables; the "
                           "simulated power of the registered modules is not run before the predictions",
                   "nine": out, "made_up_even_offsets": shape}, g, indent=1)
        g.write("\n")
    for l in K.NINE:
        for w in ("cycle", "discharge"):
            print(l, w, " | ".join("%s N %s pairs %s (se %s) ratio %.0f gap +%.3f(%.3f) %s" % (
                k, r["within_modules"], r["pairs_needed"], None if r["pairs_needed_mcse"] is None else round(r["pairs_needed_mcse"]),
                r["pair_over_within"] or float("nan"), r["median_gap_diff_points"], r["median_gap_diff_points_mcse"],
                "".join("YN"[not x] for x in r["P11_clauses"])) for k, r in out[l][w].items()))
    print(shape)


if __name__ == "__main__":
    main()
