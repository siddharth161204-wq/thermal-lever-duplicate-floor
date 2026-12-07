#!/usr/bin/env python3
"""Stage 7, Part C: what half a kelvin across a four-cell module can do, as a distribution (DECISIONS.md D107; V7 of
D108).

(1) The band of levers, each with its cell, chemistry, conditions and archived 95 % interval, not pooled: Part A's s1,
    s2, s_b, s_w and s_pf (results/stage7_partA.json, the Kokam pouch at 2C); Stage 2's 24 KIT levers (LG INR18650HG2,
    NMC); Stage 3's five determinable registered-1C levers (Sandia: NMC, NCA, LFP); Stage 6's registered s_w and s_b,
    pooled and by dataset (A123 APR18650M1A, LFP). The archived levers are read through Stage 5's readers, unchanged,
    which stop if a value differs from D56.
(2) A four-cell module at 0.471 C: offsets from the module mean -0.2355, -0.0785, +0.0785, +0.2355 K (registered);
    brackets: two cells at each end, and one at each end with two at the mean. ln L_i = -s (T_i - T_mean) + e_i,
    e_i = S X / sqrt(2), X log-normal with the Geslin floor's mu and sigma (Stage 4's registered shape, D61), S = +-1
    with equal chance, so E[e^2] = sd(e)^2 / 2; the KIT floor, and normal e of the same mean square, beside. The gap
    G = (max L - min L) / mean L over the four cells, with and without the thermal term on the same draws; 100,000
    modules per lever and arrangement, the draws of lever j from seed [20261207, 300 + j], shared by the arrangements
    and noise models. The thermal share s^2 v_T / (s^2 v_T + sd(e)^2 / 2), v_T the population variance of the offsets,
    and beside it the simulated share s^2 v_T / mean((-s t_i + e_i)^2) over every simulated cell.
(3) The modules needed: a pair is one module with the registered offsets over 0.471 K and one over 0.227 K, sharing no
    cell; delta = E[G(0.471)] - E[G(0.227)] from 1,000,000 modules with the same draws in both arrangements (seed
    [20261207, 400 + j]); sd = sqrt(Var G(0.471) + Var G(0.227)); n = Stage 4's n_required(delta, sd) (paired t-test,
    two-sided at 5 %, power 0.80; none if delta <= 0); modules 2n. Geslin floor registered, KIT beside.
    V7: 10,000 simulated experiments at the calculated n for the two band medians, power between 0.75 and 0.85; and
    the simulated share within 2 % (relative) of the analytic one at every lever whose analytic share exceeds 1 %
    (Geslin floor, registered offsets).
(4) The 5.2 %: for each lever, between 0.471 and 0.227 C with the registered offsets, (i) |s| x 0.244 K, the change in
    the hottest-to-coolest ln-lifetime difference, and (ii) the relative change in the module's mean cell ageing rate,
    mean exp(s t_i) at 0.471 over the same at 0.227, minus one, computed as (a - b) / (1 + b) with a and b the means of
    expm1(s t_i), so that a change of 1e-5 keeps its digits.

Usage:
  python3 -I src/stage7/s7_partC.py [--partA results/stage7_partA.json]   (the run)
  python3 -I src/stage7/s7_partC.py --test     (code test before outcomes, on synthetic levers; prints pass or fail)
"""
import argparse
import csv
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
for _p in (os.path.join(SRC, "stage4"), os.path.join(SRC, "stage5"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import s7_common as C                     # noqa: E402
import s5_inputs as S5                    # noqa: E402  (Stage 5, unchanged: levers, floors, band medians)
import experiment as EX4                  # noqa: E402  (Stage 4, unchanged: n_required, power_t)

SPREAD_HI, SPREAD_LO = 0.471, 0.227
OFFSETS = {"registered": np.array([-0.2355, -0.0785, 0.0785, 0.2355]),
           "bracket_ends": np.array([-0.2355, -0.2355, 0.2355, 0.2355]),
           "bracket_mid": np.array([-0.2355, 0.0, 0.0, 0.2355])}
OFF_LO = OFFSETS["registered"] * (SPREAD_LO / SPREAD_HI)          # the registered offsets over 0.227 K
NOISE = ("Geslin", "KIT", "normal_Geslin", "normal_KIT")
N_MOD, N_PAIRS_MOD, N_EXP_V7 = 100_000, 1_000_000, 10_000
SEED_GAP, SEED_PAIRS, SEED_V7 = 300, 400, 500
WORKERS = 4                                                         # at most 12 (D99 (4)); the container has 4 cores
SQ2 = math.sqrt(2.0)
KOKAM = "Kokam SLPB11543140H5 pouch (5 Ah, NMC/LCO blend against graphite)"
PART_A_CONDITIONS = {
    "s1": "2C cycling; uniform packs at 20.0 and 32.5 C plate set points (between packs)",
    "s2": "2C cycling; uniform packs at 32.5 and 45.0 C plate set points (between packs)",
    "s_b": "2C cycling; uniform packs at 20.0 and 45.0 C plate set points (between packs)",
    "s_w": "2C cycling; within the three held-apart packs (25, 25 and 12.5 K about 32.5 C)",
    "s_pf": "2C cycling; within the two 25 K packs, free of cell position",
}
SANDIA_CELL = {"NMC": "LG 18650HG2", "NCA": "Panasonic NCR18650B", "LFP": "A123 APR18650M1A"}


# --------------------------------------------------------------------------------------------------------- the band
def band(partA):
    """The 40 levers in a fixed order (their index j fixes their seeds)."""
    out = []
    pt, q = partA["registered"]["point"], partA["registered"]["bootstrap"]["q"]
    for k in ("s1", "s2", "s_b", "s_w", "s_pf"):
        out.append({"id": f"Stage 7 {k}", "source": "Stage 7, Part A", "cell": KOKAM, "chemistry": "NMC/LCO",
                    "conditions": PART_A_CONDITIONS[k] + ("; fallback form -ln lambda" if partA.get("fallback_used") else ""),
                    "s_pct_per_K": float(pt[k]), "ci95": [float(x) for x in q[k]["ci95"]],
                    "file": "results/stage7_partA.json", "key": f"registered.point.{k}"})
    kit = S5.kit_levers()
    for prot in sorted(kit):
        for b in ("warm", "cold"):
            l = kit[prot][b]
            out.append({"id": f"KIT {prot} {l['secant']}", "source": "Stage 2", "cell": "LG INR18650HG2",
                        "chemistry": "NMC", "conditions": f"KIT protocol {prot}; chamber secant {l['secant']}",
                        "s_pct_per_K": 100.0 * l["s"], "ci95": [100.0 * l["lo"], 100.0 * l["hi"]],
                        "file": l["file"], "key": l["key"]})
    snl = S5.sandia_levers()
    for (chem, secant), l in snl.items():
        if not l["determinable"]:
            continue
        out.append({"id": f"Sandia {chem} {secant}", "source": "Stage 3", "cell": SANDIA_CELL[chem], "chemistry": chem,
                    "conditions": f"registered 1C series; chamber secant {secant}",
                    "s_pct_per_K": 100.0 * l["s"], "ci95": [100.0 * l["lo"], 100.0 * l["hi"]],
                    "file": l["file"], "key": l["key"]})
    s6 = json.load(open(C.path("results", "stage6_paper_numbers.json")))["registered"]
    for ds in ("pooled", "Severson", "Attia"):
        for k, what in (("s_w_pct_per_K", "within-set"), ("s_b_pct_per_K", "between-policy")):
            v = s6[ds][k]
            out.append({"id": f"Stage 6 {ds} {k.split('_pct')[0]}", "source": "Stage 6", "cell": "A123 APR18650M1A",
                        "chemistry": "LFP", "conditions": f"fast charging in a 30 C chamber; {what} lever, {ds}",
                        "s_pct_per_K": float(v["value"]), "ci95": [float(x) for x in v["ci95"]],
                        "file": "results/stage6_paper_numbers.json", "key": f"registered.{ds}.{k}"})
    if len(out) != 40:
        raise SystemExit(f"the band holds {len(out)} levers, 40 expected")
    for j, l in enumerate(out):
        l["j"] = j
    return out


def medians_in_band(levers):
    med = S5.medians()
    out = {}
    for b in ("warm", "cold"):
        m = med[b]
        hit = [l for l in levers if l["id"] == f"KIT {m['protocol']} {m['secant']}"]
        if len(hit) != 1 or hit[0]["s_pct_per_K"] != 100.0 * m["s_per_K"]:
            raise SystemExit(f"the {b} band median is not one lever of the band")
        out[b] = {"label": m["label"], "secant": m["secant"], "s_pct_per_K": 100.0 * m["s_per_K"], "j": hit[0]["j"]}
    return out


# ------------------------------------------------------------------------------------------------------ simulation
def draws(seed, n):
    rng = np.random.default_rng(seed)
    Z = rng.standard_normal((n, 4))
    S = rng.integers(0, 2, size=(n, 4), dtype=np.int8).astype(np.float64) * 2.0 - 1.0
    return Z, S


def noise_from(Z, S, model, floors):
    if model in ("Geslin", "KIT"):
        f = floors[model]
        return S * np.exp(f["mu"] + f["sigma"] * Z) / SQ2
    f = floors[model.split("_", 1)[1]]
    return (f["sd_e"] / SQ2) * Z


def sd_e_of(model, floors):
    return floors[model.split("_", 1)[1] if model.startswith("normal_") else model]["sd_e"]


def gap(lnL):
    L = np.exp(lnL)
    return (L.max(axis=-1) - L.min(axis=-1)) / L.mean(axis=-1)


def share_analytic(s_pct, v_T, sd_e):
    a = (s_pct / 100.0) ** 2 * v_T
    return a / (a + sd_e ** 2 / 2.0)


def stats_of(G):
    return {"median": float(np.median(G)), "mean": float(G.mean()), "p95": float(np.percentile(G, 95))}


def gap_lever(args):
    """(2) for one lever: every noise model and arrangement, on the lever's own draws."""
    s, seed, n, floors = args
    Z, S = draws(seed, n)
    out = {}
    for model in NOISE:
        e = noise_from(Z, S, model, floors)
        G0 = gap(e)
        st0 = stats_of(G0)
        sd_e = sd_e_of(model, floors)
        rec = {"without": st0, "arrangements": {}}
        for name, t in OFFSETS.items():
            th = -(s / 100.0) * t
            x = th + e
            G = gap(x)
            st = stats_of(G)
            v_T = float(np.var(t))
            a = (s / 100.0) ** 2 * v_T
            x2 = x * x
            M = float(x2.mean())
            sim = a / M
            rec["arrangements"][name] = {
                "with": st, "median_diff": st["median"] - st0["median"], "mean_diff": st["mean"] - st0["mean"],
                "p95_diff": st["p95"] - st0["p95"], "v_T": v_T,
                "share_analytic": share_analytic(s, v_T, sd_e), "share_simulated": sim,
                "share_simulated_mc_sd": sim * float(x2.std(ddof=1)) / math.sqrt(x2.size) / M,
                "noise_mean_square": float((e * e).mean()), "noise_mean_square_expected": sd_e ** 2 / 2.0}
        out[model] = rec
    return out


def pairs_lever(args):
    """(3) for one lever: delta, sd and the pairs needed under each floor, on the lever's own draws."""
    s, seed, n, floors, models = args
    Z, S = draws(seed, n)
    th_hi, th_lo = -(s / 100.0) * OFFSETS["registered"], -(s / 100.0) * OFF_LO
    out = {}
    for model in models:
        e = noise_from(Z, S, model, floors)
        Ghi, Glo = gap(th_hi + e), gap(th_lo + e)
        D = Ghi - Glo
        delta = float(D.mean())
        sd = math.sqrt(float(Ghi.var(ddof=1)) + float(Glo.var(ddof=1)))
        n_req = EX4.n_required(delta, sd)
        out[model] = {"E_G_0471": float(Ghi.mean()), "E_G_0227": float(Glo.mean()), "delta": delta,
                      "delta_mc_sd": float(D.std(ddof=1)) / math.sqrt(n), "sd_pair": sd,
                      "pairs_needed": n_req, "modules_needed": None if n_req is None else 2 * n_req}
    return out


def v7_worker(args):
    """Simulated experiments: n pairs, each one module at 0.471 K and one at 0.227 K with no cell shared, Geslin floor;
    the paired t-test of the gap differences, two-sided at 5 %. Returns the rejections and the experiments run."""
    s, n, n_exp, seed, mu, sg, chunk = args
    from scipy import stats
    rng = np.random.default_rng(seed)
    tc = float(stats.t.ppf(0.975, n - 1))
    th_hi, th_lo = -(s / 100.0) * OFFSETS["registered"], -(s / 100.0) * OFF_LO
    per = max(1, int(chunk // (8 * n)))
    rej = done = 0
    while done < n_exp:
        k = min(per, n_exp - done)
        Z = rng.standard_normal((k, n, 2, 4))
        Sg = rng.integers(0, 2, size=(k, n, 2, 4), dtype=np.int8).astype(np.float64) * 2.0 - 1.0
        e = Sg * np.exp(mu + sg * Z) / SQ2
        del Z, Sg
        D = gap(th_hi + e[:, :, 0, :]) - gap(th_lo + e[:, :, 1, :])
        del e
        t = D.mean(axis=1) / (D.std(axis=1, ddof=1) / math.sqrt(n))
        rej += int((np.abs(t) > tc).sum())
        done += k
    return rej, done


def v7_power(s, n, floors, seed_tail, n_exp=N_EXP_V7, workers=WORKERS, chunk=24_000_000, pool=None):
    mu, sg = floors["Geslin"]["mu"], floors["Geslin"]["sigma"]
    split = [n_exp // workers + (1 if w < n_exp % workers else 0) for w in range(workers)]
    jobs = [(s, n, split[w], [C.SEED, SEED_V7] + list(seed_tail) + [w], mu, sg, chunk) for w in range(workers)]
    t0 = time.time()
    res = list(pool.map(v7_worker, jobs)) if pool is not None else [v7_worker(j) for j in jobs]
    rej, done = sum(r[0] for r in res), sum(r[1] for r in res)
    return {"pairs": n, "experiments": done, "rejections": rej, "power": rej / done,
            "power_mc_sd": math.sqrt((rej / done) * (1 - rej / done) / done), "wall_s": time.time() - t0,
            "seeds": [j[3] for j in jobs]}


# ------------------------------------------------------------------------------------------------------ the 5.2 %
def measures_52(s):
    t_hi, t_lo = OFFSETS["registered"], OFF_LO
    a = float(np.mean(np.expm1((s / 100.0) * t_hi)))
    b = float(np.mean(np.expm1((s / 100.0) * t_lo)))
    rel = (a - b) / (1.0 + b)
    return {"divergence_at_0471_pct": abs(s) * SPREAD_HI, "i_change_hot_cold_lnL_pct": abs(s) * (SPREAD_HI - SPREAD_LO),
            "ii_rate_change_rel": rel, "ii_rate_change_pct": 100.0 * rel,
            "mean_rate_0471_minus_1": a, "mean_rate_0227_minus_1": b}


# ------------------------------------------------------------------------------------------------------------ run
def run(partA, out_json, out_csv, v7_out, n_mod=N_MOD, n_pairs_mod=N_PAIRS_MOD, n_exp=N_EXP_V7, seed_gap=SEED_GAP,
        seed_pairs=SEED_PAIRS, seed_v7_tail=(), workers=WORKERS, levers=None, medians=None, quiet=False):
    t0 = time.time()
    floors = S5.noise()
    levers = levers if levers is not None else band(partA)
    medians = medians if medians is not None else medians_in_band(levers)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        gaps = list(pool.map(gap_lever, [(l["s_pct_per_K"], [C.SEED, seed_gap + l["j"]], n_mod, floors) for l in levers]))
        prs = list(pool.map(pairs_lever, [(l["s_pct_per_K"], [C.SEED, seed_pairs + l["j"]], n_pairs_mod, floors,
                                           ("Geslin", "KIT")) for l in levers]))
        for l, g, p in zip(levers, gaps, prs):
            l["gap"], l["pairs"], l["measures_52"] = g, p, measures_52(l["s_pct_per_K"])
        # V7 (a): simulated against analytic share, Geslin floor, registered offsets
        v7_share = []
        for l in levers:
            r = l["gap"]["Geslin"]["arrangements"]["registered"]
            if r["share_analytic"] > 0.01:
                dev = r["share_simulated"] / r["share_analytic"] - 1.0
                v7_share.append({"id": l["id"], "share_analytic": r["share_analytic"], "share_simulated": r["share_simulated"],
                                 "relative_deviation": dev, "mc_sd_relative": r["share_simulated_mc_sd"] / r["share_analytic"],
                                 "pass": abs(dev) <= 0.02})
        # beside, not V7: the same comparison under the other noise models and arrangements
        beside = {}
        for model in NOISE:
            for name in OFFSETS:
                if model == "Geslin" and name == "registered":
                    continue
                devs = []
                for l in levers:
                    r = l["gap"][model]["arrangements"][name]
                    if r["share_analytic"] > 0.01:
                        devs.append(r["share_simulated"] / r["share_analytic"] - 1.0)
                beside[f"{model}|{name}"] = {"levers": len(devs), "max_abs_relative_deviation": max(map(abs, devs)) if devs else None,
                                             "within_2pct": sum(abs(d) <= 0.02 for d in devs)}
        # V7 (b): simulated power at the calculated n for the two band medians
        v7_pow = {}
        for b in ("warm", "cold"):
            l = levers[medians[b]["j"]]
            n = l["pairs"]["Geslin"]["pairs_needed"]
            if n is None:
                v7_pow[b] = {"pairs": None, "pass": None, "note": "no n: delta <= 0"}
                continue
            r = v7_power(l["s_pct_per_K"], n, floors, list(seed_v7_tail) + [0 if b == "warm" else 1], n_exp=n_exp,
                         workers=workers, pool=pool)
            r["pass"] = 0.75 <= r["power"] <= 0.85
            v7_pow[b] = r
            if not quiet:
                print(f"V7 power, {b} band median: n = {n}, power {r['power']:.4f} ({r['wall_s']:.0f} s)", flush=True)
    v7 = {"share": {"rule": "simulated within 2 % (relative) of analytic where analytic > 1 %; Geslin floor, registered offsets",
                    "levers": v7_share, "pass": all(x["pass"] for x in v7_share)},
          "share_beside_not_V7": beside,
          "power": {"rule": "simulated power at the calculated n between 0.75 and 0.85, band medians, Geslin floor",
                    "cases": v7_pow, "pass": all(v.get("pass") is True for v in v7_pow.values())}}
    v7["pass"] = v7["share"]["pass"] and v7["power"]["pass"]
    med_out = {}
    for b in ("warm", "cold"):
        l = levers[medians[b]["j"]]
        g = l["gap"]["Geslin"]["arrangements"]["registered"]
        med_out[b] = {**medians[b], "id": l["id"], "share_analytic": g["share_analytic"],
                      "share_simulated": g["share_simulated"],
                      "median_gap_with": g["with"]["median"], "median_gap_without": l["gap"]["Geslin"]["without"]["median"],
                      "median_gap_diff_pp": 100.0 * g["median_diff"], "mean_gap_diff_pp": 100.0 * g["mean_diff"],
                      "p95_gap_diff_pp": 100.0 * g["p95_diff"],
                      "pairs_needed_Geslin": l["pairs"]["Geslin"]["pairs_needed"],
                      "modules_needed_Geslin": l["pairs"]["Geslin"]["modules_needed"],
                      "pairs_needed_KIT": l["pairs"]["KIT"]["pairs_needed"],
                      "measures_52": l["measures_52"]}
    named = {}
    for k in ("s_b", "s_w"):
        l = [x for x in levers if x["id"] == f"Stage 7 {k}"][0]
        named[k] = {"id": l["id"], "s_pct_per_K": l["s_pct_per_K"],
                    "pairs_needed_Geslin": l["pairs"]["Geslin"]["pairs_needed"],
                    "modules_needed_Geslin": l["pairs"]["Geslin"]["modules_needed"],
                    "pairs_needed_KIT": l["pairs"]["KIT"]["pairs_needed"]}
    worst = max(levers, key=lambda l: abs(l["measures_52"]["ii_rate_change_rel"]))
    res = {"decision": "D107", "offsets": {k: v.tolist() for k, v in OFFSETS.items()}, "offsets_0227": OFF_LO.tolist(),
           "spreads_C": [SPREAD_HI, SPREAD_LO], "modules_per_lever_and_arrangement": n_mod,
           "modules_for_pairs": n_pairs_mod, "seeds": {"gap": [C.SEED, f"{seed_gap} + j"], "pairs": [C.SEED, f"{seed_pairs} + j"],
                                                       "v7": [C.SEED, SEED_V7, "band (0 warm, 1 cold)", "worker"]},
           "floors": {k: {kk: floors[k][kk] for kk in ("mean", "p95", "mu", "sigma", "sd_e", "sd_e_normal_shape")} for k in floors},
           "levers": levers, "band_medians": med_out, "named": named,
           "largest_rate_change": {"id": worst["id"], "s_pct_per_K": worst["s_pct_per_K"], **worst["measures_52"]},
           "paper_52": {"value_pct": 5.2, "E_lost_pct": [-7.83, -7.42],
                        "compared_quantities_differ": ("the paper's 5.2 % is the relative change in a simulated module's "
                                                       "energy loss over 500 cycles after its cells were rearranged, which "
                                                       "also changed their currents; this study's is what temperature alone "
                                                       "implies through a measured lever")},
           "V7": v7, "wall_s": time.time() - t0}
    if out_json:
        os.makedirs(os.path.dirname(out_json), exist_ok=True)
        json.dump(res, open(out_json, "w"), indent=1, default=C._default)
    if out_csv:
        write_csv(res, out_csv)
    if v7_out:
        os.makedirs(os.path.dirname(v7_out), exist_ok=True)
        json.dump(v7, open(v7_out, "w"), indent=1, default=C._default)
    return res


def write_csv(res, path):
    cols = ["j", "id", "source", "cell", "chemistry", "conditions", "s_pct_per_K", "ci95_lo", "ci95_hi",
            "divergence_at_0471_pct", "share_analytic_Geslin", "share_simulated_Geslin", "median_gap_without_Geslin",
            "median_gap_with_Geslin", "median_gap_diff_pp_Geslin", "mean_gap_diff_pp_Geslin", "p95_gap_diff_pp_Geslin",
            "pairs_needed_Geslin", "modules_needed_Geslin", "pairs_needed_KIT", "i_change_hot_cold_lnL_pct",
            "ii_rate_change_pct", "file", "key"]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for l in res["levers"]:
            g = l["gap"]["Geslin"]
            r = g["arrangements"]["registered"]
            w.writerow([l["j"], l["id"], l["source"], l["cell"], l["chemistry"], l["conditions"], repr(l["s_pct_per_K"]),
                        repr(l["ci95"][0]), repr(l["ci95"][1]), repr(l["measures_52"]["divergence_at_0471_pct"]),
                        repr(r["share_analytic"]), repr(r["share_simulated"]), repr(g["without"]["median"]),
                        repr(r["with"]["median"]), repr(100.0 * r["median_diff"]), repr(100.0 * r["mean_diff"]),
                        repr(100.0 * r["p95_diff"]), l["pairs"]["Geslin"]["pairs_needed"],
                        l["pairs"]["Geslin"]["modules_needed"], l["pairs"]["KIT"]["pairs_needed"],
                        repr(l["measures_52"]["i_change_hot_cold_lnL_pct"]), repr(l["measures_52"]["ii_rate_change_pct"]),
                        l["file"], l["key"]])


# ------------------------------------------------------------------------------------------------------- code test
def code_test():
    """Before any outcome: the code on synthetic levers and test seeds. Prints only pass or fail, and timings."""
    fails = []

    def check(ok, msg):
        print(("PASS " if ok else "FAIL ") + msg, flush=True)
        if not ok:
            fails.append(msg)

    floors = S5.noise()
    # the band's archived part, read and checked against D56's listing
    fake = {"registered": {"point": {k: 0.0 for k in PART_A_CONDITIONS}, "bootstrap": {"q": {k: {"ci95": [0.0, 0.0]} for k in PART_A_CONDITIONS}}}}
    lv = band(fake)
    check(len(lv) == 40, "the band holds 40 levers")
    ids = {l["id"]: l for l in lv}
    for key, want in (("KIT 10-100 1.67/1.00C 10 to 25 C", -11.5906), ("KIT 0-100 0.33/0.33C 25 to 40 C", 1.3029),
                      ("Sandia LFP 15 to 25 C", 3.3718), ("Sandia NMC 25 to 35 C", -2.4432),
                      ("Stage 6 pooled s_w", -2.5475), ("Stage 6 Attia s_b", 6.5289)):
        check(key in ids and round(ids[key]["s_pct_per_K"], 4) == want, f"{key} reads {want} % per K")
    med = medians_in_band(lv)
    check(med["warm"]["j"] == 5 and med["cold"]["j"] == 12, "the band medians are levers 5 and 12 of the band")
    # the gap on a hand example
    check(abs(float(gap(np.log(np.array([1.0, 1.1, 0.9, 1.0])))) - 0.2) < 1e-15, "the gap of (1, 1.1, 0.9, 1) is 0.2")
    # analytic share at the warm band median, as the predictions computed it
    sh = share_analytic(1.3029423647732621, 0.03081125, floors["Geslin"]["sd_e"])
    check(abs(sh - 0.005245) < 2e-6, f"analytic share at +1.3029 % per K is 0.525 % (got {100 * sh:.4f} %)")
    check(abs(float(np.var(OFFSETS["registered"])) - 0.03081125) < 1e-15, "v_T of the registered offsets is 0.03081125 K^2")
    # the 5.2 % measure (ii) against its second-order form and against the direct exp form
    for s in (1.0, -3.58, 11.59):
        m = measures_52(s)
        so = (s / 100.0) ** 2 * (np.var(OFFSETS["registered"]) - np.var(OFF_LO)) / 2.0
        direct = np.mean(np.exp((s / 100.0) * OFFSETS["registered"])) / np.mean(np.exp((s / 100.0) * OFF_LO)) - 1.0
        check(abs(m["ii_rate_change_rel"] / so - 1.0) < 0.01 and abs(m["ii_rate_change_rel"] - direct) < 1e-13,
              f"measure (ii) at {s} % per K agrees with its second-order and direct forms")
        check(abs(m["i_change_hot_cold_lnL_pct"] - abs(s) * 0.244) < 1e-12, f"measure (i) at {s} % per K is |s| x 0.244")
    # synthetic levers on test seeds: gap, shares, pairs, V7 machinery
    syn = [{"id": f"synthetic {s}", "s_pct_per_K": s, "j": j, "source": "test", "cell": "-", "chemistry": "-",
            "conditions": "-", "ci95": [s - 1, s + 1], "file": "-", "key": "-"}
           for j, s in enumerate((2.5, -4.0, 8.0, 25.0, -25.0, 1.0))]
    names = ("Stage 7 s1", "Stage 7 s2", "Stage 7 s_b", "Stage 7 s_w", "Stage 7 s_pf", "synthetic 1.0")
    for l, nm in zip(syn, names):
        l["id"] = nm
    t0 = time.time()
    res = run(None, None, None, None, n_mod=100_000, n_pairs_mod=200_000, n_exp=2000, seed_gap=900, seed_pairs=950,
              seed_v7_tail=(99,), levers=syn, medians={"warm": {"label": "test", "secant": "-", "s_pct_per_K": 25.0, "j": 3},
                                                       "cold": {"label": "test", "secant": "-", "s_pct_per_K": -25.0, "j": 4}},
              quiet=True)
    check(res["V7"]["share"]["pass"] and len(res["V7"]["share"]["levers"]) >= 4,
          f"simulated shares within 2 % of analytic on synthetic levers ({len(res['V7']['share']['levers'])} with share > 1 %)")
    for b in ("warm", "cold"):
        r = res["V7"]["power"]["cases"][b]
        check(r["pass"], f"simulated power at the calculated n ({r['pairs']} pairs) for the synthetic {b} lever: {r['power']:.4f}")
    g = res["levers"][5]["gap"]
    check(all(abs(g[m]["arrangements"]["registered"]["noise_mean_square"] / g[m]["arrangements"]["registered"]["noise_mean_square_expected"] - 1) < 0.02
              for m in NOISE), "each noise model's mean square is sd(e)^2 / 2 within 2 %")
    w0 = [l["gap"]["Geslin"]["without"]["median"] for l in res["levers"]]
    check(len(set(w0)) == len(w0), "each lever has its own draws (seed 300 + j)")
    lone = gap_lever((25.0, [C.SEED, 900 + 3], 100_000, floors))
    check(lone["Geslin"]["arrangements"]["registered"]["with"] == res["levers"][3]["gap"]["Geslin"]["arrangements"]["registered"]["with"],
          "a lever's result does not depend on the pool or on the other levers")
    print(f"synthetic run {time.time() - t0:.0f} s")
    # time per experiment-pair for the V7 run at the band medians
    t1 = time.time()
    v7_worker((1.3, 50_000, 4, [C.SEED, SEED_V7, 98], floors["Geslin"]["mu"], floors["Geslin"]["sigma"], 24_000_000))
    per = (time.time() - t1) / (4 * 50_000)
    print(f"V7 cost: {1e6 * per:.2f} microseconds per pair on one process")
    print("ALL PASS" if not fails else f"FAILED: {len(fails)}")
    return not fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--partA", default=C.path("results", "stage7_partA.json"))
    ap.add_argument("--out", default=C.path("results", "stage7_partC.json"))
    ap.add_argument("--csv", default=C.path("results", "stage7_partC_levers.csv"))
    ap.add_argument("--v7-out", default=C.path("verification", "stage7", "v7.json"))
    a = ap.parse_args()
    if a.test:
        sys.exit(0 if code_test() else 1)
    partA = json.load(open(a.partA))
    res = run(partA, a.out, a.csv, a.v7_out)
    print(f"Part C written ({res['wall_s']:.0f} s); V7 {'PASS' if res['V7']['pass'] else 'FAIL'}")


if __name__ == "__main__":
    main()
