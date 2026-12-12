#!/usr/bin/env python3
"""Stage 8, Part A0, item 7: what the factorial can tell from zero, by a method fixed before any outcome.

The design: 54 tests, each run once, the full factorial of ambient (3 levels), interconnection resistance (3),
chemistry (3) and ageing (2). The response is one number a test (the spread, as defined in DECISIONS.md).
The model keeps the mean, the four main effects (7 degrees of freedom) and the six two-factor interactions (18);
the noise is what is left, the three- and four-factor interactions pooled (20 + 8 = 28 degrees of freedom), its
variance s^2 that residual sum of squares over 28. An effect is the difference between the mean responses at two
levels of a factor, each a mean of 18 tests (ambient, resistance, chemistry) or of 27 (ageing); its standard error
is s sqrt(2 / 18) or s sqrt(2 / 27), and the test is t with 28 degrees of freedom, two-sided at 5 %.
The smallest effect told from zero is the one found with power 0.80: delta = nc(28) sigma sqrt(2 / n), with
nc(df) the noncentrality at which the noncentral t reaches that power (Stages 4, 5 and 7's calculation).
Before the outcome the noise is unknown, so the effect is stated in units of sigma; with the noise found from the
tests it becomes degrees.

The noncentral t is computed here by quadrature over the distribution of the noise's estimate (numpy and the
standard library, no scipy): T = (Z + nc) / S with S^2 a chi-square over its degrees of freedom, so
P(T > c) = E[Phi(nc - c S)].

Usage: python3 src/stage8/a0_power.py     (writes results/stage8_a0_power.json)
"""
import itertools
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ALPHA, POWER = 0.05, 0.80
LEVELS = (3, 3, 3, 2)                   # ambient, interconnection resistance, chemistry, ageing
FACTORS = ("ambient", "resistance", "chemistry", "ageing")
MIN_NOISE_ORDER = 3
_X, _W = np.polynomial.legendre.leggauss(600)


def phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def _s_nodes(df):
    """Nodes and weights for E[g(S)], S = sqrt(chi2_df / df): Gauss-Legendre over the range that holds S."""
    hi = 1.0 + 12.0 / math.sqrt(2.0 * df) + (6.0 if df < 6 else 0.0)
    s = 0.5 * hi * (_X + 1.0)
    logf = math.log(2.0) + 0.5 * df * math.log(0.5 * df) - math.lgamma(0.5 * df) + (df - 1.0) * np.log(s) - 0.5 * df * s * s
    return s, 0.5 * hi * _W * np.exp(logf)


def power(nc, df, crit=None):
    """Two-sided power of the t-test with df degrees of freedom at noncentrality nc."""
    c = t_crit(df) if crit is None else crit
    s, w = _s_nodes(df)
    return float(sum(wi * (phi(nc - c * si) + phi(-nc - c * si)) for si, wi in zip(s, w)))


def _bisect(f, lo, hi, tol=1e-12):
    flo = f(lo)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)


_CRIT = {}


def t_crit(df):
    if df not in _CRIT:
        _CRIT[df] = _bisect(lambda c: power(0.0, df, crit=c) - ALPHA, 1.5, 15.0)
    return _CRIT[df]


def nc_needed(df):
    c = t_crit(df)
    return _bisect(lambda nc: power(nc, df, crit=c) - POWER, 0.5, 20.0)


def term_df(levels):
    """Degrees of freedom of the interactions of each order in a full factorial."""
    out = {}
    for k in range(1, len(levels) + 1):
        out[k] = sum(int(np.prod([levels[i] - 1 for i in c])) for c in itertools.combinations(range(len(levels)), k))
    return out


def noise_df(levels, min_order=MIN_NOISE_ORDER):
    return sum(v for k, v in term_df(levels).items() if k >= min_order)


def detectable(n_per_level, df):
    """The smallest difference between two level means told from zero, in units of the noise's sd."""
    return nc_needed(df) * math.sqrt(2.0 / n_per_level)


def full_design(levels):
    return [tuple(c) for c in itertools.product(*[range(n) for n in levels])]


def _model_matrix(design, levels, max_order):
    cols = [np.ones(len(design))]
    dummies = [[np.array([1.0 if row[f] == lv else 0.0 for row in design]) for lv in range(1, levels[f])]
               for f in range(len(levels))]
    for k in range(1, max_order + 1):
        for combo in itertools.combinations(range(len(levels)), k):
            for pick in itertools.product(*[dummies[f] for f in combo]):
                cols.append(np.prod(pick, axis=0))
    return np.column_stack(cols)


def contrast_test(y, design, levels, factor, level_a, level_b, min_noise_order=MIN_NOISE_ORDER):
    """The difference between the mean responses at two levels of a factor, tested against the pooled noise."""
    y = np.asarray(y, float)
    X = _model_matrix(design, levels, min_noise_order - 1)
    beta, _, rank, _ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    df = len(y) - int(rank)
    s2 = float(resid @ resid) / df
    a = np.array([row[factor] == level_a for row in design])
    b = np.array([row[factor] == level_b for row in design])
    diff = float(y[b].mean() - y[a].mean())
    se = math.sqrt(s2 * (1.0 / a.sum() + 1.0 / b.sum()))
    t = diff / se if se > 0 else float("inf") if diff else 0.0
    return {"difference": diff, "noise_sd": math.sqrt(s2), "df": df, "se": se, "t": t,
            "p_reject": bool(abs(t) > t_crit(df))}


def design_with_test_moved(design, from_cell, to_cell):
    """The design with one test moved from one cell of the factorial to another (which then holds two)."""
    out = list(design)
    out[out.index(tuple(from_cell))] = tuple(to_cell)
    return out


def _ls_parts(design, levels, factor, level_a, level_b, min_noise_order):
    X = _model_matrix(design, levels, min_noise_order - 1)
    full = full_design(levels)
    Xf = _model_matrix(full, levels, min_noise_order - 1)
    a = np.array([row[factor] == level_a for row in full])
    b = np.array([row[factor] == level_b for row in full])
    c = Xf[b].mean(axis=0) - Xf[a].mean(axis=0)       # the two levels' means over the other factors' levels
    pinv = np.linalg.pinv(X)
    if np.abs(c - c @ pinv @ X).max() > 1e-8:
        raise SystemExit("the contrast cannot be estimated from this design")
    rank = int(np.linalg.matrix_rank(X))
    return X, pinv, c, len(design) - rank


def ls_contrast(y, design, levels, factor, level_a, level_b, min_noise_order=MIN_NOISE_ORDER):
    """As contrast_test, by least squares on the design as run (tests need not fill the factorial evenly): the
    difference between the two levels' fitted means, each averaged evenly over the other factors' levels."""
    y = np.asarray(y, float)
    X, pinv, c, df = _ls_parts(design, levels, factor, level_a, level_b, min_noise_order)
    beta = pinv @ y
    resid = y - X @ beta
    s2 = float(resid @ resid) / df
    k = math.sqrt(float(c @ pinv @ pinv.T @ c))
    diff = float(c @ beta)
    se = math.sqrt(s2) * k
    t = diff / se if se > 0 else float("inf") if diff else 0.0
    return {"difference": diff, "noise_sd": math.sqrt(s2), "df": df, "se": se, "se_over_sd": k, "t": t,
            "p_reject": bool(abs(t) > t_crit(df))}


def detectable_ls(design, levels, factor, level_a, level_b, min_noise_order=MIN_NOISE_ORDER):
    """The smallest effect told from zero on the design as run, in units of the noise's sd."""
    X, pinv, c, df = _ls_parts(design, levels, factor, level_a, level_b, min_noise_order)
    return nc_needed(df) * math.sqrt(float(c @ pinv @ pinv.T @ c))


TEST32_AS_LABELLED = (1, 1, 0, 0)       # 25 C, 1 mOhm, NMC, unaged: the label of the data article's Table 5, row 32
TEST32_BY_ITS_CELLS = (1, 1, 0, 1)      # the same test read as aged, as the cells the table lists would make it


def main():
    df = noise_df(LEVELS)
    moved = design_with_test_moved(full_design(LEVELS), TEST32_AS_LABELLED, TEST32_BY_ITS_CELLS)
    doc = {"what": "Stage 8 A0 item 7: smallest effects told from zero, in units of the noise's sd, before any outcome",
           "levels": dict(zip(FACTORS, LEVELS)), "tests": int(np.prod(LEVELS)), "alpha": ALPHA, "power": POWER,
           "df_by_order": term_df(LEVELS), "noise_df": df, "t_crit": t_crit(df), "nc_needed": nc_needed(df),
           "detectable_in_sd": {"ambient_two_levels_18_against_18": detectable(18, df),
                                "resistance_two_levels_18_against_18": detectable(18, df),
                                "ageing_27_against_27": detectable(27, df)},
           "with_test_32_read_as_aged_26_against_28": {
               "tests": len(moved), "noise_df": _ls_parts(moved, LEVELS, 3, 0, 1, MIN_NOISE_ORDER)[3],
               "fit": "least squares on the design as run; each level's mean averaged evenly over the other factors' levels",
               "detectable_in_sd": {"ambient_40_against_10": detectable_ls(moved, LEVELS, 0, 0, 2),
                                    "resistance_3_against_0": detectable_ls(moved, LEVELS, 1, 0, 2),
                                    "ageing": detectable_ls(moved, LEVELS, 3, 0, 1)}},
           "beside_LG_M50T_tests_alone": {"levels": [3, 3, 2], "tests": 18, "noise_df": noise_df((3, 3, 2)),
                                          "t_crit": t_crit(noise_df((3, 3, 2))), "nc_needed": nc_needed(noise_df((3, 3, 2))),
                                          "detectable_in_sd": {"ambient_two_levels_6_against_6": detectable(6, noise_df((3, 3, 2))),
                                                               "resistance_two_levels_6_against_6": detectable(6, noise_df((3, 3, 2))),
                                                               "ageing_9_against_9": detectable(9, noise_df((3, 3, 2)))}}}
    with open(os.path.join(ROOT, "results", "stage8_a0_power.json"), "w") as f:
        json.dump(doc, f, indent=1)
    print(json.dumps(doc, indent=1))


if __name__ == "__main__":
    main()
