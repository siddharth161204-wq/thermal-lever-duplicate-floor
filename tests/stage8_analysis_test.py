"""Stage 8: the study's workspace part (src/stage8/s8_analysis.py), checked on the made-up archive.

Usage: python3 -I tests/stage8_analysis_test.py LAPTOP_DIR RESULTS.json TRUTH.json
LAPTOP_DIR is the laptop part's output on the made-up archive, RESULTS.json the workspace part's results on it (with
Part B), TRUTH.json the archive's planted answers. Checks, each by a route of its own:
  - the factorial recovers the planted effects of S_target exactly with 28 degrees of freedom;
  - Spearman's rank correlation with ties against hand-made cases;
  - the rise per kJ recovers a planted slope exactly, with and without the neighbours' heat;
  - the scorecard's counts recounted from laptop.json by plain loops (P4, P5 (a), P6, P7, P8, P9);
  - Part C: one test and lever recomputed from Stage 7's functions by hand, and the results file equal to it;
  - Part B: each solved cell's inside difference equals Stage 1's solve at its heat, h and ambient.
Ends with ALL CHECKS PASSED or the failures.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (os.path.join(ROOT, "src", "stage8"), os.path.join(ROOT, "src"), os.path.join(ROOT, "src", "stage4"),
          os.path.join(ROOT, "src", "stage5"), os.path.join(ROOT, "src", "stage7")):
    sys.path.insert(0, p)
import s8_analysis as A             # noqa: E402

FAILS, N = [], [0]


def check(name, ok, detail=""):
    N[0] += 1
    if not ok:
        FAILS.append("%s %s" % (name, detail))


def close(a, b, rel=1e-9, ab=1e-12):
    return a is not None and b is not None and abs(a - b) <= max(ab, rel * max(abs(a), abs(b)))


def main(lap, res_path, truth_path):
    L = json.load(open(os.path.join(lap, "laptop.json")))["tests"]
    R = json.load(open(res_path))
    tr = json.load(open(truth_path))
    labels = sorted(L)
    # factorial
    units = [{"T": L[x]["T_C"], "R": L[x]["R_mohm"], "C": L[x]["chemistry"], "A": L[x]["ageing"]} for x in labels]
    eff = A.factorial(units, [tr["tests"][x]["S_target"] for x in labels])
    want = tr["planted"]["S_target_effects"]
    for k, v in want.items():
        kk = "aged_unaged" if k.startswith("aged") else k
        check("factorial " + kk, close(eff[kk]["estimate"], v, 1e-9, 1e-12) and eff[kk]["df"] == 28, str(eff[kk]))
    # Spearman
    check("spearman perfect", close(A.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0))
    check("spearman reversed", close(A.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0))
    check("spearman ties", close(A.spearman([1, 1, 2, 3], [1, 2, 3, 4]), 0.9486832980505138), str(A.spearman([1, 1, 2, 3], [1, 2, 3, 4])))
    check("spearman no spread", A.spearman([1, 1, 1, 1], [1, 2, 3, 4]) is None)
    # whose heat on a planted slope
    rng = np.random.default_rng(5)
    T = {}
    for k in range(12):
        E = rng.random(4)
        c = 0.5 * E + np.array([0.0, 0.1, 0.2, -0.05]) + 0.3 * k
        nb = np.array([E[1], E[0] + E[2], E[1] + E[3], E[2]])
        c2 = c + 0.2 * nb
        T["x%02d" % k] = {"cells": [{"heat_kJ": float(E[i]), "cycle_mean_rise_K": float(c2[i])} for i in range(4)]}
    wh = A.whose_heat(T, sorted(T))
    check("b2_own planted", close(wh["b2_own"], 0.5, 1e-9), str(wh["b2_own"]))
    check("b2_neighbours planted", close(wh["b2_neighbours"], 0.2, 1e-9), str(wh["b2_neighbours"]))
    for k in range(12):
        x = "x%02d" % k
        for i in range(4):
            T[x]["cells"][i]["cycle_mean_rise_K"] -= 0.2 * (sum(T[x]["cells"][m]["heat_kJ"] for m in (i - 1, i + 1) if 0 <= m < 4))
    wh = A.whose_heat(T, sorted(T))
    check("b_own planted", close(wh["b_own"], 0.5, 1e-9), str(wh["b_own"]))
    # scorecard recounted
    S = {x: L[x]["S_mean_K"] for x in labels}
    cnt4 = sum(1 for x in labels if L[x]["S_mean_K"] > 3 * L[x]["F_K"])
    check("P4 count", R["P/4/a/count"] == cnt4, str((R["P/4/a/count"], cnt4)))
    heat_tests = [x for x in labels if L[x]["currents"]["usable"] and not L[x]["currents"]["flag_registered"]]
    cnt5 = sum(1 for x in heat_tests if L[x]["largest_heat"] is not None and L[x]["largest_heat"] == L[x]["warmest"])
    check("P5 count", R["P/5/a/count"] == cnt5 and R["P/5/a/of"] == len(heat_tests), str((R["P/5/a/count"], cnt5)))
    d = {x: (L[x]["cells"][1]["cycle_mean_rise_K"] + L[x]["cells"][2]["cycle_mean_rise_K"]) / 2 -
            (L[x]["cells"][0]["cycle_mean_rise_K"] + L[x]["cells"][3]["cycle_mean_rise_K"]) / 2 for x in labels}
    check("P6 a", close(R["P/6/a/value"], float(np.mean([d[x] for x in labels if L[x]["R_mohm"] == 0]))))
    check("P6 b", close(R["P/6/b/value"], float(np.mean([d[x] for x in labels if L[x]["R_mohm"] == 3]))))
    s7 = []
    for x in labels:
        aged = [i for i in range(4) if L[x]["cells"][i]["cell"] in ("Y1", "GS3")]
        if aged == [3]:
            s7.append(x)
    check("P7 of 19", R["P/7/a/of"] == 19 == len(s7), str(R["P/7/a/of"]))
    check("P7 count", R["P/7/a/count"] == sum(1 for x in s7 if L[x]["warmest"] == 4))
    check("P7 beside of 18", R["Pbeside/test32_unaged/7/a/of"] == 18)
    us = [x for x in labels if L[x]["currents"]["usable"]]
    cnt8 = sum(1 for x in us if L[x]["currents"]["largest_carrier_registered"] == L[x]["warmest"]
               and L[x]["warmest"] is not None)
    check("P8 count", R["P/8/a/count"] == cnt8 and R["P/8/a/of"] == len(us))
    hs = []
    for x in labels:
        if L[x]["chemistry"] != "NMC":
            continue
        for c in L[x]["cells"]:
            if c["cell"].startswith("P") or c["cell"] == "Y1":
                if c["tau_s"] is not None:
                    hs.append(R["meta/C_J_per_K"] / (c["tau_s"] * R["meta/A_outer_m2"]))
    check("P9 median", close(R["P/9/a/value"], float(np.median(hs))))
    check("chance counts", A.chance_count(54, 0.25) == 20 and A.chance_count(19, 0.25) == 9)
    # Part C by hand for one test and lever
    import s7_partC as S7
    import s5_inputs as S5
    import experiment as EX4
    floors = S5.noise()
    x = "M1_NMC_Unaged_R0_T25"
    tn = L[x]["number"]
    c = np.array([cc["cycle_mean_rise_K"] for cc in L[x]["cells"]])
    o = c - c.mean()
    lev = A.levers()
    n_gap, n_pairs = R["meta/n_gap_modules"], R["meta/n_pair_modules"]
    for j in (5, 0):
        s = lev[j]
        Z, Sg = S7.draws([20261217, 10000 + 100 * tn + j], n_gap)
        e = S7.noise_from(Z, Sg, "Geslin", floors)
        G0, G1 = S7.gap(e), S7.gap(-(s / 100.0) * o + e)
        check("partC median diff j%d" % j, close(R["t/%s/partC/%d/median_gap_diff_points" % (x, j)],
                                                 100 * (float(np.median(G1)) - float(np.median(G0)))))
        check("partC share j%d" % j, close(R["t/%s/partC/%d/share_analytic" % (x, j)],
                                           S7.share_analytic(s, float(np.var(o)), floors["Geslin"]["sd_e"])))
        if j == 5:
            Z, Sg = S7.draws([20261217, 20000 + 100 * tn + j], n_pairs)
            e = S7.noise_from(Z, Sg, "Geslin", floors)
            G0, G1 = S7.gap(e), S7.gap(-(s / 100.0) * o + e)
            delta = float(np.mean(G1 - G0))
            sd = math.sqrt(float(G1.var(ddof=1)) + float(G0.var(ddof=1)))
            check("partC delta", close(R["t/%s/partC/5/delta" % x], delta))
            check("partC pairs", R["t/%s/partC/5/pairs_needed" % x] == EX4.n_required(delta, sd))
        else:
            check("partC no pairs outside the band", ("t/%s/partC/0/delta" % x) not in R)
    # modules 2 n, and the median of the six tests at each ambient and resistance (predictions item 5, SPEC 11.24)
    for x in labels:
        for j in range(40):
            pk = "t/%s/partC/%d/pairs_needed" % (x, j)
            if pk in R:
                check("modules " + pk, R["t/%s/partC/%d/modules_needed" % (x, j)] ==
                      (None if R[pk] is None else 2 * R[pk]))
    for Tc in (10, 25, 40):
        jm = 12 if Tc == 10 else 5
        for r in (0, 1, 3):
            six = [x for x in labels if L[x]["T_C"] == Tc and L[x]["R_mohm"] == r]
            check("six tests T%d R%d" % (Tc, r), len(six) == 6)
            for k in ("share_analytic", "median_gap_diff_points", "pairs_needed"):
                v = [R["t/%s/partC/%d/%s" % (x, jm, k)] for x in six]
                v = sorted(v, key=lambda u: (u is None, u if u is not None else 0.0))
                want = None if v[2] is None or v[3] is None else (v[2] + v[3]) / 2.0
                got = R.get("C/median6/T%d_R%d/%s" % (Tc, r, k), "missing")
                check("median6 T%d R%d %s" % (Tc, r, k), (got is None and want is None) or close(got, want),
                      str((got, want)))
    # Part B against Stage 1's solve
    import resolved_cell_steady as RC
    cell = RC.SteadyCell(1.0)
    done = 0
    for x in labels:
        if L[x]["chemistry"] != "NMC" or done >= 3:
            continue
        k = "t/%s/c/1/inside_dT_K" % x
        if R.get(k) is None:
            continue
        cc = L[x]["cells"][0]
        h = R["t/%s/c/1/h_W_m2K" % x]
        ref = cell.solve(cc["heat_W"], h, T_amb=L[x]["ambient_discharge_mean_C"] + 273.15)["dT_cell_K"]
        check("partB " + x, close(R[k], ref, 1e-9, 1e-11), str((R[k], ref)))
        done += 1
    check("partB solved some", done > 0)
    # the two ratios recomputed from the per-cell keys (SPEC 5.3)
    nr = 0
    for x in labels:
        r1 = R.get("t/%s/partB/ratio1" % x)
        if r1 is None:
            continue
        D = [R["t/%s/c/%d/inside_dT_K" % (x, i)] for i in range(1, 5)]
        m = [R["t/%s/c/%d/mean_less_tc_K" % (x, i)] for i in range(1, 5)]
        d = [L[x]["cells"][i]["discharge_mean_rise_K"] for i in range(4)]
        check("ratio1 " + x, close(r1, sum(D) / 4 / L[x]["S_mean_K"]), str(r1))
        e = [d[i] + m[i] for i in range(4)]
        check("ratio2 " + x, close(R["t/%s/partB/ratio2" % x], (max(e) - min(e)) / (max(d) - min(d))))
        nr += 1
    check("ratios recomputed", nr > 0)
    print("%d checks, %d failed" % (N[0], len(FAILS)))
    for f in FAILS:
        print("FAIL", f)
    print("ALL CHECKS PASSED" if not FAILS else "FAILURES")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
