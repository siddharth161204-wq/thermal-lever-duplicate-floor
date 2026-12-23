#!/usr/bin/env python3
"""Stage 9's one figure (Brief 42, deliverable 2), from the report's tables. Nothing is computed here but sd / u.

Usage: python3 -I src/stage9/s9_figure.py [--dir results] [--out results/stage9_figure.png]
(a) the thermal share against the window for the nine registered modules at the band's median lever, with the bar from
the floor's interval; (b) the same at the lever measured inside packs; (c) the offsets' standard deviation over what
the thermocouples resolve; (d) the modules needed by the within-module design and by the pair design; (e) and (f) the share against the offsets'
standard deviation for each band's median and ends, the nine modules' windows marked at the median.
"""
import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                            # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(os.path.dirname(HERE)), "results")
INK, INK2, GRID = "#191919", "#666666", "#e1e0d9"
T_COL = {"10": "#257de0", "25": "#f47230", "40": "#00b894"}   # as in Stage 8's figure
R_MARK = {"0": "o", "1": "s", "3": "^"}
NAMES = {"cycle": "cycle\n(registered)", "loaded": "loaded\npart", "repeated": "repeated\ncycle", "charges": "both\ncharges",
         "charge_after": "charge\nafter", "throughput_own": "by own\ncurrent", "discharge": "discharge"}
Q = 1.3977
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 0.6, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False})


def rows(d, n):
    with open(os.path.join(d, n), newline="") as f:
        return list(csv.DictReader(f))


def key(l):
    p = l.split("_")
    return p[-1][1:], p[-2][1:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=RES)
    ap.add_argument("--out", default=os.path.join(RES, "stage9_figure.png"))
    a = ap.parse_args()
    share, des = rows(a.dir, "stage9_share_nine.csv"), rows(a.dir, "stage9_design.csv")
    u = {(r["label"], r["window"]): float(r["cor_u_K"]) for r in rows(a.dir, "stage9_windows.csv")}
    labels = sorted({r["label"] for r in share}, key=lambda l: (int(key(l)[0]), int(key(l)[1])))
    wins = list(NAMES)
    fig, ax = plt.subplots(3, 2, figsize=(7.2, 8.4), constrained_layout=True)

    def place(r):
        return wins.index(r["window"]) + (labels.index(r["label"]) - 4) * 0.085

    def mark(axis, x, y, r, open_=False, z=3):
        T, m = key(r["label"])
        axis.scatter(x, y, s=17, marker=R_MARK[m], facecolor="white" if open_ else T_COL[T], edgecolor=T_COL[T] if open_ else "white",
                     linewidth=0.9 if open_ else 0.5, zorder=z)
    for axis, col, title in ((ax[0, 0], "median", "(a) at the median lever of the ambient's band"), (ax[0, 1], "pack", "(b) at the lever measured inside packs")):
        for r in share:
            if r["window"] not in NAMES:
                continue
            x, y = place(r), 100 * float(r["point_" + col])
            axis.plot([x, x], [100 * float(r["hi_" + col]), 100 * float(r["lo_" + col])], color=INK2, lw=0.7, zorder=2)
            mark(axis, x, y, r)
        axis.axhline(5.0, color=INK2, lw=0.7, ls="--", zorder=1)
        axis.annotate("5 %", (len(wins) - 0.4, 5.0), xytext=(2, 0), textcoords="offset points", va="center", fontsize=6, color=INK2, annotation_clip=False)
        axis.set_ylabel("share of the variance of ln lifetime (%)")
        axis.set_title(title, fontsize=7, loc="left")
    vals = [100 * float(r[k]) for r in share if r["window"] in NAMES for k in ("hi_median", "lo_median", "hi_pack", "lo_pack") if float(r[k]) > 0]
    for axis in ax[0]:
        axis.set_yscale("log")
        axis.set_ylim(max(min(vals) / 1.6, 1e-5), max(vals) * 1.8)
    axis = ax[1, 0]
    for r in share:
        if r["window"] in NAMES:
            mark(axis, place(r), float(r["sd_K"]) / u[r["label"], r["window"]], r)
    axis.axhline(Q, color=INK2, lw=0.7, ls="--", zorder=1)
    axis.annotate("resolved\nabove", (len(wins) - 0.4, Q), xytext=(2, 0), textcoords="offset points", va="center", fontsize=6, color=INK2, annotation_clip=False)
    axis.set_yscale("log")
    axis.set_ylabel("sd of the offsets over their error u")
    axis.set_title("(c) the offsets against what the thermocouples resolve", fontsize=7, loc="left")
    axis = ax[1, 1]
    for r in des:
        if r["window"] in NAMES and r["lever"] == "median":
            x = place(r)
            if r["modules_within"]:
                mark(axis, x, float(r["modules_within"]), r)
            if r["modules_pair_design"]:
                mark(axis, x, float(r["modules_pair_design"]), r, True)
    axis.set_yscale("log")
    axis.set_ylabel("modules needed (5 %, power 0.80)")
    axis.set_title("(d) filled: within-module design; open: pair design", fontsize=7, loc="left")
    # Part B 4: the share against the offsets' standard deviation, each band's median and ends
    cur = rows(a.dir, "stage9_curve.csv")
    for axis, band, name in ((ax[2, 0], "cold", "(e) share against the offsets, cold band (10 \u00b0C)"), (ax[2, 1], "warm", "(f) share against the offsets, warm band (25 and 40 \u00b0C)")):
        for lev, ls, lw in (("median", "-", 1.2), ("smallest", ":", 0.9), ("largest", "--", 0.9)):
            c = [(float(r["sd_K"]), 100 * float(r["share"])) for r in cur if r["band"] == band and r["lever"] == lev]
            axis.plot(*zip(*c), color=INK2, ls=ls, lw=lw, zorder=2, label={"median": "band's median", "smallest": "smallest lever", "largest": "largest lever"}[lev])
        for r in share:
            if r["window"] in NAMES and (key(r["label"])[0] == "10") == (band == "cold"):
                mark(axis, float(r["sd_K"]), 100 * float(r["point_median"]), r)
        top = 1.15 * max(float(r["sd_K"]) for r in share if r["window"] in NAMES and (key(r["label"])[0] == "10") == (band == "cold"))
        axis.set_xlim(0, top)
        axis.set_ylim(0, 1.05 * max(100 * float(r["share"]) for r in cur if r["band"] == band and r["lever"] == "largest" and float(r["sd_K"]) <= top))
        axis.axhline(5.0, color=INK2, lw=0.7, ls="--", zorder=1)
        axis.set_xlabel("standard deviation of the four offsets (K)")
        axis.set_ylabel("share of the variance of ln lifetime (%)")
        axis.set_title(name, fontsize=7, loc="left")
        axis.legend(fontsize=6, frameon=False, loc="upper left")
        axis.grid(color=GRID, lw=0.4)
    for axis in ax[:2].ravel():
        axis.set_xticks(range(len(wins)))
        axis.set_xticklabels([NAMES[w] for w in wins], fontsize=5.6)
        axis.set_xlim(-0.6, len(wins) - 0.4)
        axis.grid(color=GRID, lw=0.4, axis="y")
        axis.set_axisbelow(True)
        for k in range(1, len(wins)):
            axis.axvline(k - 0.5, color=GRID, lw=0.4, zorder=0)
    h = [plt.Line2D([], [], ls="", marker="o", ms=4.5, mfc=T_COL[T], mec="white", label=T + " \u00b0C") for T in T_COL] + \
        [plt.Line2D([], [], ls="", marker=R_MARK[m], ms=4.5, mfc="white", mec=INK2, label=m + " m\u03a9") for m in R_MARK] + \
        [plt.Line2D([], [], color=INK2, lw=0.8, label="the floor's interval (a, b)")]
    fig.legend(handles=h, loc="outside upper center", ncol=7, fontsize=6.5, frameon=False, handletextpad=0.3, columnspacing=1.4)
    fig.savefig(a.out, dpi=300)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
