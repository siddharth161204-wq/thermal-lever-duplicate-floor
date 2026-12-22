"""Stage 9: the shared definitions (src/stage9/s9_core.py) and the forecast's arithmetic, against Stage 8's archived
numbers and against answers known in advance.    Usage: python3 -I tests/stage9_core_test.py"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src", "stage9"))
import s9_core as K                                        # noqa: E402
import a0_forecast9 as FC                                  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print("%s  %s %s" % ("ok  " if ok else "FAIL", name, detail))
    if not ok:
        FAILS.append(name)


def main():
    R8 = json.load(open(os.path.join(ROOT, "results", "stage8_results.json")))
    tests, cells = K.stage8_tables()
    S = K.levers()
    fl = K.floors()
    # 1. the share and v_T are Stage 8's, for every test and every lever it has
    worst = n = 0
    for l in tests:
        v = K.v_pop([float(c["cycle_mean_rise_K"]) for c in cells[l]])
        worst = max(worst, abs(v / R8["t/%s/partC/v_T_K2" % l] - 1))
        for j in S:
            key = "t/%s/partC/%d/share_analytic" % (l, j)
            if key in R8:
                n += 1
                worst = max(worst, abs(K.share(S[j], v) / R8[key] - 1))
    check("the share equals Stage 8's at %d tests and levers" % n, n > 1000 and worst < 1e-12, "%.1e" % worst)
    # 2. the gap and the pairs with Stage 8's seeds are Stage 8's
    l = "M1_NMC_Unaged_R3_T10"
    tn = int(tests[l]["number"])
    r = K.gap_and_pairs(([float(c["cycle_mean_rise_K"]) for c in cells[l]], S[12], fl["point"], 100_000, 1_000_000,
                         [20261217, 10000 + 100 * tn + 12], [20261217, 20000 + 100 * tn + 12]))
    same = all(abs(r[k] - R8["t/%s/partC/12/%s" % (l, k)]) <= 1e-9 * abs(r[k]) for k in
               ("share_simulated", "median_gap_without", "median_gap_with", "median_gap_diff_points", "delta", "sd_pair",
                "pairs_needed"))
    check("the registered design with Stage 8's seeds gives Stage 8's numbers", same, str(r["pairs_needed"]))
    # 3. the resolution: coverage of the interval, and how often equal cells are called resolved
    rng = np.random.default_rng([K.SEED, 901])
    for name, u in (("equal errors", np.full(4, 0.1)), ("unequal errors", 0.1 * np.sqrt([0.5, 1.5, 0.4, 1.6]))):
        for t in (np.zeros(4), np.array([-.1, 0, 0, .1]), np.array([-.3, -.1, .1, .3])):
            sd_t = float(np.std(t))
            x = t + u * rng.standard_normal((200_000, 4))
            sd = x.std(axis=1)
            q = K.Q_BALL * 0.1
            cover = float(np.mean((np.maximum(0, sd - q) <= sd_t + 1e-15) & (sd_t <= sd + q)))
            ok = cover >= 0.948 if name == "equal errors" else cover >= 0.94
            check("interval, %s, true sd %.3f K" % (name, sd_t), ok, "covers %.4f" % cover)
    x = K.resolution(0.01, 0.05)
    check("resolution's arithmetic", x["resolved"] and abs(math.sqrt(x["v_lo_K2"]) - (0.1 - K.Q_BALL * 0.05)) < 1e-15
          and abs(x["v_less_noise_K2"] - (0.01 - 0.75 * 0.0025)) < 1e-15 and not K.resolution(0.01, 0.08)["resolved"])
    # 4. the within-module design: the smallest N, and the simulated power under normal noise is the formula's
    v = 0.04
    N = K.within_n(3.58, v)
    check("N is the smallest with power 0.80", K.within_power(N, 3.58, v) >= 0.8 > K.within_power(N - 1, 3.58, v), str(N))
    Nz = 1.959963984540054 + 0.8416212335729143
    big = K.within_n(1.3, 0.0007)
    lim = Nz ** 2 * (K.SD_E ** 2 / 2) / (4 * 0.013 ** 2 * 0.0007)
    check("N at large N is the normal limit", abs(big / lim - 1) < 0.002, "%d against %.1f" % (big, lim))
    keep = K.cell_noise
    K.cell_noise = lambda Z, S_, f: f["sd_e"] / math.sqrt(2.0) * Z
    t = np.array([-.3, -.1, .05, .35])
    s, ok = 3.58, True
    N = K.within_n(s, float(np.var(t)))
    rej, done, sl = K.within_sim((s, t, N, fl["point"], 20_000, [K.SEED, 902]))
    p, want = rej / done, K.within_power(N, s, float(np.var(t)))
    check("simulated power, normal noise", abs(p - want) < 4 * math.sqrt(want * (1 - want) / done), "N %d: %.4f against %.4f" % (N, p, want))
    check("the slope is recovered without bias", abs(sl / done / (s / 100) - 1) < 0.02, "%.5f" % (100 * sl / done))
    rej, done, _ = K.within_sim((0.0, t, 8, fl["point"], 20_000, [K.SEED, 903]))
    check("a lever of zero is found at the test's level", abs(rej / done - 0.05) < 4 * math.sqrt(0.0475 / done), "%.4f" % (rej / done))
    K.cell_noise = keep
    # 5. the floors' shapes keep D61's sigma and give the sd asked
    check("each floor's shape has its sd", all(abs(math.exp(f["mu"] + f["sigma"] ** 2) / f["sd_e"] - 1) < 1e-12 for f in fl.values()))
    # 6. the forecast: anchored readings return the cycle seen; a made-up module that follows the model is returned
    steps = {1: (0, 3600, 0.0), 2: (3601, 10000, 6.4667), 3: (10001, 13000, 3.2), 4: (13001, 14800, 0.0),
             5: (14801, 19400, 14.55), 6: (19401, 22100, 0.0), 7: (22101, 31000, 6.4667), 8: (31001, 34000, 3.2)}
    f = FC.factors(steps, 649.0)
    P = FC.predict(f, 0.3)
    check("anchored and flat return the cycle's standard deviation", all(abs(P[k]["cycle"] - 0.3) < 1e-12 for k in ("anchored", "flat")))
    ratio = (f["cycle"][0] + 1.7 * f["cycle"][1]) / (f["discharge"][0] + 1.7 * f["discharge"][1])
    Q = FC.predict(f, ratio)["anchored"]
    want = (f["loaded"][0] + 1.7 * f["loaded"][1]) / (f["discharge"][0] + 1.7 * f["discharge"][1])
    check("a planted charge factor is found", abs(Q["_x"] - 1.7) < 1e-9 and abs(Q["loaded"] - want) < 1e-12)
    check("the discharge's factor is one", all(abs(P[k]["discharge"] - 1) < 1e-12 for k in ("heat", "anchored", "flat")))
    # 7. the seeds differ
    import a0_design as D
    allseeds = {tuple(D.seed(k, w, c, fn, tn, j)) for k in (1, 2, 3) for w in D.WINDOW_NO for c in (True, False)
                for fn in D.FLOOR_NO for tn in range(1, 55) for j in range(40)}
    check("no two cases share a seed", len(allseeds) == 3 * 8 * 2 * 4 * 54 * 40)
    print("FAILED: %s" % FAILS if FAILS else "ALL CHECKS PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
