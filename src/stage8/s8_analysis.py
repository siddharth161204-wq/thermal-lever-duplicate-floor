#!/usr/bin/env python3
"""Stage 8: the workspace part of the study's analysis (verification/stage8/SPEC.md sections 6.5, 7, 9 and 11).

Reads the laptop part's laptop.json (derived numbers only) and this study's records, and writes one flat JSON file of
results whose keys are SPEC section 9's: the table of Part A item 1, the factorial, whose heat, the currents, Part B
(Stage 1's resolved cell, called unchanged and its field restated by a0_working.resolved_field), Part C (Stage 7's
draws, noise_from and gap and Stage 4's n_required, called unchanged, with D131's seeds) and the scorecard of
predictions_stage8.md with its variants beside.

Usage:
  python3 -I src/stage8/s8_analysis.py --laptop DIR --out RESULTS.json [--quick] [--replicate R] [--partc-only]
                                       [--no-partb] [--workers N]
--quick: Part C with 4,000 and 20,000 modules (recorded); --replicate R: Part C with SPEC 10.5's replicate seeds;
--partc-only: Part C alone (for the replicate runs); --no-partb: no resolved cell (for the tests of this code).
At most 4 worker processes (another study runs on this machine).
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")                      # one thread a process: at most 4 processes in all
import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
for _p in (SRC, os.path.join(SRC, "stage4"), os.path.join(SRC, "stage5"), os.path.join(SRC, "stage7"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SEED = 20261217
N_GAP, N_PAIRS = 100_000, 1_000_000
N_GAP_QUICK, N_PAIRS_QUICK = 4_000, 20_000
WARM = list(range(5, 28, 2)) + [32]                      # D57: 12 KIT 25 to 40 C and Sandia NMC 25 to 35
COLD = list(range(6, 29, 2)) + [29, 31, 33]              # D57: 12 KIT 10 to 25 C and Sandia 15 to 25
OTHER = [0, 1, 2, 3, 4, 30] + list(range(34, 40))
MEDIAN = {"warm": 5, "cold": 12}
SD_E = 0.04454298465298393
P1_TESTS = {10: "M1_NMC_Unaged_R0_T10", 25: "M1_NMC_Unaged_R0_T25", 40: "M1_NMC_Unaged_R0_T40"}
P1_UPPER = {10: 2.043, 25: 1.063, 40: 0.584}
P11_TESTS = ["M1_NMC_Unaged_R0_T10", "M1_NMC_Unaged_R0_T25", "M1_NMC_Unaged_R0_T40",
             "M2_NMC_Unaged_R1_T10", "M2_NMC_Unaged_R1_T25", "M2_NMC_Unaged_R1_T40",
             "M1_NMC_Unaged_R3_T10", "M1_NMC_Unaged_R3_T25", "M1_NMC_Unaged_R3_T40"]
AGED_CELLS = ("Y1", "GS3")
WORKERS_MAX = 4


# --------------------------------------------------------------------------------------------------- helpers
def chance_count(n, p, alpha=0.05):
    import a0_working as W
    return W.chance_count(n, p, alpha)


def median(v):
    v = [x for x in v if x is not None]
    return float(np.median(v)) if v else None


def is_lg(cell):
    return cell.startswith("P") or cell == "Y1"


def median_none_last(v):
    """SPEC 11.24: None (no pairs suffice) orders after every number; the median of an even count is the mean of
    the middle two, and null if either is None."""
    v = sorted(v, key=lambda u: (u is None, u if u is not None else 0.0))
    n = len(v)
    if n == 0:
        return None
    if n % 2:
        return None if v[n // 2] is None else float(v[n // 2])
    a, b = v[n // 2 - 1], v[n // 2]
    return None if a is None or b is None else (a + b) / 2.0


def band_of(T):
    return "cold" if T == 10 else "warm"


def ranks(v):
    from scipy.stats import rankdata
    return rankdata(v, method="average")


def spearman(a, b):
    """SPEC 7.3 and 11.16: rank correlation, ties given their mean rank; None if either has four equal values."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if np.all(a == a[0]) or np.all(b == b[0]):
        return None
    ra, rb = ranks(a), ranks(b)
    ra, rb = ra - ra.mean(), rb - rb.mean()
    return float(np.sum(ra * rb) / math.sqrt(np.sum(ra ** 2) * np.sum(rb ** 2)))


def ols(X, y):
    """(coefficients, covariance, residual df) by least squares; X of full column rank."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    rank = np.linalg.matrix_rank(X)
    df = X.shape[0] - rank
    res = y - X @ beta
    s2 = float(res @ res) / df
    cov = s2 * np.linalg.pinv(X.T @ X)
    return beta, cov, df


# --------------------------------------------------------------------------------------------------- factorial
FACTORS = {"T": (10, 25, 40), "R": (0, 1, 3), "C": ("NMC", "NCA", "Mixed"), "A": ("Unaged", "Aged")}
PAIRS = [("T", "R"), ("T", "C"), ("T", "A"), ("R", "C"), ("R", "A"), ("C", "A")]


def design_row(lv):
    """Treatment coding: the mean, each factor's other levels and their two-factor products (26 columns)."""
    d = {}
    for f, levels in FACTORS.items():
        d[f] = [1.0 if lv[f] == l else 0.0 for l in levels[1:]]
    row = [1.0]
    for f in FACTORS:
        row += d[f]
    for a, b in PAIRS:
        row += [x * y for x in d[a] for y in d[b]]
    return row


def factorial(units, y):
    """SPEC 7.2 (D120): effects as differences of level means, each mean averaged evenly over the other factors."""
    from scipy.stats import t as tdist
    X = np.array([design_row(u) for u in units])
    y = np.asarray(y, float)
    rank = np.linalg.matrix_rank(X)
    df = X.shape[0] - rank
    beta = np.linalg.pinv(X) @ y
    res = y - X @ beta
    s2 = float(res @ res) / df if df > 0 else float("nan")
    XtXi = np.linalg.pinv(X.T @ X)
    P = np.linalg.pinv(X) @ X                            # projection onto the row space

    def level_vec(f, l):
        others = [g for g in FACTORS if g != f]
        rows = []
        for combo in product(*[FACTORS[g] for g in others]):
            lv = dict(zip(others, combo))
            lv[f] = l
            rows.append(design_row(lv))
        return np.mean(np.array(rows), axis=0)

    out = {}
    for name, f, a, b in (("T40_10", "T", 40, 10), ("T25_10", "T", 25, 10), ("R3_0", "R", 3, 0),
                          ("R1_0", "R", 1, 0), ("NCA_NMC", "C", "NCA", "NMC"), ("Mixed_NMC", "C", "Mixed", "NMC"),
                          ("aged_unaged", "A", "Aged", "Unaged")):
        c = level_vec(f, a) - level_vec(f, b)
        if np.linalg.norm(c - P.T @ c) > 1e-9 * max(1.0, np.linalg.norm(c)) or df <= 0:
            out[name] = {"estimate": None, "se": None, "lo": None, "hi": None, "df": df}
            continue
        est = float(c @ beta)
        se = math.sqrt(max(s2 * float(c @ XtXi @ c), 0.0))
        q = float(tdist.ppf(0.975, df))
        out[name] = {"estimate": est, "se": se, "lo": est - q * se, "hi": est + q * se, "df": df}
    return out


# --------------------------------------------------------------------------------------------------- Part B
_CELL = {}


def _partb_job(args):
    """One cell: Stage 1's steady solve at its heat, loss coefficient and ambient, with the field kept."""
    q, h, T_amb = args
    import resolved_cell_steady as RC
    import a0_working as W
    if "c" not in _CELL:
        cell = RC.SteadyCell(1.0)
        m = cell.m
        r, z = np.asarray(m.r_node), np.asarray(m.z_node)
        lateral = np.where(r >= r.max() - 1e-9)[0]
        z_mid = 0.5 * (z.min() + z.max())
        dz = np.abs(z[lateral] - z_mid)
        _CELL["c"] = cell
        _CELL["at_mid"] = lateral[dz <= dz.min() + 1e-9]
    cell, at_mid = _CELL["c"], _CELL["at_mid"]
    T = W.resolved_field(cell, q, h, T_amb)
    ref = cell.solve(q, h, T_amb=T_amb)
    D = float(T.max() - T.min())
    if abs(D - ref["dT_cell_K"]) > 1e-9:
        raise SystemExit("the restated solve differs from Stage 1's: %r against %r" % (D, ref["dT_cell_K"]))
    vol = float(cell.m.w_vol @ T / cell.m.w_vol.sum())
    return D, vol - float(T[at_mid].mean())


def _check_job(args):
    q, h, T_amb = args
    import resolved_cell_steady as RC
    return float(RC.SteadyCell(1.0).solve(q, h, T_amb=T_amb)["dT_cell_K"])


# --------------------------------------------------------------------------------------------------- Part C
def _partc_job(args):
    """One test and one lever: SPEC 7.6's gap and share, and the pairs for a lever of the band."""
    import s7_partC as S7
    import experiment as EX4
    label, t_no, o, s, j, in_band, n_gap, n_pairs, seed_gap, seed_pairs, floors = args
    o = np.asarray(o, float)
    v_T = float(np.var(o))
    a = (s / 100.0) ** 2 * v_T
    out = {"share_analytic": a / (a + SD_E ** 2 / 2.0)}
    Z, S = S7.draws(seed_gap, n_gap)
    e = S7.noise_from(Z, S, "Geslin", floors)
    x = -(s / 100.0) * o + e
    G0, G1 = S7.gap(e), S7.gap(x)
    m0, m1 = float(np.median(G0)), float(np.median(G1))
    out.update({"share_simulated": a / float((x * x).mean()), "median_gap_without": m0, "median_gap_with": m1,
                "median_gap_diff_points": 100.0 * (m1 - m0), "mean_gap_diff_points": 100.0 * float(G1.mean() - G0.mean()),
                "p95_gap_diff_points": 100.0 * float(np.percentile(G1, 95) - np.percentile(G0, 95))})
    del Z, S, e, x, G0, G1
    if in_band:
        Z, S = S7.draws(seed_pairs, n_pairs)
        e = S7.noise_from(Z, S, "Geslin", floors)
        G0, G1 = S7.gap(e), S7.gap(-(s / 100.0) * o + e)
        delta = float(np.mean(G1 - G0))
        sd = math.sqrt(float(G1.var(ddof=1)) + float(G0.var(ddof=1)))
        n = EX4.n_required(delta, sd)
        out.update({"delta": delta, "sd_pair": sd, "pairs_needed": n, "modules_needed": None if n is None else 2 * n})
    return label, j, out


def levers():
    with open(os.path.join(ROOT, "results", "stage7_partC_levers.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    out = {int(r["j"]): float(r["s_pct_per_K"]) for r in rows}
    if sorted(out) != list(range(40)):
        raise SystemExit("stage7_partC_levers.csv does not hold the forty levers 0 to 39")
    return out


def part_c(tests, quick, replicate, workers):
    import s5_inputs as S5
    floors = S5.noise()
    if floors["Geslin"]["sd_e"] != SD_E:
        raise SystemExit("the Geslin floor's sd(e) differs from D131")
    S = levers()
    n_gap, n_pairs = (N_GAP_QUICK, N_PAIRS_QUICK) if quick else (N_GAP, N_PAIRS)
    jobs = []
    for label, t in tests.items():
        tn = t["number"]
        c = np.array([x["cycle_mean_rise_K"] for x in t["cells"]])
        o = c - c.mean()
        band = COLD if t["T_C"] == 10 else WARM
        for j in band + OTHER:
            if replicate is None:
                sg, sp = [SEED, 10000 + 100 * tn + j], [SEED, 20000 + 100 * tn + j]
            else:
                sg, sp = [SEED, 90000 + 1000 * replicate + j, tn], [SEED, 190000 + 1000 * replicate + j, tn]
            jobs.append((label, tn, o.tolist(), S[j], j, j in band, n_gap, n_pairs, sg, sp, floors))
    out = {label: {"v_T_K2": float(np.var(np.array([x["cycle_mean_rise_K"] for x in t["cells"]]))), "levers": {}}
           for label, t in tests.items()}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for label, j, rec in ex.map(_partc_job, jobs, chunksize=4):
            out[label]["levers"][j] = rec
    return out, n_gap, n_pairs


# --------------------------------------------------------------------------------------------------- scorecard
def verdict(ok):
    return None if ok is None else ("holds" if ok else "fails")


def all_hold(vs):
    if any(v is None for v in vs):
        return None
    return all(v == "holds" for v in vs)


def scorecard(T, R, partc, which, warm_key="warmest", tol="registered", settled=False):
    """predictions_stage8.md's eleven rules (D131), with SPEC 11.17's keys; `which` limits to the named P's.
    T: per test (label -> dict); R: Part B ratios and whose heat for this variant."""
    P = {}
    sp_key = "settled_spread"
    ri_key = "settled_rises"

    def use(t, kind):
        return (not settled) or T[t][kind]

    def put(n, part, **kw):
        for k, v in kw.items():
            P["%d/%s/%s" % (n, part, k)] = v

    labels = sorted(T)
    if 1 in which:
        vs = []
        for Tc in (10, 25, 40):
            lab = P1_TESTS[Tc]
            ok = None if not use(lab, sp_key) else T[lab]["S_mean_K"] < P1_UPPER[Tc]
            put(1, "a_T%d" % Tc, value=T[lab]["S_mean_K"], verdict=verdict(ok))
            vs.append(verdict(ok))
        a = all_hold(vs)
        put(1, "a", verdict=verdict(a))
        lab = P1_TESTS[10]
        b = None if not use(lab, sp_key) else T[lab]["S_mean_K"] < 0.947
        put(1, "b", value=T[lab]["S_mean_K"], verdict=verdict(b))
        lab = P1_TESTS[25]
        c = None if not use(lab, sp_key) else T[lab]["S_max_K"] > 0.471
        put(1, "c", value=T[lab]["S_max_K"], verdict=verdict(c))
        P["1/verdict"] = verdict(all_hold([verdict(a), verdict(b), verdict(c)]))
    for n, f, levels, a_rule, b_rule in ((2, "T_C", (10, 25, 40), None, None), (3, "R_mohm", (0, 1, 3), None, None)):
        if n not in which:
            continue
        m = {}
        for l in levels:
            v = [T[x]["S_mean_K"] for x in labels if T[x][f] == l and use(x, sp_key)]
            m[l] = float(np.mean(v)) if v else None
            put(n, "mean", **{("T%d" if n == 2 else "R%d") % l: m[l]})
        if any(m[l] is None for l in levels):
            a = b = None
            ratio = None
        elif n == 2:
            a = m[10] > m[25] and m[10] > m[40] and m[40] < m[25]
            ratio = m[10] / m[40]
            b = 1.0 < ratio < 2.65
        else:
            a = m[0] < m[1] and m[0] < m[3] and m[3] > m[1]
            ratio = m[3] / m[0]
            b = ratio >= 1.5
        put(n, "a", verdict=verdict(a))
        put(n, "b", value=ratio, verdict=verdict(b))
        P["%d/verdict" % n] = verdict(all_hold([verdict(a), verdict(b)]))
    if 4 in which:
        set4 = [x for x in labels if use(x, sp_key)]
        cnt = sum(1 for x in set4 if T[x]["S_mean_K"] > 3.0 * T[x]["F_K"])
        ok = cnt >= 27
        put(4, "a", count=cnt, of=len(set4), threshold=27, verdict=verdict(ok))
        P["4/verdict"] = verdict(ok)
    if 5 in which:
        set5 = [x for x in labels if T[x]["heats"][tol] and use(x, ri_key)]
        cnt = sum(1 for x in set5 if T[x]["largest_heat"] is not None and T[x]["largest_heat"] == T[x][warm_key])
        ch = chance_count(len(set5), 0.25)
        a = None if ch is None else cnt >= ch
        put(5, "a", count=cnt, of=len(set5), chance=ch, verdict=verdict(a))
        wh = R["whose_heat"]
        b = None if wh["b_own"] is None else (0.0 < wh["b_own"] < 0.89)
        put(5, "b", value=wh["b_own"], lo=wh["b_own_lo"], hi=wh["b_own_hi"], verdict=verdict(b))
        P["5/verdict"] = verdict(all_hold([verdict(a), verdict(b)]))
    if 6 in which:
        def dval(x):
            c = [T[x]["cells"][i]["cycle_mean_rise_K"] for i in range(4)]
            return 0.5 * (c[1] + c[2]) - 0.5 * (c[0] + c[3])
        d0 = [dval(x) for x in labels if T[x]["R_mohm"] == 0 and use(x, ri_key)]
        d3 = [dval(x) for x in labels if T[x]["R_mohm"] == 3 and use(x, ri_key)]
        m0 = float(np.mean(d0)) if d0 else None
        m3 = float(np.mean(d3)) if d3 else None
        a = None if m0 is None else m0 > 0
        b = None if (m0 is None or m3 is None) else m3 < m0
        put(6, "a", value=m0, verdict=verdict(a))
        put(6, "b", value=m3, verdict=verdict(b))
        P["6/verdict"] = verdict(all_hold([verdict(a), verdict(b)]))
    if 7 in which:
        set7, mixed = [], []
        for x in labels:
            if not use(x, ri_key):
                continue
            aged = [i + 1 for i, c in enumerate(T[x]["cell_names"]) if c in AGED_CELLS and not
                    (T[x]["number"] == 32 and T[x]["test32_unaged"])]
            if aged == [4]:
                set7.append(x)
            elif T[x]["chemistry"] == "Mixed" and len(aged) >= 2:
                mixed.append((x, aged))
        cnt = sum(1 for x in set7 if T[x][warm_key] == 4)
        ch = chance_count(len(set7), 0.25)
        a = None if ch is None else cnt < ch
        put(7, "a", count=cnt, of=len(set7), chance=ch, verdict=verdict(a))
        mc = sum(1 for x, aged in mixed if T[x][warm_key] in aged)
        put(7, "mixed", count=mc, of=len(mixed), chance=chance_count(len(mixed), 0.5))
        P["7/verdict"] = verdict(a)
    if 8 in which:
        set8 = [x for x in labels if T[x]["currents_usable"] and use(x, ri_key) and
                (not T[x].get("only_unflagged") or not T[x]["flag_registered"])]
        key = "largest_carrier_" + tol
        cnt = sum(1 for x in set8 if T[x][key] is not None and T[x][key] == T[x][warm_key])
        ch = chance_count(len(set8), 0.25)
        a = None if ch is None else cnt >= ch
        put(8, "a", count=cnt, of=len(set8), chance=ch, verdict=verdict(a))
        P["8/verdict"] = verdict(a)
    if 9 in which:
        hs, none = [], 0
        for x in labels:
            if T[x]["chemistry"] != "NMC" or not use(x, ri_key):
                continue
            for c in T[x]["cells"]:
                if is_lg(c["cell"]):
                    if c["h_W_m2K"] is None:
                        none += 1
                    else:
                        hs.append(c["h_W_m2K"])
        med = median(hs)
        ok = None if med is None else (5.0 <= med <= 25.0)
        put(9, "a", value=med, count=len(hs), none=none, verdict=verdict(ok))
        P["9/verdict"] = verdict(ok)
    if 10 in which:
        r1 = [v for x, v in R["ratio1"].items() if use(x, ri_key) and v is not None]
        r2 = [v for x, v in R["ratio2"].items() if use(x, ri_key) and v is not None]
        m1, m2 = median(r1), median(r2)
        a = None if m1 is None else m1 < 1.0
        b = None if m2 is None else (0.95 <= m2 <= 1.10)
        n_rule = sum(1 for x in R["ratio1"] if use(x, ri_key))     # SPEC 11.27: of = the tests in the rule
        put(10, "a", value=m1, count=len(r1), of=n_rule, verdict=verdict(a))
        put(10, "b", value=m2, count=len(r2), of=n_rule, verdict=verdict(b))
        P["10/verdict"] = verdict(all_hold([verdict(a), verdict(b)]))
    if 11 in which and partc is not None:
        mods = [x for x in P11_TESTS if use(x, ri_key)]
        res = {}
        for x in mods:
            j = MEDIAN[band_of(T[x]["T_C"])]
            L = partc[x]["levers"][j]
            pn = L.get("pairs_needed")
            res[x] = (L["share_analytic"] < 0.05, L["median_gap_diff_points"] < 1.0, pn is None or pn > 1000)
        vs = []
        for k, part in enumerate(("a", "b", "c")):
            cnt = sum(1 for x in mods if res[x][k])
            ok = cnt == len(mods) if mods else None
            put(11, part, count=cnt, of=len(mods), verdict=verdict(ok))
            vs.append(verdict(ok))
        for Tc in (10, 25, 40):
            ms = [x for x in mods if T[x]["T_C"] == Tc]
            put(11, "T%d" % Tc, count=sum(1 for x in ms if all(res[x])), of=len(ms))
        P["11/verdict"] = verdict(all_hold(vs))
    return P


# --------------------------------------------------------------------------------------------------- main
def whose_heat(T, tests_with_heats):
    """SPEC 7.3: per-test rank agreement and the rise per kJ of a cell's own heat (and its neighbours')."""
    from scipy.stats import t as tdist
    labs = sorted(tests_with_heats)
    rk = {x: spearman([T[x]["cells"][i]["cycle_mean_rise_K"] for i in range(4)],
                      [T[x]["cells"][i]["heat_kJ"] for i in range(4)]) for x in labs}
    out = {"tests": len(labs), "median_rank": median([v for v in rk.values() if v is not None]), "rank": rk}
    for key in ("b_own", "b_own_lo", "b_own_hi", "b2_own", "b2_neighbours", "b2_own_lo", "b2_own_hi",
                "b2_neighbours_lo", "b2_neighbours_hi"):
        out[key] = None
    if not labs:
        return out
    rows1, rows2, y = [], [], []
    for k, x in enumerate(labs):
        E = [T[x]["cells"][i]["heat_kJ"] for i in range(4)]
        for i in range(4):
            pos = [1.0 if i == p else 0.0 for p in (1, 2, 3)]
            tst = [1.0 if k == q else 0.0 for q in range(len(labs))]
            nb = sum(E[m] for m in (i - 1, i + 1) if 0 <= m < 4)
            rows1.append([E[i]] + pos + tst)
            rows2.append([E[i], nb] + pos + tst)
            y.append(T[x]["cells"][i]["cycle_mean_rise_K"])
    for rows, names in ((rows1, ("b_own",)), (rows2, ("b2_own", "b2_neighbours"))):
        X = np.array(rows)
        if np.linalg.matrix_rank(X) < X.shape[1] or X.shape[0] - X.shape[1] <= 0:
            continue
        beta, cov, df = ols(X, y)
        q = float(tdist.ppf(0.975, df))
        for k, nm in enumerate(names):
            se = math.sqrt(cov[k, k])
            out[nm] = float(beta[k])
            out[nm + "_lo"] = float(beta[k] - q * se)
            out[nm + "_hi"] = float(beta[k] + q * se)
    return out


def ratios_for(T, labels, hkey, solved):
    r1, r2 = {}, {}
    for x in labels:
        cs = T[x]["cells"]
        got = [solved.get((x, i, hkey)) for i in range(4)]
        if any(g is None for g in got):
            r1[x] = r2[x] = None
            continue
        r1[x] = float(np.mean([g[0] for g in got])) / T[x]["S_mean_K"]
        d = np.array([c["discharge_mean_rise_K"] for c in cs])
        m = np.array([g[1] for g in got])
        rd = float(d.max() - d.min())
        r2[x] = None if rd == 0.0 else float((d + m).max() - (d + m).min()) / rd
    return r1, r2


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--laptop", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--replicate", type=int, default=None)
    ap.add_argument("--partc-only", action="store_true")
    ap.add_argument("--no-partb", action="store_true")
    ap.add_argument("--workers", type=int, default=WORKERS_MAX)
    a = ap.parse_args(argv)
    workers = max(1, min(WORKERS_MAX, a.workers))
    t0 = time.time()
    import thermal_lever as TL
    L = json.load(open(os.path.join(a.laptop, "laptop.json")))["tests"]
    C = float(json.load(open(os.path.join(ROOT, "results", "posthoc.json")))["time_constants"]["C_cell_J_per_K"])
    A_out = float(TL.A_OUTER)
    out = {"meta/C_J_per_K": C, "meta/A_outer_m2": A_out, "meta/quick": bool(a.quick), "meta/replicate": a.replicate}
    # the per-test view used below
    T = {}
    for lab, t in L.items():
        cu = t["currents"]
        heats_ok = {"registered": cu["usable"] and not cu["flag_registered"], "1pct": cu["usable"] and not cu["flag_1pct"]}
        cells = []
        for i, c in enumerate(t["cells"]):
            c = dict(c)
            for k, src in (("h_W_m2K", "tau_s"), ("h_free_W_m2K", "tau_free_s"), ("h_600_W_m2K", "tau_600_s")):
                c[k] = (C / (c[src] * A_out)) if (is_lg(c["cell"]) and c.get(src) is not None) else None
            cells.append(c)
        T[lab] = dict(t, cells=cells, heats=heats_ok, cell_names=[c["cell"] for c in cells],
                      currents_usable=cu["usable"], flag_registered=cu["flag_registered"],
                      largest_carrier_registered=cu.get("largest_carrier_registered"),
                      largest_carrier_1pct=cu.get("largest_carrier_1pct"), test32_unaged=False)
    labels = sorted(T)
    # ---- Part C
    partc, n_gap, n_pairs = part_c(T, a.quick, a.replicate, workers)
    out["meta/n_gap_modules"], out["meta/n_pair_modules"] = n_gap, n_pairs
    for lab in labels:
        pc = partc[lab]
        out["t/%s/partC/v_T_K2" % lab] = pc["v_T_K2"]
        for j, rec in pc["levers"].items():
            for k, v in rec.items():
                out["t/%s/partC/%d/%s" % (lab, j, k)] = v
    for Tc in (10, 25, 40):                           # predictions item 5, SPEC 11.24: the median of the six
        jm = MEDIAN[band_of(Tc)]
        for r in (0, 1, 3):
            six = [x for x in labels if T[x]["T_C"] == Tc and T[x]["R_mohm"] == r]
            for k in ("share_analytic", "median_gap_diff_points", "pairs_needed"):
                out["C/median6/T%d_R%d/%s" % (Tc, r, k)] = median_none_last(
                    [partc[x]["levers"][jm][k] for x in six])
    if a.partc_only:
        return write(a.out, out, t0)
    # ---- the table (Part A item 1)
    for lab in labels:
        t, p = T[lab], "t/%s/" % lab
        for k in ("number", "tol_K", "resolution_step_K", "ambient_change_K", "S_mean_K", "S_max_K", "U_mean_K",
                  "U_max_K", "F_K", "eq7_printed_K", "eq7_drawn_K", "eq7_printed_uncorrected_K",
                  "eq7_drawn_uncorrected_K", "warmest", "warmest_discharge", "V_rest_V"):
            out[p + k] = t[k]
        out[p + "flag/settled_rises"] = t["settled_rises"]
        out[p + "flag/settled_spread"] = t["settled_spread"]
        for k in ("usable", "k", "residual_rms_A", "closure_before_A", "closure_after_A", "tol_registered_A",
                  "tol_1pct_A", "flag_registered", "flag_1pct", "share_spread_registered", "share_spread_1pct",
                  "largest_carrier_registered", "largest_carrier_1pct"):
            out[p + "currents/" + k] = t["currents"].get(k)
        hk = t["heats"]["registered"]
        out[p + "largest_heat"] = t["largest_heat"] if hk else None
        for i, c in enumerate(t["cells"]):
            q = p + "c/%d/" % (i + 1)
            out[q + "cell"] = c["cell"]
            for k in ("rest_C", "fitted_change_K", "scatter_K", "cycle_mean_rise_K", "discharge_mean_rise_K", "zero_A",
                      "throughput_Ah", "share_registered", "share_1pct", "tau_s", "tau_lo_s", "tau_hi_s", "tau_free_s",
                      "tau_free_lo_s", "tau_free_hi_s", "tau_600_s", "tau_600_lo_s", "tau_600_hi_s", "h_W_m2K",
                      "h_free_W_m2K", "h_600_W_m2K", "fits_disagree", "settle_s"):
                out[q + k] = c.get(k)
            for k in ("Q0_Ah", "heat_kJ", "heat_Vm_kJ", "heat_contact_kJ", "heat_full_kJ", "heat_W", "held_rows"):
                out[q + k] = c.get(k) if hk else None
    # ---- factorial (Part A item 2)
    for reading in ("test32_aged", "test32_unaged"):
        for setname in ("all", "settled"):
            units, ys = [], {"S_mean": [], "S_max": []}
            for lab in labels:
                t = T[lab]
                if setname == "settled" and not t["settled_spread"]:
                    continue
                age = t["ageing"]
                if t["number"] == 32:
                    age = "Aged" if reading == "test32_aged" else "Unaged"
                units.append({"T": t["T_C"], "R": t["R_mohm"], "C": t["chemistry"], "A": age})
                ys["S_mean"].append(t["S_mean_K"])
                ys["S_max"].append(t["S_max_K"])
            for resp in ("S_mean", "S_max"):
                eff = factorial(units, ys[resp])
                for e, d in eff.items():
                    for k, v in d.items():
                        out["A/effect/%s/%s/%s/%s/%s" % (resp, reading, setname, e, k)] = v
    for Tc in (10, 25, 40):
        out["A/level_mean/S_mean/T%d" % Tc] = float(np.mean([T[x]["S_mean_K"] for x in labels if T[x]["T_C"] == Tc]))
    for r in (0, 1, 3):
        out["A/level_mean/S_mean/R%d" % r] = float(np.mean([T[x]["S_mean_K"] for x in labels if T[x]["R_mohm"] == r]))
    # ---- whose heat (Part A item 3)
    with_heats = {tol: [x for x in labels if T[x]["heats"][tol]] for tol in ("registered", "1pct")}
    WH = {tol: whose_heat(T, with_heats[tol]) for tol in ("registered", "1pct")}
    for x, v in WH["registered"]["rank"].items():
        out["t/%s/rank_rise_heat" % x] = v
    for k, v in WH["registered"].items():
        if k != "rank":
            out["A/whose_heat/" + k] = v
    # ---- currents (Part A item 4)
    for tol in ("registered", "1pct"):
        us = [x for x in labels if T[x]["currents_usable"]]
        for r in (0, 1, 3):
            v = [T[x]["currents"]["share_spread_" + tol] for x in us if T[x]["R_mohm"] == r]
            out["A/share_spread/%s/R%d" % (tol, r)] = float(np.mean(v)) if v else None
        for Tc in (10, 25, 40):
            v = [T[x]["currents"]["share_spread_" + tol] for x in us if T[x]["T_C"] == Tc]
            out["A/share_spread/%s/T%d" % (tol, Tc)] = float(np.mean(v)) if v else None
        for r in (0, 1, 3):
            for Tc in (10, 25, 40):
                v = [T[x]["currents"]["share_spread_" + tol] for x in us if T[x]["R_mohm"] == r and T[x]["T_C"] == Tc]
                out["A/share_spread/%s/R%d_T%d" % (tol, r, Tc)] = float(np.mean(v)) if v else None
    # ---- Part B
    nmc = [x for x in labels if T[x]["chemistry"] == "NMC"]
    hs = [c["h_W_m2K"] for x in nmc for c in T[x]["cells"] if is_lg(c["cell"]) and c["h_W_m2K"] is not None]
    none = sum(1 for x in nmc for c in T[x]["cells"] if is_lg(c["cell"]) and c["h_W_m2K"] is None)
    h_med = median(hs)
    h25 = median([c["h_W_m2K"] for x in nmc if T[x]["T_C"] == 25 for c in T[x]["cells"]
                  if is_lg(c["cell"]) and c["h_W_m2K"] is not None])
    out.update({"B/median_h_P9": h_med, "B/h_P9_cells": len(hs), "B/h_P9_none": none, "B/median_h_25C": h25})
    solved = {}
    R = {"registered": {}, "1pct": {}}
    if not a.no_partb:
        jobs = []
        for x in nmc:
            if not T[x]["heats"]["1pct"] and not T[x]["heats"]["registered"]:
                continue
            Tamb = T[x]["ambient_discharge_mean_C"] + 273.15
            disagree = any(c.get("fits_disagree") for c in T[x]["cells"])
            for i, c in enumerate(T[x]["cells"]):
                for hkey in ("h_W_m2K",) + (("h_free_W_m2K", "h_600_W_m2K") if disagree else ()):
                    h = c[hkey]                         # SPEC 11.14: every LG cell at that fit's h
                    if h is None or c.get("heat_W") is None:
                        continue
                    jobs.append(((x, i, hkey), (c["heat_W"], h, Tamb)))
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for key, res in zip([j[0] for j in jobs], ex.map(_partb_job, [j[1] for j in jobs])):
                solved[key] = res
            checks = list(ex.map(_check_job, [(0.666175, h_med, 298.15), (0.666175, h25, 298.15)])) \
                if h_med is not None and h25 is not None else [None, None]
        out["B/check_h_median/dT_K"], out["B/check_h_25C/dT_K"] = checks
        out["B/stage7_dT_K"] = float(json.load(open(os.path.join(ROOT, "results", "stage7_partB.json")))["registered"]["dT_cell_K"])
        for tol in ("registered", "1pct"):
            lab_t = [x for x in nmc if T[x]["heats"][tol]]
            R[tol]["ratio1"], R[tol]["ratio2"] = ratios_for(T, lab_t, "h_W_m2K", solved)
        for x in nmc:
            if not T[x]["heats"]["registered"]:
                continue
            for i in range(4):
                g = solved.get((x, i, "h_W_m2K"))
                out["t/%s/c/%d/inside_dT_K" % (x, i + 1)] = None if g is None else g[0]
                out["t/%s/c/%d/mean_less_tc_K" % (x, i + 1)] = None if g is None else g[1]
            out["t/%s/partB/ratio1" % x] = R["registered"]["ratio1"][x]
            out["t/%s/partB/ratio2" % x] = R["registered"]["ratio2"][x]
            if any(c.get("fits_disagree") for c in T[x]["cells"]):
                for hkey, tag in (("h_free_W_m2K", "free"), ("h_600_W_m2K", "600")):
                    r1, r2 = ratios_for(T, [x], hkey, solved)
                    out["t/%s/partB/ratio1_%s" % (x, tag)] = r1[x]
                    out["t/%s/partB/ratio2_%s" % (x, tag)] = r2[x]
        out["B/median_ratio1"] = median(list(R["registered"]["ratio1"].values()))
        out["B/median_ratio2"] = median(list(R["registered"]["ratio2"].values()))
    else:
        for tol in ("registered", "1pct"):
            R[tol]["ratio1"], R[tol]["ratio2"] = {}, {}
    # ---- the scorecard
    allP = set(range(1, 12))
    reg = scorecard(T, {"whose_heat": WH["registered"], **R["registered"]}, partc, allP)
    for k, v in reg.items():
        out["P/" + k] = v
    variants = {}
    variants["settled"] = scorecard(T, {"whose_heat": whose_heat(T, [x for x in with_heats["registered"]
                                                                       if T[x]["settled_rises"]]),
                                        **R["registered"]}, partc, allP, settled=True)
    T32 = {x: dict(t, test32_unaged=True) for x, t in T.items()}
    variants["test32_unaged"] = scorecard(T32, {"whose_heat": WH["registered"], **R["registered"]}, partc, {7})
    variants["tol_1pct"] = scorecard(T, {"whose_heat": WH["1pct"], **R["1pct"]}, partc, {5, 8, 10}, tol="1pct")
    variants["discharge"] = scorecard(T, {"whose_heat": WH["registered"], **R["registered"]}, partc, {5, 7, 8},
                                      warm_key="warmest_discharge")
    TU = {x: dict(t, only_unflagged=True) for x, t in T.items()}
    variants["unflagged"] = scorecard(TU, {"whose_heat": WH["registered"], **R["registered"]}, partc, {8})
    for name, P in variants.items():
        for k, v in P.items():
            out["Pbeside/%s/%s" % (name, k)] = v
    return write(a.out, out, t0)


def write(path, out, t0):
    out["meta/seconds"] = round(time.time() - t0, 1)
    clean = {}
    for k, v in out.items():
        if isinstance(v, (np.floating,)):
            v = float(v)
        elif isinstance(v, (np.integer,)):
            v = int(v)
        elif isinstance(v, (np.bool_,)):
            v = bool(v)
        clean[k] = v
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        json.dump(clean, f, indent=0, sort_keys=True)
    print("wrote %d keys to %s in %.0f s" % (len(clean), path, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
