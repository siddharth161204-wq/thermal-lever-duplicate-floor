#!/usr/bin/env python3
"""Stage 8: the table of Part A item 1, the scorecard, and the summary that the README, the note and the state
document quote, all from the frozen analysis's results (DECISIONS.md D133, D134).

Reads results/stage8_results.json (the study's code, src/stage8/s8_analysis.py, as frozen in d76e179),
verification/stage8/ind8_results.json (the independent recomputation, as frozen), results/stage8_laptop/main/
raw_check.csv, inputs/piombo2024/table5_test_matrix.csv and results/stage7_paper_numbers.json. Computes nothing that
the frozen code computes; what it adds is of three kinds, each under its own key of the summary:
  `registered`: numbers the frozen code wrote, gathered (ranges, medians and counts over its per-test values);
  `beside`: what predictions_stage8.md promised to report beside a verdict and the frozen code does not write,
            computed here from the frozen code's per-test values and, for each, from the independent code's too,
            the two compared (they must agree to 1e-9 relative);
  `posthoc`: readings made after the outcomes were open, each labelled post hoc wherever it is quoted (D134).

Writes results/stage8_tests.csv, results/stage8_scorecard.json and .md, results/stage8_summary.json.

Usage: python3 -I src/stage8/s8_report.py
"""
import csv
import json
import math
import os
import statistics as st
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

MAIN = os.path.join(ROOT, "results", "stage8_results.json")
IND = os.path.join(ROOT, "verification", "stage8", "ind8_results.json")
RAW = os.path.join(ROOT, "results", "stage8_laptop", "main", "raw_check.csv")
TABLE5 = os.path.join(ROOT, "inputs", "piombo2024", "table5_test_matrix.csv")
S7 = os.path.join(ROOT, "results", "stage7_paper_numbers.json")
OUT_TESTS = os.path.join(ROOT, "results", "stage8_tests.csv")
OUT_SCORE = os.path.join(ROOT, "results", "stage8_scorecard.json")
OUT_SCORE_MD = os.path.join(ROOT, "results", "stage8_scorecard.md")
OUT_SUM = os.path.join(ROOT, "results", "stage8_summary.json")

AGED_CELLS = {"Y1", "GS3"}


def table5():
    with open(TABLE5) as f:
        rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
    return {int(r["test_no"]): r for r in rows}


TABLE5_NAMES = {n: [r[f"pos{i}"] for i in range(1, 5)] for n, r in table5().items()}
P1_TESTS = {10: "M1_NMC_Unaged_R0_T10", 25: "M1_NMC_Unaged_R0_T25", 40: "M1_NMC_Unaged_R0_T40"}
P11_TESTS = ["M1_NMC_Unaged_R0_T10", "M1_NMC_Unaged_R0_T25", "M1_NMC_Unaged_R0_T40",
             "M2_NMC_Unaged_R1_T10", "M2_NMC_Unaged_R1_T25", "M2_NMC_Unaged_R1_T40",
             "M1_NMC_Unaged_R3_T10", "M1_NMC_Unaged_R3_T25", "M1_NMC_Unaged_R3_T40"]
WARM = list(range(5, 28, 2)) + [32]
COLD = list(range(6, 29, 2)) + [29, 31, 33]
MEDIAN_LEVER = {"warm": 5, "cold": 12}
LARGEST_COLD = 20          # KIT 10-100 1.67/1.00C 10 to 25 C, -11.59 % per K (Stage 7)
D2_FOUR = 2.0588           # expected range of four independent standard normal values


# ------------------------------------------------------------------------------------------------------------ reading
def load(path):
    with open(path) as f:
        return json.load(f)


class Res:
    """The flat results of one code, read by test label."""

    def __init__(self, d):
        self.d = d
        self.tests = sorted({k.split("/")[1] for k in d if k.startswith("t/")}, key=lambda t: d[f"t/{t}/number"])

    def t(self, lab, key):
        return self.d.get(f"t/{lab}/{key}")

    def c(self, lab, i, key):
        return self.d.get(f"t/{lab}/c/{i}/{key}")

    def cells(self, lab):
        names = [self.c(lab, i, "cell") for i in range(1, 5)]
        if any(n is None for n in names):          # the independent code writes no names: Table 5's, as checked
            names = TABLE5_NAMES[self.t(lab, "number")]
        return names


def T_of(lab):
    return int(lab.split("_T")[1])


def R_of(lab):
    return int(lab.split("_")[3][1:])


def module_of(lab):
    return lab.split("_")[0]


def chem_of(lab):
    return lab.split("_")[1]


def aged_by_cells(r, lab):
    return any(c in AGED_CELLS for c in r.cells(lab))


def mean(v):
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None


def median(v):
    v = [x for x in v if x is not None]
    return st.median(v) if v else None


def argmax_or_none(v):
    m = max(v)
    idx = [i for i, x in enumerate(v) if abs(x - m) <= 1e-12]
    return idx[0] + 1 if len(idx) == 1 else None


def rng(v):
    v = [x for x in v if x is not None]
    return {"min": min(v), "max": max(v), "median": st.median(v), "n": len(v)} if v else None


# --------------------------------------------------------------------------------------------- Part A item 1's table
def tests_table(r):
    t5 = table5()
    cols = ["test", "label", "module", "ambient_C", "R_mohm", "chemistry", "ageing_label", "aged_by_cells",
            "cell_1", "cell_2", "cell_3", "cell_4", "settled_rises", "settled_spread",
            "S_mean_K", "S_max_K", "U_mean_K", "U_max_K", "F_K", "S_mean_over_F",
            "rise_cycle_1_K", "rise_cycle_2_K", "rise_cycle_3_K", "rise_cycle_4_K",
            "share_1", "share_2", "share_3", "share_4",
            "heat_1_kJ", "heat_2_kJ", "heat_3_kJ", "heat_4_kJ",
            "warmest", "largest_heat", "largest_share", "currents_flag_registered"]
    rows = []
    for lab in r.tests:
        n = r.t(lab, "number")
        row = {"test": n, "label": lab, "module": module_of(lab), "ambient_C": T_of(lab), "R_mohm": R_of(lab),
               "chemistry": chem_of(lab), "ageing_label": lab.split("_")[2],
               "aged_by_cells": aged_by_cells(r, lab),
               "settled_rises": r.t(lab, "flag/settled_rises"), "settled_spread": r.t(lab, "flag/settled_spread")}
        names = [r.c(lab, i, "cell") for i in range(1, 5)]
        expect = [t5[n][f"pos{i}"] for i in range(1, 5)]
        if names != expect:
            raise SystemExit(f"STOP: {lab} names {names} differ from Table 5's {expect}")
        for i in range(4):
            row[f"cell_{i + 1}"] = names[i]
            row[f"rise_cycle_{i + 1}_K"] = r.c(lab, i + 1, "cycle_mean_rise_K")
            row[f"share_{i + 1}"] = r.c(lab, i + 1, "share_registered")
            row[f"heat_{i + 1}_kJ"] = r.c(lab, i + 1, "heat_kJ")
        for k in ("S_mean_K", "S_max_K", "U_mean_K", "U_max_K", "F_K"):
            row[k] = r.t(lab, k)
        row["S_mean_over_F"] = row["S_mean_K"] / row["F_K"]
        row["warmest"] = r.t(lab, "warmest")
        row["largest_heat"] = r.t(lab, "largest_heat")
        row["largest_share"] = r.t(lab, "currents/largest_carrier_registered")
        row["currents_flag_registered"] = r.t(lab, "currents/flag_registered")
        rows.append(row)
    with open(OUT_TESTS, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: (repr(v) if isinstance(v, float) else v) for k, v in row.items()})
    return rows


# ---------------------------------------------------------------------------------------------------- the scorecard
RULES = {
    1: ("(a) S_mean below 2.043, 1.063 and 0.584 K at 10, 25 and 40 C in M1_NMC_Unaged_R0_T10, _T25, _T40; "
        "(b) at 10 C below 0.947 K; (c) at 25 C S_max above 0.471 C",
        "1.16, 0.63 and 0.35 K (forecast with the approach at h = 10); about 0.38 to 0.54 K (sources); about 40 %"),
    2: ("(a) mean S_mean largest at 10 C and smallest at 40 C over 18 tests each; (b) 1 < mean(10 C) / mean(40 C) < 2.65",
        "factor 1.6; about 60 %"),
    3: ("(a) mean S_mean smallest at 0 and largest at 3 mOhm over 18 tests each; (b) mean(3) >= 1.5 mean(0)",
        "ratio about 2.5; about 70 %"),
    4: ("S_mean > 3 F in at least 27 of the 54 tests", "about 32 of 54 (10 to 50); about 55 %"),
    5: ("(a) the cell with the largest heat has the largest mean rise over the cycle in at least the chance count of "
        "tests; (b) rise per kJ of own heat (position and test as factors) positive and below 0.89 K per kJ",
        "count about 21 of 54; 0.31 to 0.54 K per kJ (0.20 to 0.89); about 40 %"),
    6: ("d = mean rise of cells 2 and 3 less cells 1 and 4: (a) mean d over 0 mOhm tests > 0; (b) mean d at 3 mOhm < "
        "mean d at 0 mOhm", "d 0.36, 0.21 and 0.12 K at 10, 25 and 40 C (equal currents); about 40 %"),
    7: ("the aged cell in position 4 is the warmest in fewer than 9 of the 19 tests with one aged cell",
        "5 or 6 of 19; about 55 %"),
    8: ("the cell with the largest share of throughput is the warmest in at least the chance count of tests",
        "about 19 of 54; about 45 %"),
    9: ("median loss coefficient over the LG M50T cells of the 18 NMC tests between 5 and 25 W/(m2 K)",
        "about 15 W/(m2 K); about 65 %"),
    10: ("(a) median ratio 1 below 1; (b) median ratio 2 between 0.95 and 1.10, over the NMC tests with heats",
         "ratio 1 about 0.7, ratio 2 about 1.02; about 55 %"),
    11: ("in each of the nine NMC unaged modules at its band's median lever: (a) thermal share below 5 %; (b) median "
         "gap raised by less than 1 point; (c) more than 1,000 pairs",
         "share 4.1 % at 10 C, 0.2 % at 25 C, 0.06 % at 40 C; about 4,000 pairs at 10 C; about 60 %"),
}


def found_text(d, n, pre="P"):
    g = lambda k: d.get(f"{pre}/{n}/{k}")
    f = lambda x, p=4: "null" if x is None else f"{x:.{p}f}"
    if n == 1:
        return (f"S_mean {f(g('a_T10/value'))}, {f(g('a_T25/value'))}, {f(g('a_T40/value'))} K; "
                f"S_max at 25 C {f(g('c/value'))} K")
    if n == 2:
        return (f"means {f(g('mean/T10'))}, {f(g('mean/T25'))}, {f(g('mean/T40'))} K; factor {f(g('b/value'))}")
    if n == 3:
        return (f"means {f(g('mean/R0'))}, {f(g('mean/R1'))}, {f(g('mean/R3'))} K; ratio {f(g('b/value'))}")
    if n == 4:
        return f"{g('a/count')} of {g('a/of')} (threshold {g('a/threshold')})"
    if n == 5:
        return (f"(a) {g('a/count')} of {g('a/of')} (chance {g('a/chance')}); (b) {f(g('b/value'))} K per kJ "
                f"[{f(g('b/lo'))}, {f(g('b/hi'))}]")
    if n == 6:
        return f"(a) {f(g('a/value'))} K; (b) {f(g('b/value'))} K"
    if n == 7:
        return (f"{g('a/count')} of {g('a/of')} (chance {g('a/chance')}); mixed, unscored: {g('mixed/count')} of "
                f"{g('mixed/of')} (chance {g('mixed/chance')})")
    if n == 8:
        return f"{g('a/count')} of {g('a/of')} (chance {g('a/chance')})"
    if n == 9:
        return f"median {f(g('a/value'), 2)} W/(m2 K) over {g('a/count')} cells; {g('a/none')} cells without a positive time constant"
    if n == 10:
        return (f"ratio 1 median {f(g('a/value'))} ({g('a/count')} of {g('a/of')} tests); ratio 2 median "
                f"{f(g('b/value'))}")
    if n == 11:
        return (f"(a) {g('a/count')} of {g('a/of')}, (b) {g('b/count')} of {g('b/of')}, (c) {g('c/count')} of {g('c/of')} "
                f"modules; by ambient {g('T10/count')}/{g('T10/of')}, {g('T25/count')}/{g('T25/of')}, "
                f"{g('T40/count')}/{g('T40/of')}")
    return ""


def scorecard(d, di):
    rows = []
    for n in range(1, 12):
        v = d[f"P/{n}/verdict"]
        vi = di.get(f"P/{n}/verdict")
        rows.append({"prediction": f"P{n}", "rule": RULES[n][0], "predicted": RULES[n][1], "found": found_text(d, n),
                     "verdict": v, "independent_verdict": vi})
    variants = {}
    for k, v in d.items():
        if k.startswith("Pbeside/") and k.count("/") == 3 and k.endswith("/verdict"):
            _, var, n, _ = k.split("/")
            variants.setdefault(var, {})[f"P{n}"] = {"verdict": v, "found": found_text(d, int(n), f"Pbeside/{var}")}
    out = {"_from": "results/stage8_results.json (P/ and Pbeside/ keys), verification/stage8/ind8_results.json",
           "rules": "predictions_stage8.md and DECISIONS.md D131", "rows": rows,
           "held": sum(1 for r in rows if r["verdict"] == "holds"), "of": len(rows),
           "independent_agrees": all(r["verdict"] == r["independent_verdict"] for r in rows),
           "variants_beside": variants}
    with open(OUT_SCORE, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    with open(OUT_SCORE_MD, "w") as f:
        f.write("| Prediction | Rule | Predicted | Found | Verdict |\n|---|---|---|---|---|\n")
        for r in rows:
            f.write(f"| {r['prediction']} | {r['rule']} | {r['predicted']} | {r['found']} | {r['verdict']} |\n")
        f.write("\nBeside, unscored (SPEC 11.18):\n\n| Variant | Prediction | Found | Verdict |\n|---|---|---|---|\n")
        for var in sorted(variants):
            for p in sorted(variants[var], key=lambda s: int(s[1:])):
                x = variants[var][p]
                f.write(f"| {var} | {p} | {x['found']} | {x['verdict']} |\n")
    return out


# ------------------------------------------------------------------------------------------------ beside and post hoc
def beside(r):
    """What predictions_stage8.md promised beside a verdict, from one code's per-test values."""
    o = {}
    # P1 and P2 beside: the three tests of P1, and the nine NMC tests labelled unaged
    p1 = {T: r.t(lab, "S_mean_K") for T, lab in P1_TESTS.items()}
    o["p1_tests_S_mean"] = {str(T): v for T, v in p1.items()}
    o["p1_tests_U_mean"] = {str(T): r.t(lab, "U_mean_K") for T, lab in P1_TESTS.items()}
    o["p1_tests_U_max"] = {str(T): r.t(lab, "U_max_K") for T, lab in P1_TESTS.items()}
    o["p1_tests_order_holds"] = p1[10] > p1[25] > p1[40] or (p1[10] == max(p1.values()) and p1[40] == min(p1.values()))
    o["p1_tests_factor"] = p1[10] / p1[40]
    nmcu = [x for x in r.tests if chem_of(x) == "NMC" and x.split("_")[2] == "Unaged"]
    mT = {T: mean(r.t(x, "S_mean_K") for x in nmcu if T_of(x) == T) for T in (10, 25, 40)}
    o["nmc_unaged_mean_S_mean"] = {str(T): v for T, v in mT.items()}
    o["nmc_unaged_order_holds"] = mT[10] == max(mT.values()) and mT[40] == min(mT.values())
    o["nmc_unaged_factor"] = mT[10] / mT[40]
    # P3 beside: the two modules within the 3 mOhm tests
    r3 = [x for x in r.tests if R_of(x) == 3]
    o["r3_module_mean_S_mean"] = {m: mean(r.t(x, "S_mean_K") for x in r3 if module_of(x) == m) for m in ("M1", "M2")}
    o["r3_module_n"] = {m: sum(1 for x in r3 if module_of(x) == m) for m in ("M1", "M2")}
    # P6 beside: d over all tests, by chemistry and by ageing (by cells)
    def d_of(x):
        c = [r.c(x, i, "cycle_mean_rise_K") for i in range(1, 5)]
        return (c[1] + c[2]) / 2 - (c[0] + c[3]) / 2
    o["d_all"] = mean(d_of(x) for x in r.tests)
    o["d_by_R"] = {str(R): mean(d_of(x) for x in r.tests if R_of(x) == R) for R in (0, 1, 3)}
    o["d_by_chemistry"] = {c: mean(d_of(x) for x in r.tests if chem_of(x) == c) for c in ("NMC", "NCA", "Mixed")}
    o["d_by_ageing_cells"] = {a: mean(d_of(x) for x in r.tests if aged_by_cells(r, x) == (a == "aged"))
                              for a in ("aged", "unaged")}
    # P7 beside: position 4 the warmest in the single-chemistry tests with no aged cell, by resistance; and in the
    # tests whose only aged cell is in position 4, by resistance
    unaged_single = [x for x in r.tests if chem_of(x) in ("NMC", "NCA") and not aged_by_cells(r, x)]
    one_aged_p4 = [x for x in r.tests if sum(c in AGED_CELLS for c in r.cells(x)) == 1 and r.cells(x)[3] in AGED_CELLS]
    o["pos4_unaged_single"] = {"count": sum(1 for x in unaged_single if r.t(x, "warmest") == 4), "of": len(unaged_single),
                               "by_R": {str(R): [sum(1 for x in unaged_single if R_of(x) == R and r.t(x, "warmest") == 4),
                                                 sum(1 for x in unaged_single if R_of(x) == R)] for R in (0, 1, 3)}}
    o["pos4_aged"] = {"count": sum(1 for x in one_aged_p4 if r.t(x, "warmest") == 4), "of": len(one_aged_p4),
                      "by_R": {str(R): [sum(1 for x in one_aged_p4 if R_of(x) == R and r.t(x, "warmest") == 4),
                                        sum(1 for x in one_aged_p4 if R_of(x) == R)] for R in (0, 1, 3)}}
    return o


def flat(o, p=""):
    if isinstance(o, bool):
        yield p, o
    elif isinstance(o, (int, float)) or o is None:
        yield p, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from flat(v, f"{p}/{k}" if p else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from flat(v, f"{p}[{i}]")


def compare_beside(a, b):
    fa, fb = dict(flat(a)), dict(flat(b))
    bad = []
    for k in sorted(set(fa) | set(fb)):
        x, y = fa.get(k), fb.get(k)
        if isinstance(x, bool) or isinstance(y, bool) or x is None or y is None:
            if x != y:
                bad.append(k)
        elif abs(x - y) > 1e-9 * max(1.0, abs(x), abs(y)):
            bad.append(k)
    return {"compared": len(set(fa) | set(fb)), "differ": bad}


def registered(r, d):
    o = {}
    tests = r.tests
    F = [r.t(x, "F_K") for x in tests]
    S = [r.t(x, "S_mean_K") for x in tests]
    o["F"] = rng(F)
    o["three_F"] = {"min": 3 * min(F), "max": 3 * max(F), "median": 3 * st.median(F)}
    o["S_mean"] = rng(S)
    o["S_max"] = rng([r.t(x, "S_max_K") for x in tests])
    o["U_mean"] = rng([r.t(x, "U_mean_K") for x in tests])
    o["S_over_F"] = rng([r.t(x, "S_mean_K") / r.t(x, "F_K") for x in tests])
    o["scatter"] = rng([r.c(x, i, "scatter_K") for x in tests for i in range(1, 5)])
    o["resolution_step_largest_K"] = max(r.t(x, "resolution_step_K") or 0.0 for x in tests)
    o["tol_K"] = sorted({r.t(x, "tol_K") for x in tests})
    o["settled_spread"] = sum(1 for x in tests if r.t(x, "flag/settled_spread"))
    o["settled_rises"] = sum(1 for x in tests if r.t(x, "flag/settled_rises"))
    o["unsettled_rises_by_T"] = {str(T): sum(1 for x in tests if T_of(x) == T and not r.t(x, "flag/settled_rises"))
                                 for T in (10, 25, 40)}
    o["ambient_change_over_tol"] = sum(1 for x in tests if abs(r.t(x, "ambient_change_K")) > 0.05 + 1e-9)
    o["largest_abs_fitted_change_K"] = max(abs(r.c(x, i, "fitted_change_K")) for x in tests for i in range(1, 5))
    o["p11_tests_settled_rises"] = {str(T): sum(1 for x in P11_TESTS if T_of(x) == T and r.t(x, "flag/settled_rises"))
                                    for T in (10, 25, 40)}
    # currents
    o["currents_usable"] = sum(1 for x in tests if r.t(x, "currents/usable"))
    o["currents_flag_registered"] = sum(1 for x in tests if r.t(x, "currents/flag_registered"))
    o["currents_flag_1pct"] = sum(1 for x in tests if r.t(x, "currents/flag_1pct"))
    o["k"] = rng([r.t(x, "currents/k") for x in tests])
    o["residual_rms_A"] = rng([r.t(x, "currents/residual_rms_A") for x in tests])
    o["tol_registered_A"] = sorted({round(r.t(x, "currents/tol_registered_A"), 6) for x in tests})
    o["tol_1pct_A"] = rng([r.t(x, "currents/tol_1pct_A") for x in tests])
    o["share_spread"] = {k.split("/")[-1]: v for k, v in d.items() if k.startswith("A/share_spread/registered/")}
    o["share_spread_1pct_equal"] = all(abs(d[k] - d[k.replace("/registered/", "/1pct/")]) < 1e-15
                                       for k in d if k.startswith("A/share_spread/registered/"))
    o["share_spread_tests"] = rng([r.t(x, "currents/share_spread_registered") for x in tests])
    o["largest_carrier_by_R"] = {str(R): dict(Counter(str(r.t(x, "currents/largest_carrier_registered"))
                                                       for x in tests if R_of(x) == R)) for R in (0, 1, 3)}
    o["warmest_by_R"] = {str(R): dict(Counter(str(r.t(x, "warmest")) for x in tests if R_of(x) == R)) for R in (0, 1, 3)}
    # the cycle's mean rises (the input of Part C)
    def cyc_spread(x):
        c = [r.c(x, i, "cycle_mean_rise_K") for i in range(1, 5)]
        return max(c) - min(c)
    o["cycle_rise_spread"] = {str(T): rng([cyc_spread(x) for x in tests if T_of(x) == T]) for T in (10, 25, 40)}
    o["cycle_rise_spread_all"] = rng([cyc_spread(x) for x in tests])
    o["cycle_rise_spread_mean_by_T"] = {str(T): mean(cyc_spread(x) for x in tests if T_of(x) == T) for T in (10, 25, 40)}
    o["discharge_rise"] = rng([r.c(x, i, "discharge_mean_rise_K") for x in tests for i in range(1, 5)])
    o["cycle_rise"] = rng([r.c(x, i, "cycle_mean_rise_K") for x in tests for i in range(1, 5)])
    # heats and the module's voltage in the 3 mOhm tests (the brief's sixth warning)
    r3 = [x for x in tests if R_of(x) == 3]
    dv = [r.c(x, i, "heat_Vm_kJ") - r.c(x, i, "heat_kJ") for x in r3 for i in range(1, 5)]
    o["heat_kJ"] = rng([r.c(x, i, "heat_kJ") for x in tests for i in range(1, 5)])
    o["heat_W"] = rng([r.c(x, i, "heat_W") for x in tests for i in range(1, 5)])
    o["r3_heat_Vm_less_ladder_kJ"] = rng(dv)
    o["r3_heat_Vm_less_ladder_by_position_kJ"] = {str(i): rng([r.c(x, i, "heat_Vm_kJ") - r.c(x, i, "heat_kJ") for x in r3])
                                                  for i in range(1, 5)}
    o["r3_heat_ladder_median_kJ"] = median(r.c(x, i, "heat_kJ") for x in r3 for i in range(1, 5))
    o["r3_heat_Vm_median_kJ"] = median(r.c(x, i, "heat_Vm_kJ") for x in r3 for i in range(1, 5))
    o["r3_largest_heat_changes_with_Vm"] = sum(
        1 for x in r3 if argmax_or_none([r.c(x, i, "heat_kJ") for i in range(1, 5)])
        != argmax_or_none([r.c(x, i, "heat_Vm_kJ") for i in range(1, 5)]))
    o["r3_tests"] = len(r3)
    o["heat_contact_less_ladder_kJ"] = rng([r.c(x, i, "heat_contact_kJ") - r.c(x, i, "heat_kJ")
                                            for x in tests for i in range(1, 5)])
    o["heat_full_less_ladder_kJ"] = rng([r.c(x, i, "heat_full_kJ") - r.c(x, i, "heat_kJ")
                                         for x in tests for i in range(1, 5)])
    # Part B
    nmc = [x for x in tests if chem_of(x) == "NMC"]
    lg = [(x, i) for x in nmc for i in range(1, 5)]
    o["h"] = rng([r.c(x, i, "h_W_m2K") for x, i in lg])
    o["h_none"] = sum(1 for x, i in lg if r.c(x, i, "h_W_m2K") is None)
    o["h_none_tests"] = sorted({x for x, i in lg if r.c(x, i, "h_W_m2K") is None})
    o["h_by_T"] = {str(T): rng([r.c(x, i, "h_W_m2K") for x, i in lg if T_of(x) == T]) for T in (10, 25, 40)}
    o["h_free"] = rng([r.c(x, i, "h_free_W_m2K") for x, i in lg])
    o["h_600"] = rng([r.c(x, i, "h_600_W_m2K") for x, i in lg])
    o["fits_disagree"] = sum(1 for x, i in lg if r.c(x, i, "fits_disagree"))
    o["fits_with_h"] = sum(1 for x, i in lg if r.c(x, i, "h_W_m2K") is not None)
    o["tau"] = rng([r.c(x, i, "tau_s") for x, i in lg])
    o["inside_dT"] = rng([r.c(x, i, "inside_dT_K") for x, i in lg])
    o["mean_less_tc"] = rng([r.c(x, i, "mean_less_tc_K") for x, i in lg])
    for key in ("ratio1", "ratio2", "ratio1_free", "ratio2_free", "ratio1_600", "ratio2_600"):
        o[key] = rng([r.t(x, f"partB/{key}") for x in nmc])
    o["ratio1_below_1"] = sum(1 for x in nmc if r.t(x, "partB/ratio1") is not None and r.t(x, "partB/ratio1") < 1)
    o["ratio1_by_R"] = {str(R): median(r.t(x, "partB/ratio1") for x in nmc if R_of(x) == R) for R in (0, 1, 3)}
    o["B"] = {k[2:]: v for k, v in d.items() if k.startswith("B/")}
    o["B"]["check_h_median_rel_pct"] = 100 * (d["B/check_h_median/dT_K"] / d["B/stage7_dT_K"] - 1)
    o["B"]["check_h_25C_rel_pct"] = 100 * (d["B/check_h_25C/dT_K"] / d["B/stage7_dT_K"] - 1)
    # whose heat, the factorial
    o["whose_heat"] = {k.split("/")[-1]: v for k, v in d.items() if k.startswith("A/whose_heat/")}
    o["rank_by_R"] = {str(R): median(r.t(x, "rank_rise_heat") for x in tests if R_of(x) == R) for R in (0, 1, 3)}
    o["largest_heat_is_warmest_by_R"] = {str(R): sum(1 for x in tests if R_of(x) == R
                                                     and r.t(x, "largest_heat") == r.t(x, "warmest")) for R in (0, 1, 3)}
    o["largest_share_is_warmest_by_R"] = {str(R): sum(1 for x in tests if R_of(x) == R and
                                                      r.t(x, "currents/largest_carrier_registered") == r.t(x, "warmest"))
                                          for R in (0, 1, 3)}
    eff = {}
    for k, v in d.items():
        if k.startswith("A/effect/"):
            _, _, resp, reading, sset, name, field = k.split("/")
            eff.setdefault(resp, {}).setdefault(reading, {}).setdefault(sset, {}).setdefault(name, {})[field] = v
    o["effects"] = eff
    o["level_mean"] = {k.split("/")[-1]: v for k, v in d.items() if k.startswith("A/level_mean/S_mean/")}
    # Part C
    pc = {}
    for x in tests:
        band = "cold" if T_of(x) == 10 else "warm"
        j = MEDIAN_LEVER[band]
        g = lambda key, jj=j: r.t(x, f"partC/{jj}/{key}")
        levers = COLD if band == "cold" else WARM
        pc[x] = {"band": band, "lever": j,
                 "share_pct": 100 * g("share_analytic"), "share_simulated_pct": 100 * g("share_simulated"),
                 "median_without_pct": 100 * g("median_gap_without"), "median_with_pct": 100 * g("median_gap_with"),
                 "median_rise_points": g("median_gap_diff_points"), "p95_rise_points": g("p95_gap_diff_points"),
                 "pairs": g("pairs_needed"), "modules": g("modules_needed"),
                 "band_largest_share_pct": 100 * max(r.t(x, f"partC/{k}/share_analytic") for k in levers),
                 "band_fewest_pairs": min(r.t(x, f"partC/{k}/pairs_needed") for k in levers
                                          if r.t(x, f"partC/{k}/pairs_needed") is not None),
                 "band_over_5pct": sum(1 for k in levers if r.t(x, f"partC/{k}/share_analytic") > 0.05)}
        if band == "cold":
            pc[x]["largest_cold_lever"] = {"share_pct": 100 * r.t(x, f"partC/{LARGEST_COLD}/share_analytic"),
                                           "median_rise_points": r.t(x, f"partC/{LARGEST_COLD}/median_gap_diff_points"),
                                           "pairs": r.t(x, f"partC/{LARGEST_COLD}/pairs_needed")}
    o["partC_p11"] = {x: pc[x] for x in P11_TESTS}
    o["partC_all"] = {"share_pct": rng([pc[x]["share_pct"] for x in tests]),
                      "median_rise_points": rng([pc[x]["median_rise_points"] for x in tests]),
                      "pairs": rng([pc[x]["pairs"] for x in tests]),
                      "median_without_pct": rng([pc[x]["median_without_pct"] for x in tests]),
                      "over_5pct": [x for x in tests if pc[x]["share_pct"] > 5],
                      "pairs_at_most_1000": [x for x in tests if pc[x]["pairs"] is not None and pc[x]["pairs"] <= 1000]}
    o["partC_p11_ranges"] = {T: {k: rng([pc[x][k] for x in P11_TESTS if T_of(x) == int(T)])
                                 for k in ("share_pct", "median_rise_points", "pairs", "modules")}
                             for T in ("10", "25", "40")}
    o["partC_median6"] = {k.split("/")[2]: {} for k in d if k.startswith("C/median6/")}
    for k, v in d.items():
        if k.startswith("C/median6/"):
            o["partC_median6"][k.split("/")[2]][k.split("/")[3]] = v
    for k in o["partC_median6"]:
        o["partC_median6"][k]["share_pct"] = 100 * o["partC_median6"][k]["share_analytic"]
    return o


def posthoc(r, raw_rows):
    """Readings made after the outcomes were open (D134). Each is labelled post hoc where quoted."""
    o = {}
    tests = r.tests
    # the analysis paper's measure, which of its two forms reproduces what the paper prints (D118 (11))
    for k in ("eq7_printed_K", "eq7_drawn_K", "eq7_printed_uncorrected_K", "eq7_drawn_uncorrected_K"):
        o[k] = {"all": mean(r.t(x, k) for x in tests),
                "R": {str(R): mean(r.t(x, k) for x in tests if R_of(x) == R) for R in (0, 1, 3)},
                "T": {str(T): mean(r.t(x, k) for x in tests if T_of(x) == T) for T in (10, 25, 40)}}
    # the floor against the thermocouples' scatter at rest
    exp_range = [D2_FOUR * mean(r.c(x, i, "scatter_K") for i in range(1, 5)) for x in tests]
    o["floor_over_scatter_range"] = rng([r.t(x, "F_K") / e for x, e in zip(tests, exp_range)])
    o["scatter_expected_range_K"] = rng(exp_range)
    # the time the branch currents take to settle after the discharge (D118 (10), last sentence)
    o["settle_s"] = rng([r.c(x, i, "settle_s") for x in tests for i in range(1, 5)])
    o["settle_over_1200"] = sum(1 for x in tests for i in range(1, 5) if (r.c(x, i, "settle_s") or 0) > 1200)
    # cells whose charge passed beyond their own C/20 curve (SPEC 5.3), and heats below zero
    held = [(x, i) for x in tests for i in range(1, 5) if (r.c(x, i, "held_rows") or 0) > 0]
    neg = [(x, i) for x in tests for i in range(1, 5) if r.c(x, i, "heat_kJ") is not None and r.c(x, i, "heat_kJ") < 0]
    o["held_cells"] = len(held)
    o["held_tests"] = len({x for x, _ in held})
    o["held_rows_largest"] = max(r.c(x, i, "held_rows") for x, i in held) if held else 0
    o["negative_heat_cells"] = len(neg)
    o["negative_heat_tests"] = sorted({x for x, _ in neg})
    o["negative_heat_all_held"] = all((r.c(x, i, "held_rows") or 0) > 0 for x, i in neg)
    o["heat_median_held_kJ"] = median(r.c(x, i, "heat_kJ") for x, i in held)
    o["heat_median_not_held_kJ"] = median(r.c(x, i, "heat_kJ") for x in tests for i in range(1, 5)
                                          if (r.c(x, i, "held_rows") or 0) == 0)
    o["h_none_tests_with_negative_heat"] = sorted({x for x in tests if chem_of(x) == "NMC"
                                                   and any(r.c(x, i, "h_W_m2K") is None for i in range(1, 5))}
                                                  & {x for x, _ in neg})
    clean = [x for x in tests if not any((r.c(x, i, "held_rows") or 0) > 0 for i in range(1, 5))]
    o["p5a_without_held_tests"] = {"count": sum(1 for x in clean if r.t(x, "largest_heat") == r.t(x, "warmest")),
                                   "of": len(clean)}
    import a0_working as W
    o["p5a_without_held_tests"]["chance"] = W.chance_count(len(clean), 0.25, 0.05)
    # whose heat on those tests, by the frozen function (D134)
    import s8_analysis as A
    T = {x: {"cells": [{"cycle_mean_rise_K": r.c(x, i, "cycle_mean_rise_K"), "heat_kJ": r.c(x, i, "heat_kJ")}
                       for i in range(1, 5)]} for x in clean}
    wh = A.whose_heat(T, clean)
    o["whose_heat_without_held_tests"] = {k: wh[k] for k in ("tests", "median_rank", "b_own", "b_own_lo", "b_own_hi",
                                                            "b2_own", "b2_neighbours", "b2_neighbours_lo",
                                                            "b2_neighbours_hi")}
    # the raw Hall voltages against the processed currents (D126 (7); it scores nothing)
    by = {}
    for x in raw_rows:
        by.setdefault((x["label"], x["cell"], x["form"]), []).append((float(x["rms_A"]), x["channel"], x["sign"]))
    for form in ("line", "ratio"):
        keys = [k for k in by if k[2] == form]
        own = [[y for y in by[k] if y[1] == k[1] and y[2] == "1"][0][0] for k in keys]
        o[f"raw_{form}"] = {"own_channel_rms_A": rng(own),
                            "own_channel_best": sum(1 for k in keys if min(by[k])[1] == k[1]), "of": len(keys)}
    return o


def main():
    d = load(MAIN)
    di = load(IND)
    r, ri = Res(d), Res(di)
    if r.tests != ri.tests or len(r.tests) != 54:
        raise SystemExit("STOP: the two codes' tests differ or are not 54")
    rows = tests_table(r)
    sc = scorecard(d, di)
    with open(RAW) as f:
        raw_rows = list(csv.DictReader(f))
    bm, bi = beside(r), beside(ri)
    cmp = compare_beside(bm, bi)
    if cmp["differ"]:
        raise SystemExit(f"STOP: the beside numbers differ between the two codes: {cmp['differ']}")
    ph = posthoc(r, raw_rows)
    s7 = load(S7)["partC"]
    out = {"_from": "results/stage8_results.json; beside also from verification/stage8/ind8_results.json; "
                    "results/stage8_laptop/main/raw_check.csv; results/stage7_paper_numbers.json",
           "registered": registered(r, d), "beside": bm, "beside_check": cmp, "posthoc": ph,
           "scorecard": {"held": sc["held"], "of": sc["of"], "independent_agrees": sc["independent_agrees"]},
           "stage7_at_0471": {"warm_share_pct": s7["warm_median"]["share_pct"],
                              "warm_rise_points": s7["warm_median"]["median_rise_points"],
                              "warm_pairs": s7["warm_median"]["pairs"],
                              "cold_share_pct": s7["cold_median"]["share_pct"],
                              "cold_rise_points": s7["cold_median"]["median_rise_points"],
                              "cold_pairs": s7["cold_median"]["pairs"],
                              "median_without_pct": s7["warm_median"]["median_without_pct"],
                              "offsets_sd_K": math.sqrt(sum(x * x for x in s7["offsets_K"]) / 4)},
           "tests_rows": len(rows)}
    with open(OUT_SUM, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(f"wrote results/stage8_tests.csv ({len(rows)} tests), results/stage8_scorecard.json and .md "
          f"({sc['held']} of {sc['of']} hold; independent verdicts agree: {sc['independent_agrees']}), "
          f"results/stage8_summary.json (beside numbers compared: {cmp['compared']}, differ: {len(cmp['differ'])})")


if __name__ == "__main__":
    main()
