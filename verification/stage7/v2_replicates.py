#!/usr/bin/env python3
"""Stage 7, V2: the Monte Carlo spread of every Part A interval end, measured by replicate runs of each code with new
seeds (DECISIONS.md D112), as Stage 6 measured its checker's (D96).

The registered values are not changed: they remain those of the runs with the registered seeds. Each replicate runs a
code's own Part A, unchanged, with only its base seed replaced in the running process:
  - the main analysis: src/stage7/s7_analysis.run(), with s7_common.SEED set to MAIN_BASE + r (registered 20261207);
  - the checker: verification/stage7/independent/ind7_partA.run(), with ind7_common.SEED_BASE set to CHECK_BASE + r
    (registered 5190731), its V5 simulation cut to one replicate (V5 is not compared here).
Neither code's files are edited. For every interval end ("ci95" entry) under the bootstrap blocks of each code's
output, the mean and the standard deviation over the replicates are recorded, keyed by the end's path in that code's
registered output. Writes verification/stage7/v2_replicates.json.

Usage: python3 -I verification/stage7/v2_replicates.py DATA_DIR [--reps 100] [--workers 4]
"""
import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC7 = os.path.join(ROOT, "src", "stage7")
IND = os.path.join(HERE, "independent")
MAIN_BASE = 7_120_000          # replicate r uses [MAIN_BASE + r, k]; the registered runs use [20261207, k]
CHECK_BASE = 8_120_000         # replicate r uses [CHECK_BASE + r, group]; the registered runs use [5190731, group]


def ci_paths(d, path=()):
    """Every interval end under d: (path to the end, value)."""
    if isinstance(d, dict):
        for k, v in d.items():
            if k == "ci95" and isinstance(v, list) and len(v) == 2:
                for i in (0, 1):
                    yield path + ("ci95", i), v[i]
            elif isinstance(v, dict):
                yield from ci_paths(v, path + (k,))


def main_rep(args):
    data_dir, r = args
    sys.path.insert(0, SRC7)
    import numpy as np                                   # noqa: F401
    import s7_common as C
    import s7_analysis as S
    C.SEED = MAIN_BASE + r
    res = S.run(data_dir, C.N_BOOT, None, power_sim=False)
    out = {}
    roots = [("registered", "bootstrap"), ("registered", "bootstrap_floors", "Geslin"),
             ("registered", "bootstrap_floors", "KIT"), ("rate_form", "bootstrap"), ("without_first", "bootstrap"),
             ("lambda_form", "bootstrap")]
    for root in roots:
        d = res
        for p in root:
            d = d[p]
        for path, v in ci_paths(d, root):
            out["/".join(map(str, path))] = v
    return r, out


def checker_rep(args):
    data_dir, r = args
    sys.path.insert(0, IND)
    import ind7_common as CM
    import ind7_partA as PA
    import ind7 as I
    CM.SEED_BASE = CHECK_BASE + r
    floors = I.floors_with_shape()
    A, _ = PA.run(data_dir, False, floors, n_boot=PA.N_BOOT, v5_reps=1)
    out = {}
    for kf, form in A["forms"].items():
        for kb in ("bootstrap_chi2", "bootstrap_fixed_geslin", "bootstrap_fixed_kit"):
            if kb in form:
                for path, v in ci_paths(form[kb], ("partA", "forms", kf, kb)):
                    out["/".join(map(str, path))] = v
    return r, out


def summarise(reps):
    keys = sorted(set().union(*[set(o) for o in reps]))
    s = {}
    for k in keys:
        v = [o[k] for o in reps if k in o and o[k] is not None and math.isfinite(o[k])]
        n = len(v)
        m = sum(v) / n if n else None
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)) if n > 1 else None
        rec = {"n": n, "mean": m, "sd": sd}
        if n > 3 and sd:
            z = [(x - m) / sd for x in v]
            rec.update({"min": min(v), "max": max(v), "skew": sum(t ** 3 for t in z) / n,
                        "excess_kurtosis": sum(t ** 4 for t in z) / n - 3.0, "values": v})
        s[k] = rec
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    t0 = time.time()
    jobs = [(a.data_dir, r) for r in range(1, a.reps + 1)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:          # the main code's processes
        mains = [o for _, o in sorted(pool.map(main_rep, jobs))]
    t1 = time.time()
    with ProcessPoolExecutor(max_workers=a.workers) as pool:          # the checker's, in processes of their own
        checks = [o for _, o in sorted(pool.map(checker_rep, jobs))]
    t2 = time.time()
    res = {"what": "Stage 7, V2: replicate runs of each code's Part A with new seeds (D112), to measure the Monte Carlo "
                   "spread of every interval end; the registered values are those of the registered seeds",
           "replicates": a.reps,
           "main": {"code": "src/stage7/s7_analysis.run (unchanged)", "seed": "[MAIN_BASE + r, k] for r = 1 .. reps",
                    "MAIN_BASE": MAIN_BASE, "registered_seed_base": 20261207, "seconds": round(t1 - t0, 1),
                    "ends": summarise(mains)},
           "checker": {"code": "verification/stage7/independent/ind7_partA.run (unchanged; V5 cut to one replicate)",
                       "seed": "[CHECK_BASE + r, group] for r = 1 .. reps", "CHECK_BASE": CHECK_BASE,
                       "registered_seed_base": 5190731, "seconds": round(t2 - t1, 1), "ends": summarise(checks)}}
    json.dump(res, open(os.path.join(HERE, "v2_replicates.json"), "w"), indent=1)
    print(f"{a.reps} replicates: main {t1 - t0:.0f} s ({len(res['main']['ends'])} ends), "
          f"checker {t2 - t1:.0f} s ({len(res['checker']['ends'])} ends)")


if __name__ == "__main__":
    main()
