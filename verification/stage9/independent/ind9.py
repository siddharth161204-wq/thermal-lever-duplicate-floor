#!/usr/bin/env python3
"""Stage 9, the independent recomputation, the workspace part (verification/stage9/SPEC.md, sections 3 to 7).

Written from that SPEC, DECISIONS.md D107, D118, D126, D131 and D150 to D159, predictions_stage9.md and
verification/stage8/SPEC.md alone; the study's own Stage 9 code was not seen. Called unchanged: Stage 5's
s5_inputs.noise, Stage 4's experiment.n_required, Stage 7's s7_partC.draws and gap.

Usage:
  python -I ind9.py --laptop DIR --out RESULTS.json [--quick] [--replicate r] [--workers N] [--no-stage8-check]

--laptop is the folder ind9_laptop.py wrote. --quick cuts the gap to 4,000 modules, the pairs to 20,000 and the power
check to 400 experiments. --replicate r (1 to 20) appends r to every seed. --no-stage8-check leaves out SPEC 2.7, for
the made-up archive. All of it is recorded under meta/. A failed check prints a line starting "STOP:", exits with
code 3 and writes nothing.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"

import argparse
import csv
import json
import math
import platform
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for _p in ("stage4", "stage5", "stage7"):
    _d = os.path.join(ROOT, "src", _p)
    if _d not in sys.path:
        sys.path.insert(0, _d)

import numpy as np
import scipy
from scipy import stats

import experiment as EX4        # Stage 4, unchanged: n_required
import s5_inputs as S5          # Stage 5, unchanged: noise
import s7_partC as S7           # Stage 7, unchanged: draws, gap

# ---------------------------------------------------------------------------------------------------- fixed by the SPEC
SEED0 = 20261222
KIND_GAP, KIND_PAIRS, KIND_POWER = 1, 2, 3
WINDOWS = ("cycle", "discharge", "charge_after", "charges", "loaded", "repeated", "throughput_own", "throughput_module")
SCORED = WINDOWS[:7]
CORR = ("cor", "unc")
FLOORS = ("point", "lo", "hi", "KIT")
SD_E_POINT, SD_E_KIT = 0.04454298465298393, 0.10412996462328801
D2 = 2.0587507460
CHI2_95_3 = 7.814727903251179
Q = math.sqrt(CHI2_95_3 / 4.0)
WARM = tuple(range(5, 28, 2)) + (32,)
COLD = tuple(range(6, 29, 2)) + (29, 31, 33)
MEDIAN = {10: 12, 25: 5, 40: 5}
PACK = 3
TIE = 1e-12
N_GAP, N_PAIRS, N_EXP, PARTS = 100_000, 1_000_000, 10_000, 50
N_SIM_MAX = 20_000
BLOCK = 4_000
NINE = tuple("%s_NMC_Unaged_R%d_T%d" % (m, r, T) for r, m in ((0, "M1"), (1, "M2"), (3, "M1")) for T in (10, 25, 40))
SQ2 = math.sqrt(2.0)


class Stop(Exception):
    pass


# ================================================================================================ section 3
def warmest(x):
    """The position (1 to 4) of the largest; none if another lies within 1e-12 K of it."""
    order = sorted(range(4), key=lambda i: -x[i])
    return None if x[order[0]] - x[order[1]] <= TIE else order[0] + 1


def resolution(x, F, scatter, eff, rest=None):
    """SPEC 3.2 to 3.4 for one window's four means x; rest is given for the uncorrected means only."""
    m = math.fsum(x) / 4.0
    o = [v - m for v in x]
    v_T = math.fsum(d * d for d in o) / 4.0
    sd = math.sqrt(v_T)
    u2 = (F / D2) ** 2 + math.fsum(s * s * (60.0 / 600.0 + 60.0 / T) for s, T in zip(scatter, eff)) / 4.0
    if rest is not None:
        r = math.fsum(rest) / 4.0
        u2 += math.fsum((v - r) ** 2 for v in rest) / 3.0
    u = math.sqrt(u2)
    lo, hi = max(0.0, sd - Q * u), sd + Q * u
    return {"rise": list(x), "offset": o, "sd_K": sd, "v_T_K2": v_T, "u_K": u, "v_lo_K2": lo * lo, "v_hi_K2": hi * hi,
            "resolved": lo > 0.0, "v_less_noise_K2": max(0.0, v_T - 0.75 * u2), "warmest": warmest(x)}


# ================================================================================================ section 4
def share(s_pct, v, sd_e):
    a = (s_pct / 100.0) ** 2 * v
    return a / (a + sd_e * sd_e / 2.0)


def floor_table():
    """SPEC 4.1: each floor's sd_e, mu and sigma."""
    n = S5.noise()
    with open(os.path.join(ROOT, "results", "stage9_floor.json"), encoding="utf-8") as f:
        band = json.load(f)["band"]
    g, k = n["Geslin"], n["KIT"]
    if g["sd_e"] != SD_E_POINT or k["sd_e"] != SD_E_KIT:
        raise Stop("a floor's sd(e) differs from SPEC 4.1")
    out = {"point": {"sd_e": g["sd_e"], "mu": g["mu"], "sigma": g["sigma"]},
           "KIT": {"sd_e": k["sd_e"], "mu": k["mu"], "sigma": k["sigma"]}}
    for name in ("lo", "hi"):
        sd = float(band["sd_e_" + name])
        out[name] = {"sd_e": sd, "mu": g["mu"] + math.log(sd / g["sd_e"]), "sigma": g["sigma"]}
    return out


def seed_of(kind, w, c, f, number, j, rep):
    s = [SEED0, kind, WINDOWS.index(w), CORR.index(c), FLOORS.index(f), number, j]
    return s if rep is None else s + [rep]


def noise(Z, S, fl):
    return S * np.exp(fl["mu"] + fl["sigma"] * Z) / SQ2


def gap_numbers(s_pct, o, v_T, fl, seed, n):
    """SPEC 4.3 and 4.4, the 100,000 modules."""
    Z, S = S7.draws(seed, n)
    e = noise(Z, S, fl)
    x = -(s_pct / 100.0) * np.asarray(o) + e
    G0, G1 = S7.gap(e), S7.gap(x)
    per_module = np.mean(x * x, axis=1)
    ms = float(np.mean(per_module))
    sh = (s_pct / 100.0) ** 2 * v_T / ms
    m0, m1 = float(np.median(G0)), float(np.median(G1))
    parts = [float(np.median(G1[b::PARTS]) - np.median(G0[b::PARTS])) for b in range(PARTS)]
    return {"share_simulated": sh,
            "share_simulated_mcse": sh / ms * float(np.std(per_module, ddof=1)) / math.sqrt(n),
            "median_gap_without": m0, "median_gap_with": m1, "median_gap_diff_points": 100.0 * (m1 - m0),
            "median_gap_diff_points_mcse": 100.0 * float(np.std(parts, ddof=1)) / math.sqrt(PARTS)}


def pair_numbers(s_pct, o, fl, seed, n):
    """SPEC 4.3 and 4.4, the 1,000,000 modules."""
    Z, S = S7.draws(seed, n)
    shift = (s_pct / 100.0) * np.asarray(o)
    G0, G1 = np.empty(n), np.empty(n)
    for a in range(0, n, BLOCK):                     # row by row the same numbers, in blocks that fit the cache
        q = slice(a, a + BLOCK)
        e = noise(Z[q], S[q], fl)
        G0[q], G1[q] = S7.gap(e), S7.gap(e - shift)
    D = G1 - G0
    delta = float(np.mean(D))
    se = float(np.std(D, ddof=1)) / math.sqrt(n)
    sd = math.sqrt(float(np.var(G1, ddof=1)) + float(np.var(G0, ddof=1)))
    need = EX4.n_required(delta, sd) if delta > 0 else None
    return {"delta": delta, "delta_mcse": se, "sd_pair": sd, "pairs_needed": None if need is None else int(need),
            "pairs_needed_mcse": None if need is None else 2.0 * need * se / delta}


# ================================================================================================ section 5
def power_within(N, s_pct, v_T, sd_e):
    """SPEC 5.1: the two-sided 5 % t test's power at N modules, both tails, 3N - 1 degrees of freedom."""
    df = 3 * N - 1
    nc = abs(s_pct) / 100.0 * math.sqrt(4.0 * N * v_T) / (sd_e / SQ2)
    tc = float(stats.t.isf(0.025, df))
    up, low = float(stats.nct.sf(tc, df, nc)), float(stats.nct.cdf(-tc, df, nc))
    if not math.isfinite(low):                       # scipy gives nan far out; the tail lies below Phi(-nc)
        if stats.norm.sf(nc) > 1e-12:
            raise Stop("the noncentral t's lower tail is undefined at N = %d" % N)
        low = 0.0
    if not math.isfinite(up):
        raise Stop("the noncentral t's upper tail is undefined at N = %d" % N)
    return up + low


def modules_within(s_pct, v_T, sd_e, target=0.80):
    """The smallest N from 1 whose power reaches the target, and the power there; none if v_T is zero."""
    if not (v_T > 0.0 and s_pct != 0.0):
        return None, None
    above = 1
    while power_within(above, s_pct, v_T, sd_e) < target:
        above *= 2
    below = above // 2                               # below fails (or is 0), above passes
    while above - below > 1:
        mid = (above + below) // 2
        if power_within(mid, s_pct, v_T, sd_e) >= target:
            above = mid
        else:
            below = mid
    return above, power_within(above, s_pct, v_T, sd_e)


def slope_tests(y, t):
    """The slope on t with a constant for each module: y (experiments, modules, cells), t the cells' offsets, the same
    in every module. Returns the slope and its t value for each experiment (3N - 1 degrees of freedom)."""
    N = y.shape[1]
    d = t - np.mean(t)
    dd = N * float(np.dot(d, d))
    b = (y @ d).sum(axis=1) / dd
    within = np.einsum("knc,knc->k", y, y) - y.shape[2] * np.sum(np.mean(y, axis=2) ** 2, axis=1)
    rss = within - b * b * dd
    return b, b / np.sqrt(rss / (3 * N - 1) / dd)


def simulated_power(N, s_pct, o, fl, seed, n_exp):
    """SPEC 5.2: the share of n_exp experiments of N modules whose |t| exceeds the critical value."""
    rng = np.random.default_rng(seed)
    t = np.asarray(o, dtype=float)
    tc = float(stats.t.isf(0.025, 3 * N - 1))
    block = max(1, 20_000 // N)                      # experiments at a time: at most 80,000 cells, which fit the cache
    hits = done = 0
    while done < n_exp:
        k = min(block, n_exp - done)
        cells = k * N * 4
        e = np.exp(rng.normal(fl["mu"], fl["sigma"], cells))
        bits = np.unpackbits(np.frombuffer(rng.bytes((cells + 7) // 8), dtype=np.uint8))[:cells]
        e *= bits * (2.0 / SQ2) - 1.0 / SQ2
        y = e.reshape(k, N, 4)
        y -= (s_pct / 100.0) * t
        hits += int(np.count_nonzero(np.abs(slope_tests(y, t)[1]) > tc))
        done += k
    return hits / n_exp


# ================================================================================================ the tasks
def case_task(a):
    """One case of SPEC 4.3 with its within-module design (5.1)."""
    key, number, o, v_T, s_pct, fl, n_gap, n_pairs, rep = a
    _, w, c, f, j = key
    r = gap_numbers(s_pct, o, v_T, fl, seed_of(KIND_GAP, w, c, f, number, j, rep), n_gap)
    r.update(pair_numbers(s_pct, o, fl, seed_of(KIND_PAIRS, w, c, f, number, j, rep), n_pairs))
    N, p = modules_within(s_pct, v_T, fl["sd_e"])
    pairs = r["pairs_needed"]
    r["clause_share"] = share(s_pct, v_T, fl["sd_e"]) < 0.05
    r["clause_gap"] = r["median_gap_diff_points"] < 1.0
    r["clause_pairs"] = pairs is None or pairs > 1000
    return key, r, {"N": N, "power_formula": p, "modules_ratio": None if N is None or pairs is None else 2.0 * pairs / N}


def power_task(a):
    key, number, N, o, s_pct, fl, n_exp, rep = a
    _, w, c, f, j = key
    return key, simulated_power(N, s_pct, o, fl, seed_of(KIND_POWER, w, c, f, number, j, rep), n_exp)


def run_tasks(fn, tasks, workers):
    if workers == 1:
        return [fn(t) for t in tasks]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, tasks))


# ================================================================================================ section 6
def judge(parts):
    """D159 (4): fails if any part fails; else none if any part cannot be judged; else holds."""
    parts = list(parts)
    if any(p is False for p in parts):
        return False
    return None if any(p is None for p in parts) else True


def between(x, lo, hi):
    return None if x is None else lo <= x <= hi


def scorecard(R, corr="cor", own="throughput_own", settled=False):
    """SPEC 6.1 to 6.7 and 6.9 on the means `corr`, `own` standing for the cycle weighted by throughput, over all
    tests or those settled for the rises. R[label] needs number, temp_c, settled, and W[window][corr] with v_T_K2,
    warmest, resolved and share[(floor, lever)], and sim[(window, corr, "point", lever)] with the three clauses.
    Returns {key: value}; a verdict is True, False or None and its key ends in /verdict."""
    windows = SCORED[:6] + (own,)
    everyone = sorted((l for l in R if R[l]["settled"] or not settled), key=lambda l: R[l]["number"])
    nine = [l for l in NINE if l in everyone]
    out = {}

    def W(l, w):
        return R[l]["W"][w][corr]

    def v(l, w):
        return W(l, w)["v_T_K2"]

    def sh(l, w, f="point", pack=False):
        return W(l, w)["share"][f, PACK if pack else MEDIAN[R[l]["temp_c"]]]

    def count(key, tests, holds, least=None):
        n = sum(1 for l in tests if holds(l))
        out[key + "/count"], out[key + "/of"] = n, len(tests)
        if least is not None:
            out[key + "/verdict"] = n >= least
        return n

    def ratio_median(key, a, b):
        r = [v(l, a) / v(l, b) if v(l, b) > 0 else None for l in everyone]
        out[key + "/of"] = len(r)
        out[key + "/value"] = statistics.median(r) if r and None not in r else None
        return out[key + "/value"]

    # P1
    for part, w, least9, least54 in (("a", "loaded", 6, 36), ("b", "repeated", 8, 45)):
        for name, tests, least in (("nine", nine, least9), ("54", everyone, least54)):
            count("1/%s_%s" % (part, name), tests, lambda l: v(l, "cycle") < v(l, w) < v(l, "discharge"), least)
        out["1/%s/verdict" % part] = judge(out["1/%s_%s/verdict" % (part, n)] for n in ("nine", "54"))
    # P2
    x = ratio_median("2/a", "charge_after", "discharge")
    out["2/a/verdict"] = None if x is None else x < 0.15
    count("2/b", everyone, lambda l: W(l, "discharge")["warmest"] is not None
          and W(l, "discharge")["warmest"] == W(l, "charge_after")["warmest"], 27)
    # P3
    out["3/a/verdict"] = between(ratio_median("3/a", own, "cycle"), 1.3, 3.5)
    count("3/b", nine, lambda l: v(l, own) > v(l, "cycle"), 7)
    # P4
    four = ("charge_after", "charges", "loaded", "repeated")
    a, b = {}, {}
    for w in windows:
        a[w] = count("4/a/" + w, nine, lambda l: sh(l, w) < 0.05)

        def three(l):
            s = R[l]["sim"][w, corr, "point", MEDIAN[R[l]["temp_c"]]]
            return s["clause_share"] and s["clause_gap"] and s["clause_pairs"]
        b[w] = count("4/b/" + w, nine, three)
    out["4/a/verdict"] = all(a[w] == 9 for w in four) and a[own] >= 8
    out["4/b/verdict"] = all(b[w] == 9 for w in four)
    # P5
    limits = {"charge_after": (0, 1), "charges": (0, 1), "loaded": (0, 2), "repeated": (1, 4), own: (2, 5)}
    for w in windows:
        n = count("5/" + w, nine, lambda l: W(l, w)["resolved"])
        if w in limits:
            out["5/%s/verdict" % w] = between(n, *limits[w])
    # P6
    c6 = {(f, w): count("6/%s/%s" % (f, w), nine, lambda l: sh(l, w, f) < 0.05) for f in FLOORS for w in windows}
    out["6/a/verdict"] = c6["lo", "repeated"] < c6["point", "repeated"] and \
        all(c6["lo", w] == c6["point", w] for w in ("charge_after", "charges", "loaded"))
    out["6/b/verdict"] = all(c6["hi", w] >= c6["point", w] for w in windows)
    out["6/c/verdict"] = all(c6["KIT", w] == 9 for w in windows if w != "discharge")
    # P7
    big = {}
    for w in windows:
        top = max(nine, key=lambda l: sh(l, w, pack=True), default=None)
        big[w] = None if top is None else sh(top, w, pack=True)
        out["7/%s/value" % w], out["7/%s/module" % w], out["7/%s/of" % w] = big[w], top, len(nine)
    out["7/a/verdict"] = judge(None if big[w] is None else big[w] < 0.05 for w in ("charge_after", "charges"))
    out["7/b/verdict"] = between(big["loaded"], 0.025, 0.08)
    out["7/c/verdict"] = between(big["repeated"], 0.04, 0.14)
    out["7/d/verdict"] = between(big[own], 0.05, 0.18)
    # P9
    allof = [(sh(l, w), l, w) for w in windows for l in nine]
    found = {"widest": max(allof, key=lambda z: z[0], default=(None,) * 3),
             "widest_unseen": max((z for z in allof if z[2] not in ("cycle", "discharge")), key=lambda z: z[0],
                                  default=(None,) * 3),
             "narrowest": min(allof, key=lambda z: z[0], default=(None,) * 3)}
    for name, (val, mod, w) in found.items():
        out["9/%s/value" % name], out["9/%s/module" % name], out["9/%s/window" % name] = val, mod, w
    if allof:
        out["9/a/verdict"] = found["widest"][1:] == ("M1_NMC_Unaged_R3_T10", "discharge") and \
            0.03 <= found["widest_unseen"][0] <= 0.12
        val, mod, _ = found["narrowest"]
        out["9/b/verdict"] = val < 0.0002 and (mod == "M2_NMC_Unaged_R1_T25" or R[mod]["temp_c"] == 40)
    else:
        out["9/a/verdict"] = out["9/b/verdict"] = None
    # the predictions
    clauses = {1: "ab", 2: "ab", 3: "ab", 4: "ab", 5: tuple(limits), 6: "abc", 7: "abcd", 9: "ab"}
    for n, cs in clauses.items():
        out["%d/verdict" % n] = judge(out["%d/%s/verdict" % (n, c)] for c in cs)
    if settled:
        out = {k: x for k, x in out.items() if not k.endswith("/verdict")}
    return out


def scorecard8(R):
    """SPEC 6.8, P8: the registered set only."""
    out = {}
    hot, cold1 = "M1_NMC_Unaged_R3_T10", "M2_NMC_Unaged_R1_T25"
    cases = ((hot, "cycle", 0.75, 0.85), (cold1, "cycle", 0.75, 0.85), (hot, "discharge", 0.80, 0.90),
             ("M2_NMC_Unaged_R1_T40", "discharge", 0.75, 0.85))
    verdicts = []
    for l, w, lo, hi in cases:
        r = R[l]["within"][w, "cor", "point", MEDIAN[R[l]["temp_c"]]]
        k = "8/a/%s/%s" % (l, w)
        out[k + "/value"], out[k + "/N"] = r["power_simulated"], r["N"]
        out[k + "/verdict"] = between(r["power_simulated"], lo, hi)
        verdicts.append(out[k + "/verdict"])
    out["8/a/verdict"] = judge(verdicts)
    rep = [R[l]["within"]["repeated", "cor", "point", MEDIAN[R[l]["temp_c"]]] for l in NINE]
    n = rep[NINE.index(hot)]["N"]
    ratios = [r["modules_ratio"] for r in rep if r["modules_ratio"] is not None]
    out["8/b/N/value"], out["8/b/N/verdict"] = n, between(n, 15, 120)
    out["8/b/smallest_ratio/value"] = min(ratios, default=None)
    out["8/b/smallest_ratio/nulls"] = len(rep) - len(ratios)
    out["8/b/smallest_ratio/verdict"] = all(x >= 50.0 for x in ratios)
    out["8/b/verdict"] = judge([out["8/b/N/verdict"], out["8/b/smallest_ratio/verdict"]])
    out["8/verdict"] = judge([out["8/a/verdict"], out["8/b/verdict"]])
    return out


# ================================================================================================ the files
def rows(path):
    if not os.path.isfile(path):
        raise Stop("missing file: %s" % path)
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(x):
    return None if x == "" else float(x)


def flag(x):
    if x not in ("True", "False"):
        raise Stop("a flag that is neither True nor False: %r" % x)
    return x == "True"


def read_laptop(folder):
    R = {}
    for r in rows(os.path.join(folder, "ind9_tests.csv")):
        R[r["label"]] = {"number": int(r["number"]), "temp_c": int(r["temp_c"]), "F_K": float(r["F_K"]),
                         "settled": flag(r["settled_rises"]), "flag_registered": flag(r["flag_registered"]),
                         "usable": flag(r["usable"]), "length": {w: float(r["length_s_" + w]) for w in WINDOWS},
                         "rest": [None] * 4, "scatter": [None] * 4,
                         "means": {w: [None] * 4 for w in WINDOWS}}
    for r in rows(os.path.join(folder, "ind9_cells.csv")):
        i = int(r["position"]) - 1
        R[r["label"]]["rest"][i], R[r["label"]]["scatter"][i] = float(r["rest_C"]), float(r["scatter_K"])
    for r in rows(os.path.join(folder, "ind9_windows.csv")):
        R[r["label"]]["means"][r["window"]][int(r["position"]) - 1] = {
            "cor": num(r["mean_corrected_K"]), "unc": num(r["mean_uncorrected_K"]), "eff": num(r["effective_s"]),
            "rest_part": num(r["rest_part"])}
    if len(R) != 54 or sorted(r["number"] for r in R.values()) != list(range(1, 55)) or any(l not in R for l in NINE):
        raise Stop("the laptop's folder does not hold the 54 tests")
    for l, r in R.items():
        if None in r["rest"] or None in r["scatter"] or any(None in m for m in r["means"].values()):
            raise Stop("the laptop's folder lacks a cell of %s" % l)
    return R


def stage8_check(R):
    """SPEC 2.7: every cell's corrected mean over the cycle and the discharge against Stage 8's, to 1e-9 K."""
    seen, worst = set(), 0.0
    for r in rows(os.path.join(ROOT, "results", "stage8_laptop", "main", "cells.csv")):
        l, i = r["label"], int(r["position"]) - 1
        if l not in R or (l, i) in seen:
            raise Stop("Stage 8's cells.csv holds an unexpected row: %s, position %d" % (l, i + 1))
        seen.add((l, i))
        for w, k in (("cycle", "cycle_mean_rise_K"), ("discharge", "discharge_mean_rise_K")):
            d = abs(R[l]["means"][w][i]["cor"] - float(r[k]))
            worst = max(worst, d)
            if not d <= 1e-9:
                raise Stop("%s, position %d, %s: %.3e K from Stage 8's value" % (l, i + 1, w, d))
    if len(seen) != 216:
        raise Stop("Stage 8's cells.csv holds %d cells, not 216" % len(seen))
    return worst


def read_levers():
    lv = {int(r["j"]): float(r["s_pct_per_K"]) for r in rows(os.path.join(ROOT, "results", "stage7_partC_levers.csv"))}
    if sorted(lv) != list(range(40)) or round(lv[5], 4) != 1.3029 or round(lv[12], 4) != -3.58 or \
            round(lv[PACK], 4) != 5.3371:
        raise Stop("results/stage7_partC_levers.csv is not the forty levers of D107")
    return lv


# ================================================================================================ the run
def analyse(R, levers, floors):
    """SPEC 3 and 4.2 in place: R[label]["W"][window][corr] with the offsets, the interval and the shares."""
    for r in R.values():
        r["source"] = "own" if r["usable"] and not r["flag_registered"] else "module"
        if r["source"] == "module":
            r["means"]["throughput_own"] = r["means"]["throughput_module"]
        med = MEDIAN[r["temp_c"]]
        band = (COLD if r["temp_c"] == 10 else WARM) + (PACK,)
        r["W"], r["sim"], r["within"] = {}, {}, {}
        for w in WINDOWS:
            m = r["means"][w]
            r["W"][w] = {}
            for c in CORR:
                z = resolution([q[c] for q in m], r["F_K"], r["scatter"], [q["eff"] for q in m],
                               r["rest"] if c == "unc" else None)
                z["share"] = {(f, j): share(levers[j], z["v_T_K2"], floors[f]["sd_e"]) for f in FLOORS for j in band}
                for end in ("lo", "hi"):
                    z["share_" + end] = {j: share(levers[j], z["v_%s_K2" % end], SD_E_POINT) for j in (med, PACK)}
                r["W"][w][c] = z


def cases(R):
    """SPEC 4.3: the nine corrected at the four floors and uncorrected at the point; the others corrected at the point."""
    for l in sorted(R, key=lambda l: R[l]["number"]):
        pairs = [("cor", f) for f in FLOORS] + [("unc", "point")] if l in NINE else [("cor", "point")]
        for w in WINDOWS:
            for c, f in pairs:
                for j in (MEDIAN[R[l]["temp_c"]], PACK):
                    yield l, w, c, f, j


def compute(R, levers, floors, n_gap, n_pairs, n_exp, rep, workers):
    analyse(R, levers, floors)
    tasks = []
    for key in cases(R):
        l, w, c, f, j = key
        z = R[l]["W"][w][c]
        tasks.append((key, R[l]["number"], z["offset"], z["v_T_K2"], levers[j], floors[f], n_gap, n_pairs, rep))
    for key, sim, within in run_tasks(case_task, tasks, workers):
        R[key[0]]["sim"][key[1:]] = sim
        R[key[0]]["within"][key[1:]] = within
    todo = []
    for l in NINE:
        for (w, c, f, j), r in R[l]["within"].items():
            if c == "cor" and f == "point":
                r["power_simulated"] = None
                if r["N"] is not None and r["N"] <= N_SIM_MAX:
                    todo.append(((l, w, c, f, j), R[l]["number"], r["N"], R[l]["W"][w][c]["offset"], levers[j],
                                 floors[f], n_exp, rep))
    todo.sort(key=lambda a: -a[2])
    for key, p in run_tasks(power_task, todo, workers):
        R[key[0]]["within"][key[1:]]["power_simulated"] = p


def flat(R):
    """SPEC 7."""
    out = {}
    for l, r in R.items():
        t = "t/%s/" % l
        out[t + "number"] = r["number"]
        out[t + "F_K"], out[t + "settled_rises"] = r["F_K"], r["settled"]
        out[t + "flag_registered"], out[t + "usable"] = r["flag_registered"], r["usable"]
        out[t + "throughput_own/source"] = r["source"]
        for i in range(4):
            out["%sc/%d/scatter_K" % (t, i + 1)] = r["scatter"][i]
            out["%sc/%d/rest_C" % (t, i + 1)] = r["rest"][i]
        for w in WINDOWS:
            out["%s%s/length_s" % (t, w)] = r["length"][w]
            if w.startswith("throughput"):
                for i in range(4):
                    out["%s%s/c/%d/effective_s" % (t, w, i + 1)] = r["means"][w][i]["eff"]
                    out["%s%s/c/%d/rest_part" % (t, w, i + 1)] = r["means"][w][i]["rest_part"]
            for c in CORR:
                z, p = r["W"][w][c], "%s%s/%s/" % (t, w, c)
                for i in range(4):
                    out["%srise_%d" % (p, i + 1)], out["%soffset_%d" % (p, i + 1)] = z["rise"][i], z["offset"][i]
                for k in ("sd_K", "v_T_K2", "u_K", "v_lo_K2", "v_hi_K2", "resolved", "v_less_noise_K2", "warmest"):
                    out[p + k] = z[k]
                for (f, j), x in z["share"].items():
                    out["%sshare/%s/%d" % (p, f, j)] = x
                for k in ("share_lo", "share_hi"):
                    for j, x in z[k].items():
                        out["%s%s/%d" % (p, k, j)] = x
        for part in ("sim", "within"):
            for (w, c, f, j), d in r[part].items():
                for k, x in d.items():
                    out["%s%s/%s/%s/%s/%d/%s" % (t, w, c, part, f, j, k)] = x
    said = {True: "holds", False: "fails", None: None}
    boards = [("P", scorecard(R)), ("P", scorecard8(R)), ("Pbeside/uncorrected", scorecard(R, corr="unc")),
              ("Pbeside/module_weight", scorecard(R, own="throughput_module")),
              ("Pbeside/settled", scorecard(R, settled=True))]
    for prefix, d in boards:
        for k, x in d.items():
            out["%s/%s" % (prefix, k)] = said[x] if k.endswith("verdict") else x
    return out


def main():
    ap = argparse.ArgumentParser(description="Stage 9, the independent recomputation: the workspace part")
    ap.add_argument("--laptop", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--replicate", type=int, default=None)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--no-stage8-check", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    n_gap, n_pairs, n_exp = (4_000, 20_000, 400) if args.quick else (N_GAP, N_PAIRS, N_EXP)
    workers = max(1, min(4, args.workers))
    try:
        if args.replicate is not None and not 1 <= args.replicate <= 20:
            raise Stop("--replicate takes 1 to 20")
        R = read_laptop(args.laptop)
        worst = None if args.no_stage8_check else stage8_check(R)
        compute(R, read_levers(), floor_table(), n_gap, n_pairs, n_exp, args.replicate, workers)
        out = flat(R)
    except Stop as e:
        print("STOP: %s" % e, flush=True)
        sys.exit(3)
    out.update({"meta/quick": args.quick, "meta/replicate": args.replicate, "meta/modules_gap": n_gap,
                "meta/modules_pairs": n_pairs, "meta/experiments": n_exp, "meta/workers": workers,
                "meta/stage8_check": not args.no_stage8_check, "meta/stage8_worst_K": worst,
                "meta/python": platform.python_version(), "meta/numpy": np.__version__,
                "meta/scipy": scipy.__version__, "meta/seconds": round(time.time() - t0, 1)})
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=0, sort_keys=True, allow_nan=False)
    print("done: %d keys, %.1f s" % (len(out), time.time() - t0))


if __name__ == "__main__":
    main()
