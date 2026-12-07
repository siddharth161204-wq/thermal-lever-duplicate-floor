#!/usr/bin/env python3
"""Stage 7 figure, three panels (brief 36; DECISIONS.md D102, D107).

(a) Each cell's capacity, relative to its first check, against cycles, one small panel per pack, each cell coloured by
    its plate set point (blue cool, grey 32.5 C, red warm), solid in position B1 and dashed in B2; the dotted line is
    the common loss level c.
(b) This stage's levers with their registered 95 % intervals (between packs: s1, s2, s_b; within packs: each pack's
    s_p, s_w and s_pf) beside the earlier band, each with its archived interval: Stage 2's KIT levers (25 to 40 C and
    10 to 25 C), Stage 3's Sandia levers (1C) and Stage 6's levers (LFP).
(c) Simulated four-cell modules at 0.471 C with the registered offsets and the Geslin floor (D107 (2)): the
    distribution of the gap G = (max L - min L) / mean L without the thermal term (grey) and with it (line), on the
    same draws, at four levers of the band (the two band medians, this stage's s_w and the largest |s|). The samples are regenerated from Part C's seeds, and their medians are
    checked against results/stage7_partC.json.

Usage: python3 -I src/stage7/s7_figure.py
Writes results/stage7_figure.pdf and results/stage7_figure.png.
"""
import json
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.lines import Line2D                   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s7_common as C                                 # noqa: E402
import s7_partC as PC                                 # noqa: E402

INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a897f", "#e1e0d9"
TCOL = {20.0: "#1757ac", 26.3: "#6aabf1", 32.5: "#8a897f", 38.8: "#f08a7e", 45.0: "#b42a2a"}   # diverging, grey middle
SERIES = ["#2a78d6", "#eb6834", "#00b894"]                                                    # validated, all pairs
PACK_ORDER = ["P20.0/0.0", "P32.5/0.0", "P45.0/0.0", "P32.5/+25.0", "P32.5/-25.0", "P32.5/-12.5"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 6.4, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                     "ytick.major.width": 0.6, "xtick.labelsize": 5.6, "ytick.labelsize": 5.6,
                     "axes.spines.top": False, "axes.spines.right": False})


POS_LS = {"B1": "-", "B2": (0, (3.2, 1.6))}


def panel_a(fig, gs, A):
    cyc = np.arange(17) * 125
    c = A["c"]
    by = {}
    for x in A["cells"]:
        by.setdefault(x["pack"], []).append(x)
    sub = gs.subgridspec(2, 3, hspace=0.42, wspace=0.14)
    axes = []
    for k, pack in enumerate(PACK_ORDER):
        ax = fig.add_subplot(sub[k // 3, k % 3])
        axes.append(ax)
        ax.axhline(1.0 - c, color=INK2, lw=0.6, ls=(0, (1, 1.4)), zorder=1)
        hs = []
        for x in sorted(by[pack], key=lambda x: x["position"]):
            ret = 1.0 - np.array(x["loss"])
            h, = ax.plot(cyc, ret, color=TCOL[x["T"]], lw=1.0, ls=POS_LS[x["position"]], marker="o", ms=1.7, mew=0,
                         zorder=3, label=f"{x['cell']} ({x['position']}), {x['T']:g} C")
            hs.append(h)
        ax.legend(handles=hs, loc="upper right", frameon=False, fontsize=4.6, handlelength=2.0, borderaxespad=0.2,
                  labelspacing=0.25, handletextpad=0.4)
        ax.set_title(pack, fontsize=6.0, color=INK, pad=2.5)
        ax.set_xlim(0, 2000)
        ax.set_ylim(0.868, 1.034)
        ax.set_xticks([0, 1000, 2000])
        ax.set_yticks([0.9, 0.95, 1.0])
        if k % 3:
            ax.set_yticklabels([])
        if k < 3:
            ax.set_xticklabels([])
        else:
            for t, ha in zip(ax.get_xticklabels(), ("left", "center", "right")):
                t.set_horizontalalignment(ha)
        ax.grid(axis="y", color=GRID, lw=0.4)
    axes[4].set_xlabel("Cycles", labelpad=1.5)
    for i in (0, 3):
        axes[i].set_ylabel("Capacity / first check", labelpad=1.5)
    axes[0].text(-0.36, 1.12, "a", transform=axes[0].transAxes, fontsize=8, fontweight="bold", va="bottom")
    h = [Line2D([], [], color=TCOL[t], lw=1.0, marker="o", ms=1.7, mew=0, label=f"{t:g} C") for t in sorted(TCOL)]
    h += [Line2D([], [], color=INK2, lw=0.9, ls=POS_LS["B1"], label="position B1"),
          Line2D([], [], color=INK2, lw=0.9, ls=POS_LS["B2"], label="position B2"),
          Line2D([], [], color=INK2, lw=0.6, ls=(0, (1, 1.4)), label=f"loss {100 * c:g} % (c)")]
    axes[4].legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.36), ncol=4, frameon=False, fontsize=5.0,
                   handlelength=2.2, columnspacing=1.0, title="Plate set point, cell position and the common loss level",
                   title_fontsize=5.0)


def panel_b(ax, A, Cc):
    pt, q = A["registered"]["point"], A["registered"]["bootstrap"]["q"]
    rows = [("s1, uniform, 20 to 32.5 C", [(pt["s1"], q["s1"]["ci95"])], SERIES[1]),
            ("s2, uniform, 32.5 to 45 C", [(pt["s2"], q["s2"]["ci95"])], SERIES[1]),
            ("s_b, uniform, 20 to 45 C", [(pt["s_b"], q["s_b"]["ci95"])], SERIES[1])]
    for p in ("P32.5/+25.0", "P32.5/-25.0", "P32.5/-12.5"):
        rows.append((f"s_p, {p}", [(pt[f"s_p|{p}"], q[f"s_p|{p}"]["ci95"])], SERIES[0]))
    rows += [("s_w, three held-apart packs", [(pt["s_w"], q["s_w"]["ci95"])], SERIES[0]),
             ("s_pf, two 25 K packs", [(pt["s_pf"], q["s_pf"]["ci95"])], SERIES[0])]
    lev = Cc["levers"]
    groups = [("KIT NMC 18650, 25 to 40 C (12)", lambda l: l["source"] == "Stage 2" and "25 to 40 C" in l["id"]),
              ("KIT NMC 18650, 10 to 25 C (12)", lambda l: l["source"] == "Stage 2" and "10 to 25 C" in l["id"]),
              ("Sandia 18650s, 1C (5)", lambda l: l["source"] == "Stage 3"),
              ("Stage 6 LFP, fast charge (6)", lambda l: l["source"] == "Stage 6")]
    for name, f in groups:
        rows.append((name, [(l["s_pct_per_K"], l["ci95"]) for l in lev if f(l)], MUTED))
    n = len(rows)
    ax.axvline(0, color=GRID, lw=0.7, zorder=0)
    for i, (name, pts, col) in enumerate(rows):
        y0 = n - 1 - i
        m = len(pts)
        ys = y0 + (np.linspace(0.32, -0.32, m) if m > 1 else np.zeros(1))
        for y, (v, ci) in zip(ys, pts):
            ax.plot(ci, [y, y], color=col, lw=0.8 if m == 1 else 0.5, alpha=1.0 if m == 1 else 0.85, zorder=2,
                    solid_capstyle="round")
            ax.plot(v, y, "o", color=col, ms=2.8 if m == 1 else 1.6, mec="white", mew=0.3, zorder=3)
    for yb in (n - 3.5, n - 8.5):
        ax.axhline(yb, color=GRID, lw=0.5, zorder=0)
    ax.set_yticks([n - 1 - i for i in range(n)])
    ax.set_yticklabels([r[0] for r in rows], fontsize=5.1)
    ax.tick_params(axis="y", length=0, pad=2)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlim(-17.5, 21.5)
    ax.set_xticks([-15, -10, -5, 0, 5, 10, 15, 20])
    ax.set_xlabel("Lever s, % per K, with its 95 % interval", labelpad=1.5)
    ax.spines["left"].set_visible(False)
    h = [Line2D([], [], color=SERIES[1], marker="o", ms=2.8, mew=0, lw=0.8, label="this stage, between uniform packs"),
         Line2D([], [], color=SERIES[0], marker="o", ms=2.8, mew=0, lw=0.8, label="this stage, within held-apart packs"),
         Line2D([], [], color=MUTED, marker="o", ms=1.6, mew=0, lw=0.5, label="earlier stages, each lever, not pooled")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.42, -0.17), ncol=1, frameon=False, fontsize=5.0,
              handlelength=2.0, labelspacing=0.3)
    ax.text(-0.62, 1.035, "b", transform=ax.transAxes, fontsize=8, fontweight="bold", va="bottom")


def panel_c(fig, gs, Cc):
    floors = PC.S5.noise()
    lev = {l["id"]: l for l in Cc["levers"]}
    pick = [("KIT 0-100 0.33/0.33C 25 to 40 C", "warm band median, KIT"),
            ("KIT 0-100 1.67/1.00C 10 to 25 C", "cold band median, KIT"),
            ("Stage 7 s_w", "this stage's s_w, Kokam pouch"),
            ("KIT 10-100 1.67/1.00C 10 to 25 C", "largest |s| of the band, KIT")]
    sub = gs.subgridspec(1, 4, wspace=0.12)
    bins = np.linspace(0.0, 25.0, 101)
    axes = []
    for r, (idx, nm) in enumerate(pick):
        l = lev[idx]
        Z, S = PC.draws([C.SEED, PC.SEED_GAP + l["j"]], PC.N_MOD)
        e = PC.noise_from(Z, S, "Geslin", floors)
        th = -(l["s_pct_per_K"] / 100.0) * PC.OFFSETS["registered"]
        G0, G = 100.0 * PC.gap(e), 100.0 * PC.gap(th + e)
        rec = l["gap"]["Geslin"]
        if abs(np.median(G0) / 100.0 - rec["without"]["median"]) > 1e-15 or \
                abs(np.median(G) / 100.0 - rec["arrangements"]["registered"]["with"]["median"]) > 1e-15:
            raise SystemExit(f"the regenerated gaps of {idx} differ from results/stage7_partC.json")
        ax = fig.add_subplot(sub[0, r])
        axes.append(ax)
        h0, _ = np.histogram(G0, bins=bins, density=True)
        h1, _ = np.histogram(G, bins=bins, density=True)
        ax.fill_between(bins[:-1], h0, step="post", color=GRID, lw=0, zorder=1)
        ax.step(bins[:-1], h1, where="post", color=INK, lw=0.7, zorder=3)
        m0, m1 = np.median(G0), np.median(G)
        ax.axvline(m0, color=MUTED, lw=0.6, ls=(0, (2, 1.5)), zorder=2)
        ax.axvline(m1, color=INK, lw=0.6, ls=(0, (2, 1.5)), zorder=2)
        share = rec["arrangements"]["registered"]["share_analytic"]
        ax.set_title(f"{nm}\ns {l['s_pct_per_K']:+.2f} % per K", fontsize=5.2, color=INK, pad=2.5)
        ax.text(0.97, 0.95, f"median {m0:.2f} % without\n{m1:.2f} % with\nthermal share {100 * share:.2f} %",
                transform=ax.transAxes, fontsize=4.7, color=INK2, ha="right", va="top")
        ax.set_xlim(0, 25)
        ax.set_xticks([0, 5, 10, 15, 20, 25])
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
    axes[0].text(-0.08, 1.27, "c", transform=axes[0].transAxes, fontsize=8, fontweight="bold", va="bottom")
    axes[0].text(0.06, 1.27, "Simulated four-cell modules at 0.471 C (registered offsets, Geslin floor), 100,000 per lever: "
                 "the gap between the first and the last cell to reach end of life", transform=axes[0].transAxes,
                 fontsize=5.4, color=INK, va="bottom")
    for ax in axes:
        ax.set_xlabel("Gap, (max L - min L) / mean L, %", labelpad=1.5, fontsize=5.4)
    h = [Line2D([], [], color=GRID, lw=4, label="without the thermal term"),
         Line2D([], [], color=INK, lw=0.7, label="with it (same draws)"),
         Line2D([], [], color=INK2, lw=0.6, ls=(0, (2, 1.5)), label="medians")]
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False, fontsize=5.0)


def main():
    A = json.load(open(C.path("results", "stage7_partA.json")))
    Cc = json.load(open(C.path("results", "stage7_partC.json")))
    fig = plt.figure(figsize=(7.2, 6.1))
    outer = fig.add_gridspec(2, 1, height_ratios=[1.55, 0.68], hspace=0.8, left=0.075, right=0.985, top=0.96,
                             bottom=0.09)
    top = outer[0].subgridspec(1, 2, width_ratios=[1.3, 1.0], wspace=0.5)
    panel_a(fig, top[0, 0], A)
    panel_b(fig.add_subplot(top[0, 1]), A, Cc)
    panel_c(fig, outer[1], Cc)
    out = C.path("results")
    fig.savefig(os.path.join(out, "stage7_figure.pdf"))
    fig.savefig(os.path.join(out, "stage7_figure.png"), dpi=300)
    print("wrote results/stage7_figure.pdf and results/stage7_figure.png")


if __name__ == "__main__":
    main()
