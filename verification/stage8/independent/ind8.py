#!/usr/bin/env python3
"""Stage 8, check V2: the independent recomputation, the part that runs in the workspace (SPEC sections 5 to 7, 9).

Reads the laptop part's output (laptop.json, derived numbers only) and the study's records, and writes ONE flat JSON
file whose keys are those of SPEC section 9 (more keys are allowed). Calls, unchanged: Stage 1's SteadyCell and
A_OUTER, Stage 4's n_required, Stage 5's noise() (the Geslin floor), Stage 7's draws, noise_from and gap.

Usage:
  python3 -I verification/stage8/independent/ind8.py --laptop DIR --out RESULTS.json [--quick] [--replicate r]
                                                    [--workers N] [--no-partb]

--quick shrinks Part C's module counts (recorded in the output as meta/quick); --replicate r uses the replicate seeds
of SPEC 10.5; --no-partb skips the finite elements (for the fault-planting runs of ind8_test.py only; recorded).
"""
import argparse
import csv
import json
import math
import os
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor

# one thread for the linear algebra in each process: the parts run up to four worker processes, and more
# threads would oversubscribe the machine (set before numpy is imported; an explicit setting is kept)
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SRC = os.path.join(ROOT, "src")
for _p in (SRC, os.path.join(SRC, "stage4"), os.path.join(SRC, "stage5"), os.path.join(SRC, "stage7")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

SEED0 = 20261217                     # SPEC 7.6, D131 (5)
SD_E = 0.04454298465298393           # SPEC 7.6
N_GAP, N_PAIRS = 100_000, 1_000_000  # SPEC 7.6
N_GAP_QUICK, N_PAIRS_QUICK = 4_000, 20_000
WARM_BAND = list(range(5, 28, 2)) + [32]                   # SPEC 7.6, D57
COLD_BAND = list(range(6, 29, 2)) + [29, 31, 33]
OTHERS = [0, 1, 2, 3, 4, 30] + list(range(34, 40))
BAND_MEDIAN = {"warm": 5, "cold": 12}
P11_TESTS = ["M1_NMC_Unaged_R0_T10", "M1_NMC_Unaged_R0_T25", "M1_NMC_Unaged_R0_T40",
             "M2_NMC_Unaged_R1_T10", "M2_NMC_Unaged_R1_T25", "M2_NMC_Unaged_R1_T40",
             "M1_NMC_Unaged_R3_T10", "M1_NMC_Unaged_R3_T25", "M1_NMC_Unaged_R3_T40"]
P1_TESTS = {10: "M1_NMC_Unaged_R0_T10", 25: "M1_NMC_Unaged_R0_T25", 40: "M1_NMC_Unaged_R0_T40"}
P1_UPPER = {10: 2.043, 25: 1.063, 40: 0.584}               # D131 P1 (a)
TIE = 1e-12


def path(rel):
    return os.path.join(ROOT, rel)


def is_lg(cell):
    """SPEC 6.5: the LG M50T cells are the P-numbered cells and Y1."""
    return cell == "Y1" or (cell.startswith("P") and cell[1:].isdigit())


def argmax_tie(v):
    """SPEC 3.10 tie rule (a tie for the largest within 1e-12 counts as none)."""
    if v is None or any(x is None for x in v):
        return None
    i = int(np.argmax(v))
    if any(v[j] >= v[i] - TIE for j in range(len(v)) if j != i):
        return None
    return i + 1


def chance_count(N, p=0.25):
    """SPEC 7.7: the smallest count k with P(X >= k) < 0.05, X binomial(N, p)."""
    for k in range(0, N + 2):
        if stats.binom.sf(k - 1, N, p) < 0.05:
            return k
    return N + 1


def median(xs):
    xs = [x for x in xs if x is not None]
    return float(statistics.median(xs)) if xs else None


def median6(xs):
    """SPEC 11.24: the median of six values, a null ordered after every number; the mean of the third and fourth,
    null if either is null."""
    if len(xs) != 6:
        raise SystemExit("the median of six over %d values" % len(xs))
    xs = sorted(xs, key=lambda x: (x is None, 0.0 if x is None else x))
    a, b = xs[2], xs[3]
    return None if (a is None or b is None) else 0.5 * (float(a) + float(b))


def mean(xs):
    xs = [x for x in xs if x is not None]
    return float(sum(xs) / len(xs)) if xs else None


# ================================================================================================ section 7.2
FACTORS = {"T": [10, 25, 40], "R": [0, 1, 3], "chem": ["NMC", "NCA", "Mixed"], "age": ["Unaged", "Aged"]}
NAMES = ["T", "R", "chem", "age"]


def design_row(lv):
    """Dummy coding against the first level: the mean, the four main effects (7) and the six two-factor
    interactions (18): 26 columns."""
    dummies = {f: [1.0 if lv[f] == l else 0.0 for l in FACTORS[f][1:]] for f in NAMES}
    row = [1.0]
    for f in NAMES:
        row += dummies[f]
    for a in range(4):
        for b in range(a + 1, 4):
            for x in dummies[NAMES[a]]:
                for y in dummies[NAMES[b]]:
                    row.append(x * y)
    return row


def level_vector(factor, level):
    """SPEC 7.2: a level's mean is the model's prediction averaged evenly over every combination of the other
    factors' levels; returned as the averaged design row."""
    others = [f for f in NAMES if f != factor]
    rows = []
    for a in FACTORS[others[0]]:
        for b in FACTORS[others[1]]:
            for c in FACTORS[others[2]]:
                lv = {factor: level, others[0]: a, others[1]: b, others[2]: c}
                rows.append(design_row(lv))
    return np.mean(np.array(rows), axis=0)


EFFECTS = {"T40_10": ("T", 40, 10), "T25_10": ("T", 25, 10), "R3_0": ("R", 3, 0), "R1_0": ("R", 1, 0),
           "NCA_NMC": ("chem", "NCA", "NMC"), "Mixed_NMC": ("chem", "Mixed", "NMC"), "aged_unaged": ("age", "Aged", "Unaged")}


def factorial(rows):
    """SPEC 7.2, D120: least squares on the tests in the set; df = tests less the model's rank; effects as
    differences of level means, each with its standard error and +/- t(0.975, df) se. rows: [(levels, y)]."""
    X = np.array([design_row(lv) for lv, _ in rows])
    y = np.array([v for _, v in rows], dtype=float)
    rank = int(np.linalg.matrix_rank(X))
    df = len(rows) - rank
    pinv = np.linalg.pinv(X)
    beta = pinv @ y
    resid = y - X @ beta
    s2 = float(resid @ resid) / df if df > 0 else None
    XtXp = np.linalg.pinv(X.T @ X)
    proj = pinv @ X
    tq = float(stats.t.ppf(0.975, df)) if df > 0 else None
    out = {}
    for name, (f, a, b) in EFFECTS.items():
        c = level_vector(f, a) - level_vector(f, b)
        estimable = np.linalg.norm(c - c @ proj) <= 1e-8 * max(1.0, np.linalg.norm(c))
        if not estimable:
            out[name] = {"estimate": None, "se": None, "lo": None, "hi": None, "df": df}
            continue
        est = float(c @ beta)
        se = math.sqrt(max(float(c @ XtXp @ c) * s2, 0.0)) if s2 is not None else None
        out[name] = {"estimate": est, "se": se, "lo": est - tq * se if se is not None else None,
                     "hi": est + tq * se if se is not None else None, "df": df}
    return out


def levels_of(rec, reading):
    """The four factors of a test; test 32 aged under the registered reading (D117, D123)."""
    age = rec["ageing"]
    if rec["number"] == 32 and reading == "test32_aged":
        age = "Aged"
    return {"T": rec["temp_c"], "R": rec["r_mohm"], "chem": rec["chemistry"], "age": age}


# ================================================================================================ section 7.3
def spearman(a, b):
    """SPEC 7.3: rank correlation, ties given their mean rank; none if either has no spread."""
    if any(x is None for x in a) or any(x is None for x in b):
        return None
    if max(a) == min(a) or max(b) == min(b):
        return None
    ra, rb = stats.rankdata(a, method="average"), stats.rankdata(b, method="average")
    return float(np.corrcoef(ra, rb)[0, 1])


def ols_coef(X, y, cols):
    """Ordinary least squares; the named columns' estimates and 95 % intervals."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    rank = int(np.linalg.matrix_rank(X))
    df = X.shape[0] - rank
    beta = np.linalg.pinv(X) @ y
    r = y - X @ beta
    out = {"df": df}
    if df <= 0:
        for c in cols:
            out[c] = (float(beta[c]), None, None)
        return out
    s2 = float(r @ r) / df
    cov = s2 * np.linalg.pinv(X.T @ X)
    tq = float(stats.t.ppf(0.975, df))
    for c in cols:
        se = math.sqrt(max(cov[c, c], 0.0))
        out[c] = (float(beta[c]), float(beta[c]) - tq * se, float(beta[c]) + tq * se)
    return out


def whose_heat(recs):
    """SPEC 7.3 over the tests given (each with heats): median of the per-test rank correlation, b, b_own, b_neighbours."""
    rows_c, X1, X2 = [], [], []
    labels = sorted(recs)
    for li, lab in enumerate(labels):
        r = recs[lab]
        c, E = r["c"], r["heat_kJ"]
        for i in range(4):
            pos = [1.0 if i == p else 0.0 for p in (1, 2, 3)]
            tst = [1.0 if li == k else 0.0 for k in range(len(labels))]
            nb = (E[i - 1] if i > 0 else 0.0) + (E[i + 1] if i < 3 else 0.0)
            rows_c.append(c[i])
            X1.append([E[i]] + pos + tst)
            X2.append([E[i], nb] + pos + tst)
    out = {"tests": len(labels), "median_rank": median([spearman(recs[l]["c"], recs[l]["heat_kJ"]) for l in labels])}
    if not labels:
        for k in ("b_own", "b_own_lo", "b_own_hi", "b2_own", "b2_own_lo", "b2_own_hi", "b2_neighbours",
                  "b2_neighbours_lo", "b2_neighbours_hi"):
            out[k] = None
        return out
    f1 = ols_coef(X1, rows_c, [0])
    f2 = ols_coef(X2, rows_c, [0, 1])
    out.update({"b_own": f1[0][0], "b_own_lo": f1[0][1], "b_own_hi": f1[0][2], "b_df": f1["df"],
                "b2_own": f2[0][0], "b2_own_lo": f2[0][1], "b2_own_hi": f2[0][2],
                "b2_neighbours": f2[1][0], "b2_neighbours_lo": f2[1][1], "b2_neighbours_hi": f2[1][2], "b2_df": f2["df"]})
    return out


# ================================================================================================ section 7.5
_CELL = None


def _partb_init():
    global _CELL
    import resolved_cell_steady as RC          # Stage 1, unchanged
    _CELL = RC.SteadyCell(1.0)


def _field(cell, q_W, h, T_amb):
    """The field of SteadyCell.solve, restated step for step from its own operators (as a0_working.part_b does with
    its own restatement), because solve returns no field. Checked against solve's dT_cell_K in partb_one."""
    import pyamg
    import scipy.sparse as sp
    import scipy.sparse.linalg as spla
    m = cell.m
    d_conv, w_rad, d_base = cell.operators(h, None)
    src = 0.5 * q_W * m.w_vol / m.w_vol.sum()
    K = m.K.tocsr()
    J0 = (K + sp.diags(d_conv + d_base + 4.0 * w_rad * T_amb ** 3)).tocsr()
    ml = pyamg.smoothed_aggregation_solver(J0, symmetry="symmetric")
    M = ml.aspreconditioner(cycle="V")
    u = np.zeros(cell.n)
    for it in range(60):
        T = T_amb + u
        F = K @ u + (d_conv + d_base) * u + w_rad * (T ** 4 - T_amb ** 4) - src
        J = (K + sp.diags(d_conv + d_base + 4.0 * w_rad * T ** 3)).tocsr()
        du, info = spla.cg(J, -F, rtol=1e-13, atol=0.0, maxiter=5000, M=M)
        u = u + du
        if np.abs(du).max() < 1e-11:
            break
    return T_amb + u


def partb_one(task):
    """SPEC 7.5: solve(q, h, T_amb) and its field: hottest less coolest node (D_in); volume mean less the mean of
    the outer surface's nodes at mid-height (m), as a0_working.part_b takes them."""
    q, h, T_amb = task
    cell = _CELL
    ref = cell.solve(q, h, T_amb=T_amb)
    out = {"D_in": float(ref["dT_cell_K"])}
    m = cell.m
    T = _field(cell, q, h, T_amb)
    r, z = np.asarray(m.r_node), np.asarray(m.z_node)
    lateral = np.where(r >= r.max() - 1e-9)[0]
    z_mid = 0.5 * (z.min() + z.max())
    dz = np.abs(z[lateral] - z_mid)
    at_mid = lateral[dz <= dz.min() + 1e-9]
    vol = float(m.w_vol @ T / m.w_vol.sum())
    tc = float(T[at_mid].mean())
    dT = float(T.max() - T.min())
    if abs(dT - out["D_in"]) > 1e-9:
        raise SystemExit("the restated field differs from SteadyCell.solve: %r against %r" % (dT, out["D_in"]))
    out["solve_dT"] = out["D_in"]
    out["D_in"] = dT                     # SPEC 11.14: the field's hottest less coolest node
    out["m"] = vol - tc
    return out


def partb_dT(task):
    q, h, T_amb = task
    return float(_CELL.solve(q, h, T_amb=T_amb)["dT_cell_K"])


# ================================================================================================ section 7.6
def partc_test(task):
    """SPEC 7.6 for one test: the analytic share, the gap from 100,000 modules for every lever of its band and the
    twelve others, the pairs from 1,000,000 modules for every lever of its band."""
    import s5_inputs as S5          # Stage 5, unchanged
    import s7_partC as S7           # Stage 7, unchanged: draws, noise_from, gap only
    import experiment as EX4        # Stage 4, unchanged: n_required
    floors = S5.noise()
    if floors["Geslin"]["sd_e"] != SD_E:
        raise SystemExit("sd(e) of the Geslin floor differs from SPEC 7.6")
    t, o, levers, band, n_gap, n_pairs, rep = task
    o = np.asarray(o, dtype=float)
    vT = float(np.mean(o * o))
    out = {"v_T_K2": vT, "levers": {}}
    band_set = set(WARM_BAND if band == "warm" else COLD_BAND)
    for j in sorted(levers):
        s = levers[j] / 100.0
        res = {"share_analytic": s * s * vT / (s * s * vT + SD_E ** 2 / 2.0)}
        seed = [SEED0, 10000 + 100 * t + j] if rep is None else [SEED0, 90000 + 1000 * rep + j, t]
        Z, S = S7.draws(seed, n_gap)
        e = S7.noise_from(Z, S, "Geslin", floors)
        lnL = -s * o[None, :] + e
        G0, G1 = S7.gap(e), S7.gap(lnL)
        res.update({"median_gap_without": float(np.median(G0)), "median_gap_with": float(np.median(G1)),
                    "mean_gap_without": float(np.mean(G0)), "mean_gap_with": float(np.mean(G1)),
                    "p95_gap_without": float(np.percentile(G0, 95)), "p95_gap_with": float(np.percentile(G1, 95)),
                    "share_simulated": s * s * vT / float(np.mean(lnL * lnL))})
        res["median_gap_diff_points"] = 100.0 * (res["median_gap_with"] - res["median_gap_without"])
        res["mean_gap_diff_points"] = 100.0 * (res["mean_gap_with"] - res["mean_gap_without"])
        res["p95_gap_diff_points"] = 100.0 * (res["p95_gap_with"] - res["p95_gap_without"])
        del Z, S, e, lnL, G0, G1
        if j in band_set:
            seed = [SEED0, 20000 + 100 * t + j] if rep is None else [SEED0, 190000 + 1000 * rep + j, t]
            Z, S = S7.draws(seed, n_pairs)
            e = S7.noise_from(Z, S, "Geslin", floors)
            G0 = S7.gap(e)
            G1 = S7.gap(-s * o[None, :] + e)
            delta = float(np.mean(G1 - G0))
            sd = math.sqrt(float(np.var(G1, ddof=1)) + float(np.var(G0, ddof=1)))
            n = EX4.n_required(delta, sd)
            res.update({"delta": delta, "sd_pair": sd, "pairs_needed": n, "modules_needed": None if n is None else 2 * n})
            del Z, S, e, G0, G1
        out["levers"][j] = res
    return t, out


def read_levers():
    out = {}
    with open(path("results/stage7_partC_levers.csv"), newline="") as f:
        for r in csv.DictReader(f):
            out[int(r["j"])] = float(r["s_pct_per_K"])
    if sorted(out) != list(range(40)):
        raise SystemExit("results/stage7_partC_levers.csv: forty levers j = 0 to 39 expected")
    return out


# ================================================================================================ section 7.7
def p_block(prefix, n, parts, out):
    """Write a prediction's parts and its verdict; a verdict is None where a part cannot be judged."""
    vs = []
    for part, d in parts.items():
        for k, v in d.items():
            out["%s/%d/%s/%s" % (prefix, n, part, k)] = v
        vs.append(d.get("verdict"))
    if any(v is None for v in vs):
        verdict = None
    else:
        verdict = "holds" if all(v == "holds" for v in vs) else "fails"
    out["%s/%d/verdict" % (prefix, n)] = verdict


def hv(b):
    return None if b is None else ("holds" if b else "fails")


def scorecard(R, prefix, warm="c", settled=False, test32="aged", tol="registered", unflagged=False, only=None):
    """SPEC 7.7, D131 (3): P1 to P11 on the registered set, or a variant beside."""
    out = {}
    labels = sorted(R)

    def keep(lab, kind):
        if not settled:
            return True
        return R[lab]["settled_spread"] if kind == "spread" else R[lab]["settled_rises"]

    def warmest(lab):
        return R[lab]["warmest"] if warm == "c" else R[lab]["warmest_discharge"]

    todo = only or list(range(1, 12))
    # P1
    if 1 in todo:
        a_ok, a_n = [], 0
        parts = {}
        # SPEC 11.25: a clause that cannot be judged (its test not settled, in the variant) has a null verdict, and
        # its value is still written
        for T in (10, 25, 40):
            lab = P1_TESTS[T]
            v = R[lab]["S_mean_K"]
            judged = keep(lab, "spread") and v is not None
            parts["a_T%d" % T] = {"value": v, "verdict": hv(v < P1_UPPER[T] if judged else None)}
            a_ok.append(v < P1_UPPER[T] if judged else None)
        a = {"count": sum(1 for x in a_ok if x), "of": 3,
             "verdict": hv(None if any(x is None for x in a_ok) else all(a_ok))}
        l10, l25 = P1_TESTS[10], P1_TESTS[25]
        vb, vc = R[l10]["S_mean_K"], R[l25]["S_max_K"]
        jb = keep(l10, "spread") and vb is not None
        jc = keep(l25, "spread") and vc is not None
        p_block(prefix, 1, {"a": a, "b": {"value": vb, "verdict": hv(vb < 0.947 if jb else None)},
                            "c": {"value": vc, "verdict": hv(vc > 0.471 if jc else None)}}, out)
        for k, d in parts.items():
            for kk, vv in d.items():
                out["%s/1/%s/%s" % (prefix, k, kk)] = vv
    # P2, P3
    for n, fac, levels in ((2, "temp_c", (10, 25, 40)), (3, "r_mohm", (0, 1, 3))):
        if n not in todo:
            continue
        m = {L: mean([R[l]["S_mean_K"] for l in labels if R[l][fac] == L and keep(l, "spread")]) for L in levels}
        lo, mid, hi = levels
        if any(m[L] is None for L in levels):
            pa, pb, ratio = None, None, None
        else:
            if n == 2:
                pa = m[lo] > m[mid] and m[lo] > m[hi] and m[hi] < m[mid]
                ratio = m[lo] / m[hi]
                pb = 1.0 < ratio < 2.65
            else:
                pa = m[lo] < m[mid] and m[lo] < m[hi] and m[hi] > m[mid]
                ratio = m[hi] / m[lo]
                pb = m[hi] >= 1.5 * m[lo]
        p_block(prefix, n, {"a": {"verdict": hv(pa)}, "b": {"value": ratio, "verdict": hv(pb)}}, out)
        for L in levels:
            out["%s/%d/mean/%s%d" % (prefix, n, "T" if n == 2 else "R", L)] = m[L]
    # P4
    if 4 in todo:
        sel = [l for l in labels if keep(l, "spread")]
        cnt = sum(1 for l in sel if R[l]["S_mean_K"] > 3.0 * R[l]["F_K"])
        p_block(prefix, 4, {"a": {"count": cnt, "of": len(sel), "threshold": 27, "verdict": hv(cnt >= 27)}}, out)
    # P5
    if 5 in todo:
        flagkey = "flag_registered" if tol == "registered" else "flag_1pct"
        sel = [l for l in labels if R[l]["usable"] and not R[l][flagkey] and R[l]["heat_any"] is not None and keep(l, "rises")]
        cnt = 0
        for l in sel:
            lh, wm = argmax_tie(R[l]["heat_any"]), warmest(l)
            if lh is not None and wm is not None and lh == wm:
                cnt += 1
        ch = chance_count(len(sel)) if sel else None
        wh = whose_heat({l: {"c": R[l]["c"], "heat_kJ": R[l]["heat_any"]} for l in sel}) if sel else {}
        b = wh.get("b_own")
        p_block(prefix, 5, {"a": {"count": cnt, "of": len(sel), "chance": ch, "verdict": hv(None if ch is None else cnt >= ch)},
                            "b": {"value": b, "lo": wh.get("b_own_lo"), "hi": wh.get("b_own_hi"),
                                  "verdict": hv(None if b is None else (0.0 < b < 0.89))}}, out)
    # P6
    if 6 in todo:
        def dval(l):
            c = R[l]["c"]
            return 0.5 * (c[1] + c[2]) - 0.5 * (c[0] + c[3])
        m0 = mean([dval(l) for l in labels if R[l]["r_mohm"] == 0 and keep(l, "rises")])
        m3 = mean([dval(l) for l in labels if R[l]["r_mohm"] == 3 and keep(l, "rises")])
        p_block(prefix, 6, {"a": {"value": m0, "verdict": hv(None if m0 is None else m0 > 0)},
                            "b": {"value": m3, "verdict": hv(None if (m0 is None or m3 is None) else m3 < m0)}}, out)
    # P7
    if 7 in todo:
        sel = [l for l in labels if R[l]["aged_cells"] == [4] and keep(l, "rises")
               and not (test32 == "unaged" and R[l]["number"] == 32)]
        cnt = sum(1 for l in sel if warmest(l) == 4)
        ch = chance_count(len(sel)) if sel else None
        p_block(prefix, 7, {"a": {"count": cnt, "of": len(sel), "chance": ch, "verdict": hv(None if ch is None else cnt < ch)}}, out)
        mixed = [l for l in labels if R[l]["aged_cells"] == [2, 4] and keep(l, "rises")]
        out["%s/7/mixed/count" % prefix] = sum(1 for l in mixed if warmest(l) in (2, 4))
        out["%s/7/mixed/of" % prefix] = len(mixed)
        out["%s/7/mixed/chance" % prefix] = chance_count(len(mixed), 0.5) if mixed else None
        out["%s/7/mixed/position2" % prefix] = sum(1 for l in mixed if warmest(l) == 2)
        out["%s/7/mixed/position4" % prefix] = sum(1 for l in mixed if warmest(l) == 4)
    # P8
    if 8 in todo:
        carrier = "largest_carrier_registered" if tol == "registered" else "largest_carrier_1pct"
        flagkey = "flag_registered" if tol == "registered" else "flag_1pct"
        sel = [l for l in labels if R[l]["usable"] and keep(l, "rises") and not (unflagged and R[l][flagkey])]
        cnt = sum(1 for l in sel if R[l][carrier] is not None and R[l][carrier] == warmest(l))
        ch = chance_count(len(sel)) if sel else None
        p_block(prefix, 8, {"a": {"count": cnt, "of": len(sel), "chance": ch, "verdict": hv(None if ch is None else cnt >= ch)}}, out)
    # P9
    if 9 in todo:
        hs, none = [], 0
        for l in labels:
            if R[l]["chemistry"] != "NMC" or not keep(l, "rises"):
                continue
            for i in range(4):
                if not is_lg(R[l]["cells"][i]):
                    continue
                if R[l]["h"][i] is None:
                    none += 1
                else:
                    hs.append(R[l]["h"][i])
        md = median(hs)
        p_block(prefix, 9, {"a": {"value": md, "count": len(hs), "none": none,
                                  "verdict": hv(None if md is None else 5.0 <= md <= 25.0)}}, out)
    # P10
    if 10 in todo:
        flagkey = "flag_registered" if tol == "registered" else "flag_1pct"
        sel = [l for l in labels if R[l]["chemistry"] == "NMC" and R[l]["usable"] and not R[l][flagkey] and keep(l, "rises")]
        r1 = [R[l]["ratio1"] for l in sel if R[l]["ratio1"] is not None]
        r2 = [R[l]["ratio2"] for l in sel if R[l]["ratio2"] is not None]
        m1, m2 = median(r1), median(r2)
        p_block(prefix, 10, {"a": {"value": m1, "count": len(r1), "of": len(sel), "verdict": hv(None if m1 is None else m1 < 1.0)},
                             "b": {"value": m2, "count": len(r2), "of": len(sel),
                                   "verdict": hv(None if m2 is None else 0.95 <= m2 <= 1.10)}}, out)
    # P11
    if 11 in todo:
        a_c = b_c = c_c = 0
        per_T = {10: 0, 25: 0, 40: 0}
        judged = 0
        missing = False
        for l in P11_TESTS:
            if not keep(l, "rises"):
                continue
            pc = R[l].get("partC")
            if pc is None:
                missing = True
                continue
            j = BAND_MEDIAN["cold" if R[l]["temp_c"] == 10 else "warm"]
            lv = pc["levers"][j]
            a = lv["share_analytic"] < 0.05
            b = lv["median_gap_diff_points"] < 1.0
            c = lv["pairs_needed"] is None or lv["pairs_needed"] > 1000
            a_c += a
            b_c += b
            c_c += c
            per_T[R[l]["temp_c"]] += (a and b and c)
            judged += 1
        allok = None if missing or judged == 0 else (a_c == judged and b_c == judged and c_c == judged)
        p_block(prefix, 11, {"a": {"count": a_c, "of": judged, "verdict": hv(None if missing or judged == 0 else a_c == judged)},
                             "b": {"count": b_c, "of": judged, "verdict": hv(None if missing or judged == 0 else b_c == judged)},
                             "c": {"count": c_c, "of": judged, "verdict": hv(None if missing or judged == 0 else c_c == judged)}}, out)
        for T in (10, 25, 40):
            out["%s/11/T%d/count" % (prefix, T)] = per_T[T]
            out["%s/11/T%d/of" % (prefix, T)] = sum(1 for l in P11_TESTS if keep(l, "rises") and R[l]["temp_c"] == T)
        out["%s/11/verdict" % prefix] = hv(allok)
    return out


# ================================================================================================ the run
def load_records(laptop_dir):
    lap = json.load(open(os.path.join(laptop_dir, "laptop.json")))
    R = {}
    for lab, t in lap["tests"].items():
        tem, cur, heat = t["temperatures"], t["currents"], t["heats"]
        aged = [i + 1 for i, c in enumerate(t["cells"]) if c in ("Y1", "GS3")]
        R[lab] = {"label": lab, "number": t["number"], "module": t["module"], "chemistry": t["chemistry"],
                  "ageing": t["ageing"], "r_mohm": t["r_mohm"], "temp_c": t["temp_c"], "cells": t["cells"],
                  "aged_cells": aged, "settled_rises": tem["settled_rises"], "settled_spread": tem["settled_spread"],
                  "S_mean_K": tem["S_mean_K"], "S_max_K": tem["S_max_K"], "F_K": tem["F_K"],
                  "c": tem["cycle_mean_rise_K"], "d": tem["discharge_mean_rise_K"], "warmest": tem["warmest"],
                  "warmest_discharge": tem["warmest_discharge"], "usable": cur["usable"],
                  "flag_registered": cur["flag_registered"], "flag_1pct": cur["flag_1pct"],
                  "largest_carrier_registered": cur["largest_carrier_registered"],
                  "largest_carrier_1pct": cur["largest_carrier_1pct"],
                  "heat_any": heat["heat_kJ"] if heat else None, "heat_W_any": heat["heat_W"] if heat else None,
                  "ambient_discharge_mean_C": tem["ambient_discharge_mean_C"], "raw": t}
    return lap, R


def run(args):
    t0 = time.time()
    import thermal_lever as TL                 # Stage 1, unchanged: A_OUTER
    A_OUTER = TL.A_OUTER
    C = float(json.load(open(path("results/posthoc.json")))["time_constants"]["C_cell_J_per_K"])
    lap, R = load_records(args.laptop)
    levers = read_levers()
    out = {"meta/quick": bool(args.quick), "meta/replicate": args.replicate, "meta/partB_run": not args.no_partb,
           "meta/C_J_per_K": C, "meta/A_outer_m2": A_OUTER, "meta/raw_present": lap["meta"]["raw_present"],
           "meta/archive_sha256": lap["meta"]["archive_sha256"]}
    n_gap, n_pairs = (N_GAP_QUICK, N_PAIRS_QUICK) if args.quick else (N_GAP, N_PAIRS)
    out["meta/n_gap_modules"] = n_gap
    out["meta/n_pair_modules"] = n_pairs
    workers = max(1, min(4, args.workers))

    # ---- per test: sections 3 to 6 as the laptop gave them, the selections of section 5, h of 6.5
    for lab in sorted(R):
        r, t = R[lab], R[lab]["raw"]
        tem, cur, heat, cool = t["temperatures"], t["currents"], t["heats"], t["cooling"]
        P = "t/%s/" % lab
        heats_ok = cur["usable"] and not cur["flag_registered"] and heat is not None       # SPEC 5, D131 detail 3
        r["heats_ok"] = heats_ok
        for k, v in (("number", t["number"]), ("flag/settled_rises", tem["settled_rises"]),
                     ("flag/settled_spread", tem["settled_spread"]), ("tol_K", tem["tol_K"]),
                     ("resolution_step_K", tem["resolution_step_K"]), ("ambient_change_K", tem["ambient_change_K"]),
                     ("S_mean_K", tem["S_mean_K"]), ("S_max_K", tem["S_max_K"]), ("U_mean_K", tem["U_mean_K"]),
                     ("U_max_K", tem["U_max_K"]), ("F_K", tem["F_K"]), ("eq7_printed_K", tem["eq7_printed_K"]),
                     ("eq7_drawn_K", tem["eq7_drawn_K"]), ("eq7_printed_uncorrected_K", tem["eq7_printed_uncorrected_K"]),
                     ("eq7_drawn_uncorrected_K", tem["eq7_drawn_uncorrected_K"]), ("warmest", tem["warmest"]),
                     ("warmest_discharge", tem["warmest_discharge"]), ("V_rest_V", t["V_rest_V"]),
                     ("largest_heat", heat["largest_heat"] if heats_ok else None)):
            out[P + k] = v
        for k in ("usable", "k", "residual_rms_A", "closure_before_A", "closure_after_A", "tol_registered_A", "tol_1pct_A",
                  "flag_registered", "flag_1pct", "share_spread_registered", "share_spread_1pct",
                  "largest_carrier_registered", "largest_carrier_1pct"):
            out[P + "currents/" + k] = cur[k]
        out[P + "currents/flat"] = ",".join(str(x) for x in cur["flat"])
        out[P + "currents/saturated"] = ",".join(str(x) for x in cur["saturated"])
        r["h"], r["h_free"], r["h_600"] = [], [], []
        for i in range(4):
            Q = P + "c/%d/" % (i + 1)
            for k in ("rest_C", "fitted_change_K", "scatter_K", "cycle_mean_rise_K", "discharge_mean_rise_K"):
                out[Q + k] = tem[k][i]
            for k in ("zero_A", "throughput_Ah", "share_registered", "share_1pct", "settle_s"):
                out[Q + k] = cur[k][i]
            for k in ("Q0_Ah", "heat_kJ", "heat_Vm_kJ", "heat_contact_kJ", "heat_full_kJ", "heat_W", "held_rows"):
                out[Q + k] = heat[k][i] if heats_ok else None
            cv = cool[i]
            for k in ("tau_s", "tau_lo_s", "tau_hi_s", "tau_free_s", "tau_free_lo_s", "tau_free_hi_s", "tau_600_s",
                      "tau_600_lo_s", "tau_600_hi_s", "fits_disagree"):
                out[Q + k] = cv[k]
            lg = is_lg(t["cells"][i])
            hreg = C / (cv["tau_s"] * A_OUTER) if (lg and cv["tau_s"]) else None
            hfree = C / (cv["tau_free_s"] * A_OUTER) if (lg and cv["tau_free_s"]) else None
            h600 = C / (cv["tau_600_s"] * A_OUTER) if (lg and cv["tau_600_s"]) else None
            out[Q + "h_W_m2K"] = hreg
            out[Q + "h_free_W_m2K"] = hfree
            out[Q + "h_600_W_m2K"] = h600
            r["h"].append(hreg)
            r["h_free"].append(hfree)
            r["h_600"].append(h600)
        r["fits_disagree"] = [cool[i]["fits_disagree"] for i in range(4)]
        # SPEC 7.3: per test rank correlation
        rk = spearman(r["c"], heat["heat_kJ"]) if heats_ok else None
        out[P + "rank_rise_heat"] = rk

    # ---- 7.2 the factorial
    for resp in ("S_mean", "S_max"):
        for reading in ("test32_aged", "test32_unaged"):
            for sname in ("all", "settled"):
                rows = [(levels_of(R[l], reading), R[l][resp + "_K"]) for l in sorted(R)
                        if sname == "all" or R[l]["settled_spread"]]
                eff = factorial(rows)
                for e, d in eff.items():
                    for k, v in d.items():
                        out["A/effect/%s/%s/%s/%s/%s" % (resp, reading, sname, e, k)] = v
    for T in (10, 25, 40):
        out["A/level_mean/S_mean/T%d" % T] = mean([R[l]["S_mean_K"] for l in R if R[l]["temp_c"] == T])
    for rr in (0, 1, 3):
        out["A/level_mean/S_mean/R%d" % rr] = mean([R[l]["S_mean_K"] for l in R if R[l]["r_mohm"] == rr])

    # ---- 7.3 whose heat
    wh = whose_heat({l: {"c": R[l]["c"], "heat_kJ": R[l]["heat_any"]} for l in R if R[l]["heats_ok"]})
    for k, v in wh.items():
        out["A/whose_heat/" + k] = v

    # ---- 7.4 the spread of the shares
    for tol in ("registered", "1pct"):
        key = "share_spread_" + tol
        for rr in (0, 1, 3):
            out["A/share_spread/%s/R%d" % (tol, rr)] = mean([R[l]["raw"]["currents"][key] for l in R
                                                            if R[l]["r_mohm"] == rr and R[l]["usable"]])
        for T in (10, 25, 40):
            out["A/share_spread/%s/T%d" % (tol, T)] = mean([R[l]["raw"]["currents"][key] for l in R
                                                           if R[l]["temp_c"] == T and R[l]["usable"]])
        for rr in (0, 1, 3):
            for T in (10, 25, 40):
                out["A/share_spread/%s/R%d_T%d" % (tol, rr, T)] = mean([R[l]["raw"]["currents"][key] for l in R
                                                                       if R[l]["r_mohm"] == rr and R[l]["temp_c"] == T and R[l]["usable"]])

    # ---- 7.5 Part B
    tasks, index = [], []
    nmc = [l for l in sorted(R) if R[l]["chemistry"] == "NMC"]
    partb_tests = [l for l in nmc if R[l]["usable"] and R[l]["heat_any"] is not None
                   and (not R[l]["flag_registered"] or not R[l]["flag_1pct"])]
    for l in partb_tests:
        r = R[l]
        Tamb = r["ambient_discharge_mean_C"] + 273.15
        any_disagree = any(x is True for x in r["fits_disagree"])
        for i in range(4):
            q = r["heat_W_any"][i]
            for variant, hl in (("reg", r["h"]), ("free", r["h_free"]), ("600", r["h_600"])):
                h = hl[i]
                if variant != "reg" and not any_disagree:     # SPEC 11.14: every LG cell, not only those that disagree
                    continue
                if h is None or q is None:
                    continue
                tasks.append((q, h, Tamb))
                index.append((l, i, variant))
    hs_all = [R[l]["h"][i] for l in nmc for i in range(4) if is_lg(R[l]["cells"][i]) and R[l]["h"][i] is not None]
    none_all = sum(1 for l in nmc for i in range(4) if is_lg(R[l]["cells"][i]) and R[l]["h"][i] is None)
    h_med = median(hs_all)
    h_25 = median([R[l]["h"][i] for l in nmc if R[l]["temp_c"] == 25 for i in range(4)
                   if is_lg(R[l]["cells"][i]) and R[l]["h"][i] is not None])
    out["B/median_h_P9"] = h_med
    out["B/h_P9_cells"] = len(hs_all)
    out["B/h_P9_none"] = none_all
    out["B/median_h_25C"] = h_25
    res_b = {}
    checks = {}
    if not args.no_partb and (tasks or h_med is not None):
        extra = []
        if h_med is not None:
            extra.append(("check_h_median", (0.666175, h_med, 298.15)))
        if h_25 is not None:
            extra.append(("check_h_25C", (0.666175, h_25, 298.15)))
        with ProcessPoolExecutor(max_workers=workers, initializer=_partb_init) as ex:
            got = list(ex.map(partb_one, tasks))
            got_x = list(ex.map(partb_dT, [x[1] for x in extra]))
        for key, val in zip(index, got):
            res_b[key] = val
        for (name, _), v in zip(extra, got_x):
            checks[name] = v
    out["B/check_h_median/dT_K"] = checks.get("check_h_median")
    out["B/check_h_25C/dT_K"] = checks.get("check_h_25C")
    stage7_dt = float(json.load(open(path("results/stage7_partB.json")))["registered"]["dT_cell_K"])   # SPEC 11.26
    out["B/stage7_dT_K"] = stage7_dt
    out["B/check_stage7_dT_K"] = stage7_dt
    for name in ("check_h_median", "check_h_25C"):
        if checks.get(name) is not None:
            out["B/%s/relative_change" % name] = checks[name] / stage7_dt - 1.0
    r1s, r2s = [], []
    for l in sorted(R):
        r = R[l]
        r["ratio1"] = r["ratio2"] = None
        P = "t/%s/" % l
        if r["chemistry"] != "NMC":
            continue
        for i in range(4):
            v = res_b.get((l, i, "reg"))
            if r["heats_ok"]:
                out[P + "c/%d/inside_dT_K" % (i + 1)] = v["D_in"] if v else None
                out[P + "c/%d/mean_less_tc_K" % (i + 1)] = v["m"] if v else None
        any_disagree = any(x is True for x in r["fits_disagree"])
        for variant in ("reg", "free", "600"):
            vals = [res_b.get((l, i, variant)) for i in range(4)]     # SPEC 11.14: every cell at that fit's h
            if all(v is not None for v in vals) and l in partb_tests:
                d = r["d"]
                D = [v["D_in"] for v in vals]
                dm = [d[i] + vals[i]["m"] for i in range(4)]
                ratio1 = float(np.mean(D)) / r["S_mean_K"]
                rng = max(d) - min(d)
                ratio2 = (max(dm) - min(dm)) / rng if rng != 0 else None
            else:
                ratio1 = ratio2 = None
            if variant == "reg":
                r["ratio1"], r["ratio2"] = ratio1, ratio2
                if r["heats_ok"]:
                    out[P + "partB/ratio1"] = ratio1
                    out[P + "partB/ratio2"] = ratio2
                    r1s.append(ratio1)
                    r2s.append(ratio2)
            elif any_disagree and r["heats_ok"]:
                out[P + "partB/ratio1_%s" % variant] = ratio1
                out[P + "partB/ratio2_%s" % variant] = ratio2
    out["B/median_ratio1"] = median(r1s)
    out["B/median_ratio2"] = median(r2s)

    # ---- 7.6 Part C
    ctasks = []
    for l in sorted(R):
        r = R[l]
        c = np.array(r["c"], dtype=float)
        o = (c - c.mean()).tolist()
        band = "cold" if r["temp_c"] == 10 else "warm"
        js = (COLD_BAND if band == "cold" else WARM_BAND) + OTHERS
        ctasks.append((r["number"], o, {j: levers[j] for j in js}, band, n_gap, n_pairs, args.replicate))
    by_number = {R[l]["number"]: l for l in R}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        cres = list(ex.map(partc_test, ctasks))
    for t_no, res in cres:
        l = by_number[t_no]
        R[l]["partC"] = res
        P = "t/%s/partC/" % l
        out[P + "v_T_K2"] = res["v_T_K2"]
        for j, d in res["levers"].items():
            for k in ("share_analytic", "share_simulated", "median_gap_without", "median_gap_with",
                      "median_gap_diff_points", "mean_gap_diff_points", "p95_gap_diff_points"):
                out[P + "%d/%s" % (j, k)] = d[k]
            if "delta" in d:
                for k in ("delta", "sd_pair", "pairs_needed", "modules_needed"):
                    out[P + "%d/%s" % (j, k)] = d[k]
    # beside (D131 detail 5): the median of the six tests at each ambient and resistance, at the band's median lever
    for T in (10, 25, 40):
        j = BAND_MEDIAN["cold" if T == 10 else "warm"]
        for rr in (0, 1, 3):
            six = [l for l in R if R[l]["temp_c"] == T and R[l]["r_mohm"] == rr]
            for k in ("share_analytic", "median_gap_diff_points", "pairs_needed"):
                out["C/median6/T%d_R%d/%s" % (T, rr, k)] = median6([R[l]["partC"]["levers"][j][k] for l in six])

    # ---- 7.7 the scorecard
    out.update(scorecard(R, "P"))
    out.update(scorecard(R, "Pbeside/settled", settled=True))
    out.update(scorecard(R, "Pbeside/test32_unaged", test32="unaged", only=[7]))
    out.update(scorecard(R, "Pbeside/tol_1pct", tol="1pct", only=[5, 8, 10]))
    out.update(scorecard(R, "Pbeside/discharge", warm="d", only=[5, 7, 8]))
    out.update(scorecard(R, "Pbeside/unflagged", unflagged=True, only=[8]))
    out["meta/seconds"] = round(time.time() - t0, 3)
    clean = {}
    for k, v in out.items():
        if isinstance(v, (np.floating, float)):
            v = float(v)
            v = v if math.isfinite(v) else None
        elif isinstance(v, (np.integer,)):
            v = int(v)
        elif isinstance(v, np.bool_):
            v = bool(v)
        clean[k] = v
    with open(args.out, "w") as f:
        json.dump(clean, f, indent=0, sort_keys=True)
    return clean


def main():
    ap = argparse.ArgumentParser(description="Stage 8 V2, the workspace part")
    ap.add_argument("--laptop", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--replicate", type=int, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--no-partb", action="store_true")
    args = ap.parse_args()
    if args.replicate is not None and not 1 <= args.replicate <= 20:
        raise SystemExit("--replicate r takes r = 1 to 20 (SPEC 10.5)")
    res = run(args)
    print("done: %d keys, %.1f s" % (len(res), res["meta/seconds"]))


if __name__ == "__main__":
    main()
