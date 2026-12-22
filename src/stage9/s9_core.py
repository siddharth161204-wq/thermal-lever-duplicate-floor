"""Stage 9: the definitions every part shares (DECISIONS.md D151 to D157). numpy; scipy only in the design.

- LEVERS: the forty levers of results/stage7_partC_levers.csv, the bands of D57, the lever measured inside packs.
- share: D131 (5)'s analytic form, unchanged.
- resolution: the interval of v_T from the thermocouples alone (D152).
- floors: the four floors of the band (D154): the dynamic-cycling floor at its registered value and at the two ends of
  the interval of its root mean square, and the KIT floor, each as Stage 4's log-normal shape.
- within_n, within_power: the within-module design (D156); pair_design: the registered comparison (D131 (5) to (7)).
"""
import csv
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
for _p in (SRC, os.path.join(SRC, "stage4"), os.path.join(SRC, "stage5"), os.path.join(SRC, "stage7"),
           os.path.join(SRC, "stage8"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SEED = 20261222
SD_E = 0.04454298465298393                                  # D61, D131: the registered dynamic-cycling floor
SD_E_KIT = 0.10412996462328801
WARM = list(range(5, 28, 2)) + [32]                         # D57
COLD = list(range(6, 29, 2)) + [29, 31, 33]
MEDIAN = {"warm": 5, "cold": 12}
PACK = 3                                                    # Stage 7's s_w, +5.3371 % per K, measured inside packs
NINE = ["M1_NMC_Unaged_R0_T10", "M2_NMC_Unaged_R1_T10", "M1_NMC_Unaged_R3_T10",
        "M1_NMC_Unaged_R0_T25", "M2_NMC_Unaged_R1_T25", "M1_NMC_Unaged_R3_T25",
        "M1_NMC_Unaged_R0_T40", "M2_NMC_Unaged_R1_T40", "M1_NMC_Unaged_R3_T40"]
FIGURE = ("M1_NMC_Unaged_R0_T10", "M1_NMC_Unaged_R0_T25", "M1_NMC_Unaged_R0_T40")
D2_4 = 2.0587507460                                         # the mean range of four standard normal values
CHI2_3_95 = 7.814727903251179                               # the 95 % point of chi-square with 3 degrees of freedom
Q_BALL = math.sqrt(CHI2_3_95 / 4.0)                         # 1.3977: in units of u, on the population sd of four offsets
T_IND = 60.0                                                # one independent reading a minute (D152)
REST_S = 600.0                                              # the rest reading's window (D118 (1))
ALPHA, POWER = 0.05, 0.80
P11_PAIRS, P11_POINTS, P11_SHARE = 1000, 1.0, 0.05


# ------------------------------------------------------------------------------------------------------- records
def band_of(T_C):
    return "cold" if int(T_C) == 10 else "warm"


def levers():
    with open(os.path.join(ROOT, "results", "stage7_partC_levers.csv"), newline="") as f:
        out = {int(r["j"]): float(r["s_pct_per_K"]) for r in csv.DictReader(f)}
    if sorted(out) != list(range(40)):
        raise SystemExit("stage7_partC_levers.csv does not hold the forty levers")
    return out


def stage8_tables():
    """(tests, cells) from Stage 8's committed laptop tables: label -> row; label -> the four cells' rows by position."""
    base = os.path.join(ROOT, "results", "stage8_laptop", "main")
    with open(os.path.join(base, "tests.csv"), newline="") as f:
        tests = {r["label"]: r for r in csv.DictReader(f)}
    cells = {}
    with open(os.path.join(base, "cells.csv"), newline="") as f:
        for r in csv.DictReader(f):
            cells.setdefault(r["label"], {})[int(r["position"])] = r
    if len(tests) != 54 or any(sorted(c) != [1, 2, 3, 4] for c in cells.values()):
        raise SystemExit("Stage 8's tables do not hold 54 tests of four cells")
    return tests, {l: [c[i] for i in (1, 2, 3, 4)] for l, c in cells.items()}


# --------------------------------------------------------------------------------------------- offsets and share
def offsets(x):
    x = np.asarray(x, float)
    return x - x.mean()


def v_pop(x):
    return float(np.var(np.asarray(x, float)))


def share(s_pct, v_T, sd_e=SD_E):
    """D131 (5): s^2 v_T / (s^2 v_T + sd(e)^2 / 2), s in per cent per K."""
    a = (s_pct / 100.0) ** 2 * v_T
    return a / (a + sd_e ** 2 / 2.0)


# ---------------------------------------------------------------------------------------------------- resolution
def error_sd(F, scatter, n_eff_s, rest_readings=None):
    """D152: u, the error (K) of one cell's offset over a window, from the thermocouples alone.

    u^2 = (F / d2)^2 + mean(s_i^2) (T_IND / 600 s + T_IND / T_eff); without the rest correction, the sample variance of
    the four readings at rest is added. F: the test's rest floor; scatter: the four scatters at rest; n_eff_s: the
    window's effective length in seconds, (integral of the weight)^2 / (integral of its square)."""
    if np.ndim(n_eff_s):                                   # a weight of each cell's own: a length for each cell
        s = np.asarray(scatter, float)
        u2 = (F / D2_4) ** 2 + float(np.mean(s * s * (T_IND / REST_S + T_IND / np.asarray(n_eff_s, float))))
    else:
        s2 = float(np.mean(np.asarray(scatter, float) ** 2))
        u2 = (F / D2_4) ** 2 + s2 * (T_IND / REST_S + T_IND / n_eff_s)
    if rest_readings is not None:
        u2 += float(np.var(np.asarray(rest_readings, float), ddof=1))
    return math.sqrt(u2)


def resolution(v_T, u):
    """D152: the interval of v_T that holds every set of true offsets within the errors' 95 % ball of the measured ones.

    sd_true lies in [max(0, sd - Q_BALL u), sd + Q_BALL u]; resolved when the lower end is above zero. The noise adds
    0.75 u^2 to v_T on average: v_less_noise is v_T less that, not below zero, reported beside."""
    sd = math.sqrt(v_T)
    lo, hi = max(0.0, sd - Q_BALL * u), sd + Q_BALL * u
    return {"u_K": u, "sd_K": sd, "v_lo_K2": lo * lo, "v_hi_K2": hi * hi, "resolved": bool(lo > 0.0),
            "v_less_noise_K2": max(0.0, v_T - 0.75 * u * u)}


# -------------------------------------------------------------------------------------------------------- floors
def floors():
    """D154: name -> {mu, sigma, sd_e}. The interval's ends keep D61's sigma and shift mu."""
    import s5_inputs as S5
    reg = S5.noise()
    if reg["Geslin"]["sd_e"] != SD_E or reg["KIT"]["sd_e"] != SD_E_KIT:
        raise SystemExit("a registered floor differs from D61")
    f9 = json.load(open(os.path.join(ROOT, "results", "stage9_floor.json")))
    lo, hi = f9["band"]["sd_e_lo"], f9["band"]["sd_e_hi"]
    g = {k: reg["Geslin"][k] for k in ("mu", "sigma", "sd_e")}
    out = {"point": g}
    for name, v in (("lo", lo), ("hi", hi)):
        out[name] = {"mu": g["mu"] + math.log(v / g["sd_e"]), "sigma": g["sigma"], "sd_e": v}
    out["KIT"] = {k: reg["KIT"][k] for k in ("mu", "sigma", "sd_e")}
    return out


def cell_noise(Z, S, f):
    """D107 (2): each cell's deviation in ln L is S X / sqrt 2, X log-normal, S = +-1."""
    return S * np.exp(f["mu"] + f["sigma"] * Z) / math.sqrt(2.0)


# -------------------------------------------------------------------------------------------- within-module design
def power_nct(nc, df):
    """Two-sided power at 5 % of a t-test with df degrees of freedom and noncentrality nc >= 0 (the far tail is set to
    zero where it is below 1e-12, as Stage 4's power_t does)."""
    from scipy import stats
    tc = float(stats.t.ppf(1.0 - ALPHA / 2.0, df))
    up, lo = float(stats.nct.sf(tc, df, nc)), float(stats.nct.cdf(-tc, df, nc))
    if not math.isfinite(up):
        raise SystemExit("noncentral t undefined at df %g, nc %g" % (df, nc))
    if not math.isfinite(lo):
        if stats.norm.cdf(-nc) > 1e-12:
            raise SystemExit("noncentral t's lower tail undefined at df %g, nc %g" % (df, nc))
        lo = 0.0
    return up + lo


def within_power(N, s_pct, v_T, sd_e=SD_E):
    """D156: N modules of four cells, ln L_ij = a_j - s t_ij + e_ij, slope by least squares with a constant a module.
    Var(slope) = (sd_e^2 / 2) / (4 N v_T); 4N - N - 1 = 3N - 1 degrees of freedom."""
    nc = abs(s_pct) / 100.0 * math.sqrt(4.0 * N * v_T) / (sd_e / math.sqrt(2.0))
    return power_nct(nc, 3 * N - 1)


def within_n(s_pct, v_T, sd_e=SD_E):
    """The smallest N >= 1 whose power reaches 0.80; None if v_T is zero."""
    if not v_T > 0 or s_pct == 0:
        return None
    if within_power(1, s_pct, v_T, sd_e) >= POWER:
        return 1
    lo, hi = 1, 2
    while within_power(hi, s_pct, v_T, sd_e) < POWER:
        lo, hi = hi, 2 * hi
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if within_power(mid, s_pct, v_T, sd_e) >= POWER:
            hi = mid
        else:
            lo = mid
    return hi


def within_sim(args):
    """(rejections, experiments, sum of the slopes): n_exp experiments of N identical modules at offsets t, D107 (2)'s
    noise, the regression itself. args: (s_pct, t, N, f, n_exp, seed)."""
    from scipy import stats
    s_pct, t, N, f, n_exp, seed = args
    t = offsets(t)
    rng = np.random.default_rng(seed)
    tc = float(stats.t.ppf(1.0 - ALPHA / 2.0, 3 * N - 1))
    Sxx = N * float(t @ t)
    per = max(1, int(6_000_000 // (4 * N)))
    rej, done, slopes = 0, 0, 0.0
    while done < n_exp:
        k = min(per, n_exp - done)
        Z = rng.standard_normal((k, N, 4))
        S = rng.integers(0, 2, size=(k, N, 4), dtype=np.int8) * 2.0 - 1.0
        y = -(s_pct / 100.0) * t + cell_noise(Z, S, f)
        y -= y.mean(axis=2, keepdims=True)                   # a constant a module
        b = np.einsum("knc,c->k", y, t) / Sxx                # the slope on t; s-hat = -b
        rss = np.einsum("knc,knc->k", y, y) - b * b * Sxx
        T = b / np.sqrt(rss / (3 * N - 1) / Sxx)
        rej += int(np.count_nonzero(np.abs(T) > tc))
        slopes += float(-b.sum())
        done += k
    return rej, done, slopes


# ------------------------------------------------------------------------------------------- the registered design
def gap_and_pairs(args):
    """D107 (2) and D131 (5) to (7) for one module, window, lever and floor: the gap's rise and, with n_pairs > 0, the
    pairs of the first-to-last comparison, each simulated number with its Monte Carlo standard error.
    args: (o, s_pct, f, n_gap, n_pairs, seed_gap, seed_pairs)."""
    import s7_partC as S7
    import experiment as EX4
    o, s_pct, f, n_gap, n_pairs, seed_gap, seed_pairs = args
    o = offsets(o)
    a = (s_pct / 100.0) ** 2 * float(np.var(o))
    Z, S = S7.draws(seed_gap, n_gap)
    e = cell_noise(Z, S, f)
    x = -(s_pct / 100.0) * o + e
    G0, G1 = S7.gap(e), S7.gap(x)
    x2 = x * x
    M = float(x2.mean())
    B = 50
    d = [float(np.median(G1[b::B]) - np.median(G0[b::B])) for b in range(B)]
    out = {"share_analytic": a / (a + f["sd_e"] ** 2 / 2.0), "share_simulated": a / M,
           "share_simulated_mcse": a / M * float(x2.mean(axis=1).std(ddof=1)) / math.sqrt(n_gap) / M,
           "median_gap_without": float(np.median(G0)), "median_gap_with": float(np.median(G1)),
           "median_gap_diff_points": 100.0 * float(np.median(G1) - np.median(G0)),
           "median_gap_diff_points_mcse": 100.0 * float(np.std(d, ddof=1)) / math.sqrt(B)}
    if n_pairs:
        del Z, S, e, x, x2, G0, G1
        Z, S = S7.draws(seed_pairs, n_pairs)
        e = cell_noise(Z, S, f)
        G0, G1 = S7.gap(e), S7.gap(-(s_pct / 100.0) * o + e)
        D = G1 - G0
        delta, se = float(D.mean()), float(D.std(ddof=1)) / math.sqrt(n_pairs)
        sd = math.sqrt(float(G1.var(ddof=1)) + float(G0.var(ddof=1)))
        n = EX4.n_required(delta, sd)
        out.update({"delta": delta, "delta_mcse": se, "sd_pair": sd, "pairs_needed": n,
                    "pairs_needed_mcse": None if n is None else 2.0 * n * se / delta})
    return out


def clauses(rec):
    """Stage 8's P11: share below 5 %, median gap raised by less than one point, more than 1,000 pairs (none counts)."""
    n = rec.get("pairs_needed")
    return (rec["share_analytic"] < P11_SHARE, rec["median_gap_diff_points"] < P11_POINTS, n is None or n > P11_PAIRS)
