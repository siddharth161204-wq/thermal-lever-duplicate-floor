"""Check src/stage8/a0_power.py: the factorial's degrees of freedom, the noncentral t by quadrature, and the test.

1. The 3 x 3 x 3 x 2 factorial run once: 7 degrees of freedom of main effects, 18 of two-factor interactions, 20 of
   three-factor and 8 of four-factor ones; the noise pooled from the last two has 28.
2. The noncentral t computed here by quadrature gives the numbers Stages 5 and 7 archived from scipy
   (results/stage7_a0_power.json): the noncentrality needed at 2 and 3 degrees of freedom and in the normal limit.
3. The two-sided 97.5th percentile of t with 28 degrees of freedom is 2.048407 (tables).
4. A made-up factorial with a known ambient effect, known interactions of two factors and no noise: the fit
   returns the effect exactly and a zero noise.
5. Simulated: with normal noise and an effect of the detectable size, the test rejects in 80 % of 4,000 made-up
   factorials, within three standard deviations of that count; with no effect, in 5 %.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "stage8"))
import a0_power as PW               # noqa: E402

ok = True


def check(name, good, detail=""):
    global ok
    ok &= bool(good)
    print("%-5s %s %s" % ("ok" if good else "FAIL", name, detail))


df = PW.term_df(PW.LEVELS)
check("1 degrees of freedom by order", df == {1: 7, 2: 18, 3: 20, 4: 8}, str(df))
check("1 noise from three- and four-factor interactions: 28", PW.noise_df(PW.LEVELS) == 28)
check("1 the LG M50T tests alone (3 x 3 x 2): 4", PW.noise_df((3, 3, 2)) == 4)
arch = json.load(open(os.path.join(HERE, "..", "results", "stage7_a0_power.json")))["designs"]["nc_needed"]
for k, dfree in (("t_df2", 2), ("t_df3", 3)):
    got = PW.nc_needed(dfree)
    check("2 noncentrality needed at %d degrees of freedom as archived" % dfree, abs(got - arch[k]) < 2e-6, "%.9f against %.9f" % (got, arch[k]))
got = PW.nc_needed(10 ** 7)
check("2 the normal limit", abs(got - arch["normal"]) < 2e-5, "%.7f against %.7f" % (got, arch["normal"]))
check("3 t(0.975; 28)", abs(PW.t_crit(28) - 2.048407) < 2e-6, "%.7f" % PW.t_crit(28))
check("3 power at zero effect is the level", abs(PW.power(0.0, 28) - 0.05) < 1e-7)

design = PW.full_design(PW.LEVELS)
rng = np.random.default_rng(20261212)
y = np.zeros(len(design))
ab = rng.normal(size=(3, 3))
for i, row in enumerate(design):
    y[i] = 2.0 + [0.0, 0.3, 1.1][row[0]] + ab[row[0], row[1]] - ab[row[0]].mean() - ab[:, row[1]].mean() + ab.mean() + 0.2 * row[3]
r = PW.contrast_test(y, design, PW.LEVELS, 0, 0, 2)
check("4 known effect returned, zero noise", abs(r["difference"] - 1.1) < 1e-12 and r["noise_sd"] < 1e-12 and r["df"] == 28,
      "%.12f, %.2e" % (r["difference"], r["noise_sd"]))
r = PW.contrast_test(y, design, PW.LEVELS, 3, 0, 1)
check("4 the two-level factor's effect", abs(r["difference"] - 0.2) < 1e-12)

# ---- the factorial fitted by least squares, balanced and with one test moved between the ageing levels
ls = PW.ls_contrast(y, design, PW.LEVELS, 0, 0, 2)
r0 = PW.contrast_test(y, design, PW.LEVELS, 0, 0, 2)
check("6 least squares on the balanced design gives the level means' difference and its standard error",
      abs(ls["difference"] - r0["difference"]) < 1e-12 and ls["df"] == 28 and abs(ls["se_over_sd"] - math.sqrt(2.0 / 18)) < 1e-12,
      "%.6f" % ls["se_over_sd"])
check("6 detectable effect by least squares equals the balanced one",
      abs(PW.detectable_ls(design, PW.LEVELS, 3, 0, 1) - PW.detectable(27, 28)) < 1e-9)
moved = PW.design_with_test_moved(design, (1, 1, 0, 0), (1, 1, 0, 1))
check("6 one test moved: 54 tests, 26 unaged and 28 aged", len(moved) == 54 and sum(r[3] for r in moved) == 28)
y2 = np.array([2.0 + [0.0, 0.3, 1.1][r[0]] + ab[r[0], r[1]] + 0.2 * r[3] + 0.05 * r[2] * r[3] for r in moved])
ls2 = PW.ls_contrast(y2, moved, PW.LEVELS, 3, 0, 1)
check("6 one test moved: the ageing effect is returned exactly, the noise keeps 28 degrees of freedom",
      abs(ls2["difference"] - 0.25) < 1e-10 and ls2["df"] == 28 and ls2["noise_sd"] < 1e-10, "%.12f df %d" % (ls2["difference"], ls2["df"]))
d2 = PW.detectable_ls(moved, PW.LEVELS, 3, 0, 1)
check("6 one test moved: the detectable ageing effect is a little larger than balanced", PW.detectable(27, 28) < d2 < 1.2 * PW.detectable(27, 28),
      "%.4f against %.4f" % (d2, PW.detectable(27, 28)))
hit = 0
for _ in range(2000):
    e = rng.normal(size=54)
    eff = np.array([d2 if r[3] == 1 else 0.0 for r in moved])
    hit += PW.ls_contrast(e + eff, moved, PW.LEVELS, 3, 0, 1)["p_reject"]
z = (hit - 2000 * 0.8) / math.sqrt(2000 * 0.16)
check("6 one test moved, simulated: power 0.80 at the detectable effect", abs(z) < 3.0, "%d of 2000, z = %.2f" % (hit, z))

n_sim = 4000
for factor, a, b, per in ((0, 0, 2, 18), (3, 0, 1, 27)):
    delta = PW.detectable(per, PW.noise_df(PW.LEVELS))
    hit = hit0 = 0
    for _ in range(n_sim):
        e = rng.normal(size=len(design))
        eff = np.array([delta if row[factor] == b else 0.0 for row in design])
        hit += PW.contrast_test(e + eff, design, PW.LEVELS, factor, a, b)["p_reject"]
        hit0 += PW.contrast_test(e, design, PW.LEVELS, factor, a, b)["p_reject"]
    for name, h, p in (("power 0.80 at the detectable effect", hit, 0.80), ("level 0.05 at no effect", hit0, 0.05)):
        z = (h - n_sim * p) / math.sqrt(n_sim * p * (1 - p))
        check("5 simulated %s (%d against %d tests a level)" % (name, per, per), abs(z) < 3.0, "%d of %d, z = %.2f" % (h, n_sim, z))
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
