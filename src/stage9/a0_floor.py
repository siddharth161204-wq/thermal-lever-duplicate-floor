#!/usr/bin/env python3
"""Stage 9, Part A0 items 5 and 8 (D153, D154): the floor from its record.

Reads the archived floor study's results at the tag and commit that inputs/floor.json names: results/results.json is
checked against the hash recorded there, and the 45 duplicate pairs' lifetimes at 90 % state of health are read from
results/pair_differences.csv of the same commit (its own SHA-256 is written out). No module data is opened.

Writes results/stage9_floor.json and results/stage9_floor_pairs.csv (the 45 pairs, so that a reader can recompute the
floor without the archived record).

Usage: python3 -I src/stage9/a0_floor.py --record CLONE_OF_geslin-floor-pilot_AT_v1.0.1
"""
import argparse
import csv
import hashlib
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import s9_core as K                                        # noqa: E402

B = 100_000                                                # resamples
N_GAP = 1_000_000                                          # modules
STATS = ("mean", "median", "p95", "rms")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def stat_rows(x):
    """mean, median, 95th percentile (numpy's default), root mean square, along the last axis."""
    return {"mean": x.mean(-1), "median": np.median(x, axis=-1), "p95": np.percentile(x, 95, axis=-1),
            "rms": np.sqrt((x * x).mean(-1))}


def bootstrap(d, seed, b=B):
    rng = np.random.default_rng(seed)
    out = {k: [] for k in STATS}
    for _ in range(b // 10_000):
        r = stat_rows(d[rng.integers(0, d.size, size=(10_000, d.size))])
        for k in STATS:
            out[k].append(r[k])
    return {k: np.concatenate(v) for k, v in out.items()}


def bca(d, boot, point, fn):
    """The bias-corrected and accelerated interval, beside."""
    from scipy.stats import norm
    z0 = norm.ppf(np.mean(boot < point))
    jack = np.array([fn(np.delete(d, i)) for i in range(d.size)])
    u = jack.mean() - jack
    a = float((u ** 3).sum() / (6.0 * (u ** 2).sum() ** 1.5))
    q = [norm.cdf(z0 + (z0 + z) / (1.0 - a * (z0 + z))) for z in (norm.ppf(0.025), norm.ppf(0.975))]
    return [float(np.percentile(boot, 100.0 * x)) for x in q]


def median_gap(e):
    import s7_partC as S7
    G = S7.gap(e)
    m = float(np.median(G))
    parts = [float(np.median(G[b::100])) for b in range(100)]
    return {"median_gap": m, "mcse": float(np.std(parts, ddof=1)) / 10.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", required=True)
    a = ap.parse_args()
    ref = json.load(open(os.path.join(ROOT, "inputs", "floor.json")))
    head = subprocess.run(["git", "-C", a.record, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    rj = os.path.join(a.record, "results", "results.json")
    pc = os.path.join(a.record, "results", "pair_differences.csv")
    if head != ref["commit"] or sha(rj) != ref["file_sha256"]:
        print("STOP: the record is not the one inputs/floor.json names")
        return 3
    with open(pc, newline="") as f:
        rows = [r for r in csv.DictReader(f) if abs(float(r["threshold"]) - 0.90) < 1e-9]
    La = np.array([float(r["life_a"]) for r in rows])
    Lb = np.array([float(r["life_b"]) for r in rows])
    d = np.abs(La - Lb) / (0.5 * (La + Lb))
    dln = np.abs(np.log(La / Lb))
    if d.size != ref["n_pairs"] or np.abs(d - np.array([float(r["delta_rel"]) for r in rows])).max() > 1e-12:
        print("STOP: the pairs do not give the record's differences")
        return 3
    point = {k: float(v) for k, v in stat_rows(d).items()}
    boot = bootstrap(d, [K.SEED, 101])
    ci = {k: [float(x) for x in np.percentile(boot[k], [2.5, 97.5])] for k in STATS}
    halves = np.array([np.percentile(boot["rms"][h::10], [2.5, 97.5]) for h in range(10)])
    beside = bca(d, boot["rms"], point["rms"], lambda x: math.sqrt(float((x * x).mean())))
    import experiment as EX4
    import s7_partC as S7
    sh = EX4.lognormal_shape(point["mean"], point["p95"])
    Z, S = S7.draws([K.SEED, 102], N_GAP)
    f = {"mu": sh["mu"], "sigma": sh["sigma"]}
    gl = median_gap(K.cell_noise(Z, S, f))
    gn = median_gap(sh["sd_e"] / math.sqrt(2.0) * Z)
    arch = {k: ref[k] for k in ("mean", "median", "p95")}
    out = {"record": {"repository": ref["repository"], "tag": ref["tag"], "commit": head,
                      "results_json_sha256": sha(rj), "pair_differences_csv_sha256": sha(pc)},
           "n_pairs": int(d.size), "point": point, "rms_of_ln_differences": float(np.sqrt((dln ** 2).mean())),
           "archived": arch, "archived_ci95": {"mean": ref["mean_bootstrap_95"], "p95": ref["p95_bootstrap_95"]},
           "largest_difference_from_archive": max(abs(point[k] - arch[k]) for k in arch),
           "bootstrap": {"method": "resampling the 45 pairs with replacement, percentile interval, numpy default "
                                   "percentiles", "resamples": B, "seed": [K.SEED, 101], "ci95": ci,
                         "rms_ci95_mcse": [float(x) for x in halves.std(axis=0, ddof=1) / math.sqrt(10)],
                         "rms_ci95_bca_beside": beside},
           "shape_D61": {"from": "the mean m and the 95th percentile q: sigma^2/2 - 1.6449 sigma + ln(q/m) = 0, the "
                                 "smaller root; mu = ln m - sigma^2/2; sd(e) = exp(mu + sigma^2)",
                         "ln_q_over_m": math.log(point["p95"] / point["mean"]), **{k: sh[k] for k in
                         ("sigma", "mu", "roots", "median", "sd_e")}, "sd_e_registered": K.SD_E,
                         "sd_e_over_measured_rms": sh["sd_e"] / point["rms"]},
           "four_cells_from_the_floor_alone": {"modules": N_GAP, "seed": [K.SEED, 102], "log_normal_shape": gl,
                                               "normal_same_mean_square": gn},
           "band": {"sd_e_point": K.SD_E, "sd_e_lo": ci["rms"][0], "sd_e_hi": ci["rms"][1], "sd_e_KIT": K.SD_E_KIT}}
    if abs(sh["sd_e"] - K.SD_E) > 1e-15:
        print("STOP: the shape does not give the registered sd(e)")
        return 3
    with open(os.path.join(ROOT, "results", "stage9_floor.json"), "w") as g:
        json.dump(out, g, indent=1)
        g.write("\n")
    with open(os.path.join(ROOT, "results", "stage9_floor_pairs.csv"), "w", newline="") as g:
        w = csv.writer(g)
        w.writerow(["pair", "protocol", "cell_a", "cell_b", "life_a_efc", "life_b_efc", "pair_difference",
                    "ln_difference"])
        for i, r in enumerate(rows):
            w.writerow([i + 1, r["protocol"], r["cell_a"], r["cell_b"], repr(float(La[i])), repr(float(Lb[i])),
                        repr(float(d[i])), repr(float(dln[i]))])
    print(json.dumps({k: out[k] for k in ("point", "largest_difference_from_archive", "bootstrap", "shape_D61",
                                          "four_cells_from_the_floor_alone", "band")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
