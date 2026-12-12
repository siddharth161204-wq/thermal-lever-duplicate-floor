"""Check src/stage8/a0_forecast.py: its gap bracket uses Stage 1's own formulae and leaves Stage 1 untouched.

1. With the gap set to Stage 1's 2 mm through the bracket's path, a row of four gives Stage 1's own temperatures.
2. After a bracketed case, Stage 1's constants are what they were.
3. A row of identical cells with equal heat is symmetric, its inner cells the warmer, and its heat balance closes.
4. With the gap made very wide, the neighbours' exchange through the air and by radiation falls and the pair
   conductance tends to the strip's alone; with no heat, no cell rises.
5. The heat is I^2 R: doubling the current quadruples it.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, os.path.join(HERE, "..", "src", "stage8"))
import thermal_lever as TL          # noqa: E402
import a0_forecast as FC            # noqa: E402

ok = True


def check(name, good, detail=""):
    global ok
    ok &= bool(good)
    print("%-5s %s %s" % ("ok" if good else "FAIL", name, detail))


before = (TL.G_GAP, TL.F_VIEW, TL.G_STRIP, TL.GAP, TL.PITCH)
R, cur = 0.0266, 3.6375
own = FC.row_case(25.0, 10.0, None, R, cur)
via = FC.row_case(25.0, 10.0, TL.GAP * 1e3, R, cur)
d = max(abs(own["rise_cell%d_K" % i] - via["rise_cell%d_K" % i]) for i in (1, 2, 3, 4))
check("1 bracket path at Stage 1's gap gives Stage 1's temperatures", d < 1e-9, "largest difference %.2e K" % d)
T, bal, info = TL.module_steady(cur ** 2 * R, 10.0, T_amb=298.15, pairs=FC.ROW_PAIRS)
d = max(abs(float(T[i - 1] - 298.15) - own["rise_cell%d_K" % i]) for i in (1, 2, 3, 4))
check("1 row_case is Stage 1's module_steady on the row's pairs", d < 1e-12, "largest difference %.2e K" % d)
FC.row_case(10.0, 5.0, 10.0, R, cur)
check("2 Stage 1's constants restored", before == (TL.G_GAP, TL.F_VIEW, TL.G_STRIP, TL.GAP, TL.PITCH))
for gap in (None, 1.0, 5.0, 10.0):
    r = FC.row_case(40.0, 25.0, gap, R, cur)
    sym = abs(r["rise_cell1_K"] - r["rise_cell4_K"]) < 1e-9 and abs(r["rise_cell2_K"] - r["rise_cell3_K"]) < 1e-9
    check("3 symmetric, inner warmer, balance closed (gap %s)" % gap,
          sym and r["rise_cell2_K"] > r["rise_cell1_K"] > 0 and abs(r["balance_W"]) < 1e-9 and r["converged"],
          "spread %.4f K" % r["spread_K"])
wide = FC.row_case(25.0, 10.0, 1000.0, R, cur)
check("4 very wide gap: air and radiation exchange fall as Stage 1's formulae say",
      abs(wide["g_gap_W_per_K"] - TL.K_AIR * TL.A_FACE / 1.0) < 1e-15 and wide["F_view"] < 0.01
      and abs(wide["g_strip_W_per_K"] - 90.0 * 0.2e-3 * 8e-3 / (TL.D_CELL + 1.0)) < 1e-15,
      "g_gap %.2e, F %.2e" % (wide["g_gap_W_per_K"], wide["F_view"]))
zero = FC.row_case(25.0, 10.0, 5.0, R, 0.0)
check("4 no heat, no rise", abs(zero["rise_mean_K"]) < 1e-9 and abs(zero["spread_K"]) < 1e-9)
a, b = FC.row_case(25.0, 10.0, None, R, cur), FC.row_case(25.0, 10.0, None, R, 2 * cur)
check("5 heat is I^2 R", abs(b["q_cell_W"] / a["q_cell_W"] - 4.0) < 1e-12 and abs(a["q_cell_W"] - cur ** 2 * R) < 1e-15)
check("5 dataset current is 0.75 x 4.85 A", abs(FC.I_DATASET_A - 3.6375) < 1e-12)
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
