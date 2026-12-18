#!/usr/bin/env python3
"""Stage 8's one figure (Brief 38, deliverable 2), from the results file and the laptop's figure series.

Usage: python3 -I src/stage8/s8_figure.py RESULTS.json FIGURE_SERIES.csv OUT.png
Panels: (a) to (c) the four cells' rises through one test at each ambient (M1_NMC_Unaged_R0_T10, _T25, _T40);
(d) the mean spread over the discharge of all 54 tests against each test's rest floor, by ambient and interconnection
resistance; (e) the difference inside one cell beside the spread between cells, LG M50T tests; (f) the median
first-to-last gap with and without the thermal term in the nine registered modules, at the band's median lever.
Every plotted number is read from the two files named; nothing is computed here but a mean of four cells in (e).
"""
import csv
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402

INK, INK2, GRID = "#191919", "#666666", "#e1e0d9"
CELL = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # categorical slots 1 to 4, validated, labelled directly
STYLE = ["-", "--", "-.", ":"]
T_COL = {10: "#257de0", 25: "#f47230", 40: "#00b894"}
R_MARK = {0: "o", 1: "s", 3: "^"}
FIG_TESTS = {10: "M1_NMC_Unaged_R0_T10", 25: "M1_NMC_Unaged_R0_T25", 40: "M1_NMC_Unaged_R0_T40"}
P11 = ["M1_NMC_Unaged_R0_T10", "M1_NMC_Unaged_R0_T25", "M1_NMC_Unaged_R0_T40",
       "M2_NMC_Unaged_R1_T10", "M2_NMC_Unaged_R1_T25", "M2_NMC_Unaged_R1_T40",
       "M1_NMC_Unaged_R3_T10", "M1_NMC_Unaged_R3_T25", "M1_NMC_Unaged_R3_T40"]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 0.6, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False})


def label_parts(lab):
    p = lab.split("_")
    return int(p[-1][1:]), int(p[-2][1:])


def main(res_path, series_path, out):
    R = json.load(open(res_path))
    rows = list(csv.DictReader(open(series_path)))
    labels = sorted({k.split("/")[1] for k in R if k.startswith("t/") and k.endswith("/S_mean_K")})
    fig, ax = plt.subplots(2, 3, figsize=(7.2, 4.6), constrained_layout=True)
    ymax = max(max(float(r["theta_%d_K" % i]) for i in range(1, 5)) for r in rows)
    ymin = min(min(float(r["theta_%d_K" % i]) for i in range(1, 5)) for r in rows)
    for k, Tc in enumerate((10, 25, 40)):
        a = ax[0, k]
        rs = [r for r in rows if r["label"] == FIG_TESTS[Tc]]
        t = [float(r["cycle_time_s"]) / 3600.0 for r in rs]
        for i in range(4):
            y = [float(r["theta_%d_K" % (i + 1)]) for r in rs]
            a.plot(t, y, color=CELL[i], ls=STYLE[i], lw=1.2, label="cell %d" % (i + 1))
        if k == 0:
            a.legend(fontsize=6, frameon=False, loc="upper left")
        a.set_ylim(ymin - 0.05 * (ymax - ymin), ymax + 0.05 * (ymax - ymin))
        a.set_title("(%s) %s, %d \u00b0C" % ("abc"[k], FIG_TESTS[Tc], Tc), fontsize=7, loc="left")
        a.set_xlabel("time from the cycle's start (h)")
        a.grid(color=GRID, lw=0.4)
        a.set_xlim(t[0], t[-1])
    ax[0, 0].set_ylabel("rise above the rest, corrected (K)")
    # (d) S_mean against F
    a = ax[1, 0]
    for x in labels:
        Tc, r = label_parts(x)
        a.scatter(R["t/%s/F_K" % x], R["t/%s/S_mean_K" % x], s=16, marker=R_MARK[r], facecolor=T_COL[Tc],
                  edgecolor="white", linewidth=0.5, zorder=3)
    lo = 0.0
    hi = max(max(R["t/%s/S_mean_K" % x] for x in labels), 3 * max(R["t/%s/F_K" % x] for x in labels)) * 1.05
    a.plot([lo, hi / 3], [lo, hi], color=INK2, lw=0.7, ls="--")
    a.annotate("S = 3 F", (hi / 3, hi), xytext=(-6, 0), textcoords="offset points", ha="right", va="top",
               fontsize=6, color=INK2)
    a.set_xlabel("rest floor F (K)")
    a.set_ylabel("mean spread over the discharge (K)")
    a.set_title("(d) all 54 tests", fontsize=7, loc="left")
    a.grid(color=GRID, lw=0.4)
    for Tc in (10, 25, 40):
        a.scatter([], [], s=16, marker="o", facecolor=T_COL[Tc], edgecolor="white", label="%d \u00b0C" % Tc)
    for r in (0, 1, 3):
        a.scatter([], [], s=16, marker=R_MARK[r], facecolor="none", edgecolor=INK2, label="%d m\u03a9" % r)
    a.legend(fontsize=5.5, frameon=False, ncol=2, loc="upper left")
    # (e) inside difference beside the spread
    a = ax[1, 1]
    got = 0
    for x in labels:
        D = [R.get("t/%s/c/%d/inside_dT_K" % (x, i)) for i in range(1, 5)]
        if any(v is None for v in D):
            continue
        Tc, r = label_parts(x)
        a.scatter(R["t/%s/S_mean_K" % x], sum(D) / 4.0, s=16, marker=R_MARK[r], facecolor=T_COL[Tc],
                  edgecolor="white", linewidth=0.5, zorder=3)
        got += 1
    if got:
        lim = a.get_xlim()[1], a.get_ylim()[1]
        m = max(lim)
        a.plot([0, m], [0, m], color=INK2, lw=0.7, ls="--")
        a.annotate("equal", (m, m), xytext=(-2, -8), textcoords="offset points", ha="right", fontsize=6, color=INK2)
    a.set_xlabel("spread between cells, S_mean (K)")
    a.set_ylabel("inside one cell, mean of four (K)")
    a.set_title("(e) LG M50T tests with heats (%d)" % got, fontsize=7, loc="left")
    a.grid(color=GRID, lw=0.4)
    # (f) the gap with and without the thermal term
    a = ax[1, 2]
    xs, names = [], []
    for k, x in enumerate(P11):
        Tc, r = label_parts(x)
        j = 12 if Tc == 10 else 5
        w0 = R["t/%s/partC/%d/median_gap_without" % (x, j)] * 100.0
        w1 = R["t/%s/partC/%d/median_gap_with" % (x, j)] * 100.0
        a.plot([k, k], [w0, w1], color=INK2, lw=0.8, zorder=2)
        a.scatter(k, w0, s=18, marker="o", facecolor="white", edgecolor=CELL[0], linewidth=1.0, zorder=3)
        a.scatter(k, w1, s=18, marker="o", facecolor=CELL[0], edgecolor="white", linewidth=0.5, zorder=3)
        xs.append(k)
        names.append("%d\u00b0C\n%dm\u03a9" % (Tc, r))
    a.scatter([], [], s=18, marker="o", facecolor="white", edgecolor=CELL[0], label="without the thermal term")
    a.scatter([], [], s=18, marker="o", facecolor=CELL[0], edgecolor="white", label="with it")
    a.legend(fontsize=5.5, frameon=False, loc="upper left")
    a.set_xticks(xs)
    a.set_xticklabels(names, fontsize=5.5)
    a.set_ylabel("first-to-last gap, median (% of mean life)")
    a.set_title("(f) nine registered modules", fontsize=7, loc="left")
    a.grid(color=GRID, lw=0.4, axis="y")
    fig.savefig(out, dpi=300)
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
