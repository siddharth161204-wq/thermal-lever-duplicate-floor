#!/usr/bin/env python3
"""Brief 39, Part M4: the eight figures, drawn from the results files of the repository and nothing else.

Each figure is written to manuscript/figures/ as PDF (vector, fonts embedded) and PNG at 300 dpi. Widths follow the
journal's column sizes (90, 140 and 190 mm); no text is smaller than 7 pt. Colours: the categorical slots of the
validated default palette (dataviz skill, references/palette.md), in fixed order, at most three per scatter; every
series is also told apart by marker shape or by a direct label, so colour is never the only cue.

Usage: python3 -I manuscript/make_figures.py
"""
import csv
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
import numpy as np                                    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "figures")
os.makedirs(OUT, exist_ok=True)
MM = 1 / 25.4
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac",
                                                            "#008a17", "#6a4ce2", "#ec4647")
GREY, INK, INK2 = "#8c8c8c", "#191919", "#666666"
plt.rcParams.update({"font.size": 7.5, "axes.labelsize": 7.5, "axes.titlesize": 8, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "legend.fontsize": 7, "font.family": "DejaVu Sans",
                     "axes.edgecolor": INK2, "axes.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.labelcolor": INK, "text.color": INK, "pdf.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False, "lines.linewidth": 1.2, "savefig.dpi": 300})


def J(rel):
    return json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))


def C(rel):
    with open(os.path.join(ROOT, rel), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, "%s.%s" % (name, ext)), bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def panel(ax, letter):
    ax.text(-0.02, 1.02, "(%s)" % letter, transform=ax.transAxes, ha="right", va="bottom", fontsize=8)


# ------------------------------------------------------------------------------------------------ F1
def f1():
    fig, ax = plt.subplots(figsize=(190 * MM, 66 * MM))
    ax.set_axis_off()
    ax.set_xlim(0, 190)
    ax.set_ylim(0, 66)
    boxes = [(1, 34, "Floor", "how far apart duplicate cells end up\nwhen nothing is done to them",
              "dynamic cycling: duplicate pairs\nKIT: replicate sets\npacks held apart: uniform packs", BLUE),
             (64, 34, "Lever", "the lifetime cost of a kelvin,\ns = -d ln L / dT",
              "KIT, Sandia, fast charge:\nbetween conditions, within sets\npacks held apart: within packs", ORANGE),
             (127, 34, "Availability", "the kelvin between the cells\nof a parallel module",
              "models: computed\nparallel modules, 54 tests:\nmeasured", AQUA)]
    for x, y, head, what, data, col in boxes:
        ax.add_patch(plt.Rectangle((x, y), 62, 30, fill=False, ec=col, lw=1.4))
        ax.text(x + 31, y + 26, head, ha="center", va="center", fontsize=8.5, weight="bold", color=INK)
        ax.text(x + 31, y + 18.5, what, ha="center", va="center", fontsize=7, color=INK)
        ax.text(x + 31, y + 7.5, data, ha="center", va="center", fontsize=7, color=INK2)
    ax.add_patch(plt.Rectangle((33, 2), 124, 20, fill=False, ec=INK2, lw=1.0))
    ax.text(95, 16, "Product", ha="center", va="center", fontsize=8.5, weight="bold")
    ax.text(95, 8.5, "thermal share of the variance of lifetime within a module,\nrise of the first-to-last gap, "
                     "and pairs an experiment needs", ha="center", va="center", fontsize=7)
    for x in (32, 95, 158):
        ax.annotate("", xy=(95 + (x - 95) * 0.45, 22), xytext=(x, 34),
                    arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8))
    save(fig, "F1_question")


# ------------------------------------------------------------------------------------------------ F2
def f2():
    kit = np.array([float(r["rel_diff"]) for r in C("results/stage2_pairs.csv")]) * 100
    fl = J("inputs/floor.json")
    k = J("results/stage2_lever.json")["floor"]
    s7 = J("results/stage7_partA.json")["registered"]["point"]
    uni = [100 * s7[key] for key in ("pair_diff|P20.0/0.0", "pair_diff|P32.5/0.0", "pair_diff|P45.0/0.0")]
    fig, ax = plt.subplots(figsize=(140 * MM, 58 * MM))
    bins = np.arange(0, max(kit) + 2.5, 2.5)
    ax.hist(kit, bins=bins, color=ORANGE, alpha=0.85, ec="white", lw=0.6, label="KIT, %d registered pairs" % len(kit))
    ymax = ax.get_ylim()[1]
    y0 = ymax * 1.18
    ax.errorbar([100 * fl["mean"]], [y0], xerr=[[100 * (fl["mean"] - fl["mean_bootstrap_95"][0])],
                [100 * (fl["mean_bootstrap_95"][1] - fl["mean"])]], fmt="o", color=BLUE, ms=4, capsize=2, lw=1)
    ax.errorbar([100 * fl["p95"]], [y0], xerr=[[100 * (fl["p95"] - fl["p95_bootstrap_95"][0])],
                [100 * (fl["p95_bootstrap_95"][1] - fl["p95"])]], fmt="s", color=BLUE, ms=4, capsize=2, lw=1)
    ax.text(100 * fl["mean"], y0 * 1.05, "mean", ha="right", va="bottom", fontsize=7, color=INK)
    ax.text(100 * fl["p95"], y0 * 1.05, "95th percentile", ha="left", va="bottom", fontsize=7, color=INK)
    ax.text(100 * fl["p95_bootstrap_95"][1] + 0.6, y0, "dynamic cycling, %d pairs, with 95 %% intervals" % fl["n_pairs"],
            ha="left", va="center", fontsize=7, color=INK2)
    for v, lab in ((100 * k["mean"], "KIT mean"), (100 * k["p95"], "KIT 95th percentile")):
        ax.vlines(v, 0, ymax * 1.02, color=ORANGE, lw=0.9, ls="--")
        right = lab == "KIT mean"
        ax.text(v + 0.4 if right else v - 0.4, ymax * 0.92, lab, rotation=90, ha="left" if right else "right",
                va="top", fontsize=7, color=INK)
    for i, v in enumerate(uni):
        ax.plot([v], [ymax * 0.12], marker="D", color=AQUA, ms=4, ls="none",
                label="uniform packs held at one temperature" if i == 0 else None)
    ax.set_ylim(0, ymax * 1.45)
    ax.set_xlabel("Relative difference in lifetime between two duplicate cells (%)")
    ax.set_ylabel("Pairs")
    ax.legend(frameon=False, loc="center right", bbox_to_anchor=(1, 0.45))
    save(fig, "F2_floor")


# ------------------------------------------------------------------------------------------------ F3
WARM = list(range(5, 28, 2)) + [32]
COLD = list(range(6, 29, 2)) + [29, 31, 33]


def f3():
    L = C("results/stage7_partC_levers.csv")
    groups = [("Packs held apart\n(Kokam pouch, 2C)", [0, 1, 2, 3, 4]),
              ("KIT,\n25 to 40 °C", list(range(5, 28, 2))),
              ("Sandia,\n25 to 35 °C", [30, 32]),
              ("KIT,\n10 to 25 °C", list(range(6, 29, 2))),
              ("Sandia,\n15 to 25 °C", [29, 31, 33]),
              ("Fast charge\n(A123 LFP)", list(range(34, 40)))]
    fig, ax = plt.subplots(figsize=(190 * MM, 80 * MM))
    x, ticks, labs, seps, spans = 0, [], [], [], []
    for name, js in groups:
        start = x
        for j in js:
            r = L[j]
            s, lo, hi = float(r["s_pct_per_K"]), float(r["ci95_lo"]), float(r["ci95_hi"])
            col, mk = (ORANGE, "o") if j in WARM else (BLUE, "s") if j in COLD else (GREY, "^")
            inside = j in (3, 4)                       # s_w and s_pf: inside packs, not independent of each other
            ax.plot([x, x], [lo, hi], color=col, lw=1.0)
            ax.plot([x], [s], marker="v" if inside else mk, color=col, ms=4, ls="none",
                    mfc="white" if inside else col)
            x += 1
        ticks.append((start + x - 1) / 2)
        spans.append((start - 0.5, x - 0.5))
        labs.append(name)
        seps.append(x - 0.5)
        x += 1
    for s in seps[:-1]:
        ax.axvline(s + 0.5, color="#dddddd", lw=0.6)
    ax.axhline(0, color=INK2, lw=0.6)
    med = J("results/stage8_paper_numbers.json")["registered_constants"]
    for k in (1, 2):                                  # the warm band's groups
        ax.hlines(med["warm_median_pct_per_K"], *spans[k], color=ORANGE, lw=0.8, ls="--")
    for k in (3, 4):                                  # the cold band's groups
        ax.hlines(med["cold_median_pct_per_K"], *spans[k], color=BLUE, lw=0.8, ls="--")
    kit_cold_start = sum(len(js) + 1 for _, js in groups[:3])
    ax.text(spans[1][0] + 0.1, med["warm_median_pct_per_K"] + 2.6, "warm band: lever at median |s|", ha="left", fontsize=7)
    ax.text(spans[3][0] + 0.1, med["cold_median_pct_per_K"] - 3.4, "cold band: lever at median |s|", ha="left", va="top", fontsize=7)
    ax.set_xticks(ticks)
    ax.set_xticklabels(labs)
    ax.set_xlim(-1, x - 0.5)
    ax.set_ylabel("Lever s (% per K), with 95 % interval\npositive: the warmer cell lives shorter")
    h = [plt.Line2D([], [], color=ORANGE, marker="o", ls="none", label="warm band"),
         plt.Line2D([], [], color=BLUE, marker="s", ls="none", label="cold band"),
         plt.Line2D([], [], color=GREY, marker="^", ls="none", label="in neither band, between packs"),
         plt.Line2D([], [], color=GREY, marker="v", mfc="white", ls="none", label="in neither band, inside packs")]
    ax.legend(handles=h, frameon=False, loc="upper right", ncol=4, bbox_to_anchor=(1, 1.08), fontsize=7)
    save(fig, "F3_levers")


# ------------------------------------------------------------------------------------------------ F4
def f4():
    P = [r for r in C("results/stage5_pairs.csv") if r["dataset"] == "KIT" and r["scored"] == "True"]
    beta = J("results/stage5_paper_numbers.json")["beta"]["KIT"]
    cells = C("results/stage7_cells.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(190 * MM, 72 * MM))
    for band, col, mk in (("warm", ORANGE, "o"), ("cold", BLUE, "s")):
        pp = [r for r in P if r["band"] == band]
        a.plot([float(r["p"]) for r in pp], [float(r["d"]) for r in pp], marker=mk, color=col, ms=3.2, ls="none",
               alpha=0.85, label="%s band, %d pairs" % (band, len(pp)))
    xs = np.array([min(float(r["p"]) for r in P), max(float(r["p"]) for r in P)])
    a.plot(xs, xs, color=INK2, lw=0.8, ls="--")
    a.plot(xs, beta["beta"] * xs, color=INK, lw=1.0)
    a.text(xs[1], xs[1], " lever within = between", fontsize=7, va="center", ha="left")
    a.text(xs[1], beta["beta"] * xs[1], " fitted, β = %.2f" % beta["beta"], fontsize=7, va="top", ha="left")
    a.axhline(0, color="#dddddd", lw=0.5)
    a.axvline(0, color="#dddddd", lw=0.5)
    a.set_xlabel("Predicted by the lever between sets, p = −s ΔT")
    a.set_ylabel("Observed d = ln(L warm / L cool)")
    a.set_title("KIT replicate sets", loc="left")
    a.legend(frameon=False, loc="upper left")
    panel(a, "a")
    packs = {}
    for r in cells:
        packs.setdefault(r["pack"], []).append(r)
    marks = {"P20.0/0.0": "o", "P32.5/0.0": "o", "P45.0/0.0": "o", "P32.5/+25.0": "s", "P32.5/-25.0": "D",
             "P32.5/-12.5": "^"}
    for name, rs in packs.items():
        rs = sorted(rs, key=lambda r: float(r["T"]))
        T = [float(r["T"]) for r in rs]
        L = [float(r["L_cycles"]) for r in rs]
        uniform = rs[0]["role"] == "uniform"
        col = GREY if uniform else AQUA
        b.plot(T, L, marker=marks[name], color=col, ms=4, lw=0.0 if uniform else 1.0, ls="-")
    b.set_yscale("log")
    b.set_xlabel("Set point of the cell's plates (°C)")
    b.set_ylabel("Cycles to 4 % capacity loss")
    b.set_title("Packs of two cells in parallel", loc="left")
    b.plot([], [], marker="o", color=GREY, ls="none", label="uniform packs")
    b.plot([], [], marker="s", color=AQUA, ls="-", label="held 25 K apart, warmer at B2")
    b.plot([], [], marker="D", color=AQUA, ls="-", label="held 25 K apart, warmer at B1")
    b.plot([], [], marker="^", color=AQUA, ls="-", label="held 12.5 K apart")
    b.legend(frameon=False, loc="upper right", fontsize=7)
    b.set_xlim(17, 60)
    panel(b, "b")
    fig.tight_layout(w_pad=2)
    save(fig, "F4_within")


# ------------------------------------------------------------------------------------------------ F5
def f5():
    S = C("results/stage8_laptop/main/figure_series.csv")
    T = C("results/stage8_tests.csv")
    fig = plt.figure(figsize=(190 * MM, 70 * MM))
    gs = fig.add_gridspec(1, 4, width_ratios=[1, 1, 1, 1.35], wspace=0.45)
    labels = ("M1_NMC_Unaged_R0_T10", "M1_NMC_Unaged_R0_T25", "M1_NMC_Unaged_R0_T40")
    cols = (BLUE, ORANGE, AQUA, VIOLET)
    first = None
    for k, lab in enumerate(labels):
        ax = fig.add_subplot(gs[0, k], sharey=first)
        first = first or ax
        rows = [r for r in S if r["label"] == lab]
        t = np.array([float(r["cycle_time_s"]) for r in rows]) / 3600
        for i in range(4):
            ax.plot(t, [float(r["theta_%d_K" % (i + 1)]) for r in rows], color=cols[i], lw=0.9,
                    label="position %d" % (i + 1))
        ax.set_xlabel("Time from the start of charge (h)")
        if k == 0:
            ax.set_ylabel("Rise above the ambient,\nless its value at rest (K)")
        ax.set_title("%s °C ambient" % lab.rsplit("T", 1)[1], loc="left")
        if k == 0:
            ax.legend(frameon=False, loc="upper left", fontsize=7)
        panel(ax, "abc"[k])
    ax = fig.add_subplot(gs[0, 3])
    for R, col, mk in (("0", BLUE, "o"), ("1", ORANGE, "s"), ("3", AQUA, "D")):
        rr = [r for r in T if r["R_mohm"] == R]
        ax.plot([3 * float(r["F_K"]) for r in rr], [float(r["S_mean_K"]) for r in rr], marker=mk, color=col,
                ls="none", ms=3.5, label="%s mΩ" % R)
    lim = [0, 2.4]
    ax.plot(lim, lim, color=INK2, lw=0.8, ls="--")
    ax.text(0.885, 0.93, "$S_\\mathrm{mean}$ = 3$F$", fontsize=7, ha="right", va="bottom")
    ax.set_xlim(0.3, 0.9)
    ax.set_ylim(0, 3.0)
    ax.set_xlabel("Three times the rest floor, 3$F$ (K)")
    ax.set_ylabel("Mean spread over the discharge, $S_\\mathrm{mean}$ (K)")
    ax.set_title("All 54 tests", loc="left")
    ax.legend(frameon=False, loc="upper left")
    panel(ax, "d")
    save(fig, "F5_spread")


# ------------------------------------------------------------------------------------------------ F6
def f6():
    R = J("results/stage8_results.json")
    labs = sorted({k.split("/")[1] for k in R if k.startswith("t/") and k.endswith("/partB/ratio1")})
    xs1, ys1, xs2, ys2, Ts = [], [], [], [], []
    for lab in labs:
        if R.get("t/%s/partB/ratio1" % lab) is None:
            continue
        ins = [R.get("t/%s/c/%d/inside_dT_K" % (lab, i)) for i in (1, 2, 3, 4)]
        mlt = [R.get("t/%s/c/%d/mean_less_tc_K" % (lab, i)) for i in (1, 2, 3, 4)]
        d = [R["t/%s/c/%d/discharge_mean_rise_K" % (lab, i)] for i in (1, 2, 3, 4)]
        if any(v is None for v in ins + mlt):
            continue
        xs1.append(R["t/%s/S_mean_K" % lab])
        ys1.append(sum(ins) / 4)
        xs2.append(max(d) - min(d))
        dm = [a + b for a, b in zip(d, mlt)]
        ys2.append(max(dm) - min(dm))
        Ts.append(lab.rsplit("T", 1)[1])
    fig, (a, b) = plt.subplots(1, 2, figsize=(140 * MM, 62 * MM))
    for T, col, mk in (("10", BLUE, "o"), ("25", ORANGE, "s"), ("40", AQUA, "D")):
        idx = [i for i, t in enumerate(Ts) if t == T]
        a.plot([xs1[i] for i in idx], [ys1[i] for i in idx], marker=mk, color=col, ls="none", ms=4, label="%s °C" % T)
        b.plot([xs2[i] for i in idx], [ys2[i] for i in idx], marker=mk, color=col, ls="none", ms=4, label="%s °C" % T)
    for ax, lim in ((a, 2.0), (b, 1.05)):
        ax.plot([0, lim], [0, lim], color=INK2, lw=0.8, ls="--")
        ax.set_xlim(0, lim)
        ax.set_ylim(0, lim)
        ax.set_aspect("equal")
    a.set_xlabel("Spread between cells, $S_\\mathrm{mean}$ (K)")
    a.set_ylabel("Hottest less coolest point\ninside one cell, mean of four (K)")
    b.set_xlabel("Spread of the surface rises (K)")
    b.set_ylabel("Spread of the cells' mean\ntemperatures (K)")
    a.legend(frameon=False, loc="upper left")
    panel(a, "a")
    panel(b, "b")
    fig.tight_layout(w_pad=2.5)
    save(fig, "F6_inside")
    return len(xs1)


# ------------------------------------------------------------------------------------------------ F7
REG = ["M1_NMC_Unaged_R0_T10", "M2_NMC_Unaged_R1_T10", "M1_NMC_Unaged_R3_T10", "M1_NMC_Unaged_R0_T25",
       "M2_NMC_Unaged_R1_T25", "M1_NMC_Unaged_R3_T25", "M1_NMC_Unaged_R0_T40", "M2_NMC_Unaged_R1_T40",
       "M1_NMC_Unaged_R3_T40"]


def f7():
    R = J("results/stage8_results.json")
    P = J("results/stage8_summary.json")["registered"]["partC_p11"]
    fig, axs = plt.subplots(1, 3, figsize=(190 * MM, 66 * MM))
    xt = []
    for i, lab in enumerate(REG):
        T = lab.rsplit("T", 1)[1]
        band = WARM if T != "10" else COLD
        col = BLUE if T == "10" else ORANGE
        sh = [100 * R["t/%s/partC/%d/share_analytic" % (lab, j)] for j in band]
        ri = [R["t/%s/partC/%d/median_gap_diff_points" % (lab, j)] for j in band]
        pr = [R["t/%s/partC/%d/pairs_needed" % (lab, j)] for j in band]
        pr = [p for p in pr if p is not None]
        for ax, vals, med in ((axs[0], sh, P[lab]["share_pct"]), (axs[1], ri, P[lab]["median_rise_points"]),
                              (axs[2], pr, P[lab]["pairs"])):
            ax.plot([i] * len(vals), vals, marker="_", color=col, ls="none", ms=6, alpha=0.6)
            ax.plot([i], [med], marker="o", color=col, ms=4.5, ls="none")
        xt.append("%s\n%s" % (T, lab.split("_R")[1].split("_")[0]))
    axs[0].set_yscale("log")
    axs[0].axhline(5, color=INK2, lw=0.7, ls="--")
    axs[0].text(8.4, 5.4, "5 %", fontsize=7, ha="right")
    axs[0].set_ylabel("Thermal share of the variance\nof lifetime within a module (%)")
    axs[1].axhline(0, color=INK2, lw=0.6)
    axs[1].set_ylabel("Rise of the median first-to-last\ngap (percentage points)")
    axs[2].set_yscale("log")
    axs[2].set_ylabel("Pairs of modules needed\n(5 % level, 80 % power)")
    for k, ax in enumerate(axs):
        ax.set_xticks(range(9))
        ax.set_xticklabels(xt, fontsize=7)
        ax.set_xlabel("Ambient (°C), above\nresistance (mΩ), below")
        panel(ax, "abc"[k])
    h = [plt.Line2D([], [], color=INK2, marker="o", ls="none", label="band's median lever"),
         plt.Line2D([], [], color=INK2, marker="_", ls="none", ms=6, label="each lever of the band"),
         plt.Line2D([], [], color=BLUE, lw=3, label="cold band (10 °C)"),
         plt.Line2D([], [], color=ORANGE, lw=3, label="warm band (25, 40 °C)")]
    fig.legend(handles=h, frameon=False, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(w_pad=1.5, rect=(0, 0, 1, 0.9))
    save(fig, "F7_product")


# ------------------------------------------------------------------------------------------------ F8
def f8():
    C4 = C("results/stage4_experiment_curves.csv")
    med = {"warm": "KIT 0-100 0.33/0.33C", "cold": "KIT 0-100 1.67/1.00C"}
    fig, ax = plt.subplots(figsize=(90 * MM, 70 * MM))
    for ch, col in (("cold", BLUE), ("warm", ORANGE)):
        for fl, ls in (("Geslin", "-"), ("KIT", "--")):
            rr = [r for r in C4 if r["chamber"] == ch and r["lever"] == med[ch] and r["floor"] == fl]
            if not rr:
                raise SystemExit("no curve for %s %s" % (ch, fl))
            ax.plot([float(r["dT_K"]) for r in rr], [int(r["n_pairs"]) for r in rr], color=col, ls=ls,
                    label="%s chamber, %s floor" % ("10 °C" if ch == "cold" else "35 °C",
                                                    "dynamic-cycling" if fl == "Geslin" else "KIT"))
    ax.set_yscale("log")
    ax.set_xscale("log")
    ax.set_xlabel("Temperature difference held within each pair (K)")
    ax.set_ylabel("Duplicate pairs for 5 % and 80 % power")
    ax.set_ylim(top=4e4)                              # room above the curves for the legend
    ax.legend(frameon=False, loc="upper right", fontsize=7)
    save(fig, "F8_experiment")


if __name__ == "__main__":
    f1()
    f2()
    f3()
    f4()
    f5()
    n6 = f6()
    f7()
    f8()
    print("figures written; F6 tests:", n6)
