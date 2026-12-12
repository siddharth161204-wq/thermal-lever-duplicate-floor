#!/usr/bin/env python3
"""Stage 8, Part A0, item 6: the study's own forecast of the spread, made before any outcome is opened.

Stage 1's lumped network (src/thermal_lever.module_steady, imported unchanged) set to four cells in one row, at the
dataset's rate and ambients, with each cell's heat by Stage 4's procedure (I^2 R(ambient), R the registered
resistance of the DFN with the ORegan2022 set, isothermal at the ambient) and equal currents. The cooling is
bracketed as in Stages 1 and 4 (h = 5, 10 and 25 W/(m2 K)). The spacing of the dataset's modules is printed by no
source, so the gap between neighbours is bracketed: Stage 1's own 2 mm, and 1, 5 and 10 mm, the ends and the
reference of the range the model paper samples in its simulations (inputs/piombo2024/SOURCES.md). The gap enters
only through Stage 1's own formulae for the air gap's conductance, the view factor and the strip's length.

The network is steady: its spread is the spread a discharge would approach if it lasted long enough, an upper
reference for the mean over a discharge of about 80 minutes. It is a network of identical cells with equal heat,
so its spread is the inner cells' excess over the outer ones and nothing else.

Numpy only. The resistance at 10 and 25 C is Stage 4's archived value (results/stage4_resistance.json). The
resistance at 40 C is not archived; it is read from results/stage8_a0_resistance40.json when that file exists
(src/stage8/a0_resistance40.py, Stage 4's procedure at 40 C), and the 40 C rows are left out until it does.

Usage: python3 src/stage8/a0_forecast.py
"""
import contextlib, csv, json, math, os, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
sys.path.insert(0, SRC)
import thermal_lever as TL              # noqa: E402  (Stage 1, unchanged)

AMBIENTS_C = [10.0, 25.0, 40.0]         # the dataset's three levels (data article, Table 3)
H_LIST = [5.0, 10.0, 25.0]              # W/(m2 K), the bracket of Stages 1 and 4
GAPS_MM = [None, 1.0, 5.0, 10.0]        # None: Stage 1's own constants (2 mm), untouched
C_RATE = 0.75                           # data article, Table 4
CAP_DATASET_AH = 4.85                   # LG INR21700-M50T nominal (data article, Table 1; model paper, p. 6)
I_DATASET_A = C_RATE * CAP_DATASET_AH   # 3.6375 A a cell, the module's 14.55 A shared equally
I_STAGE4_A = C_RATE * TL.CAP_AH         # 3.75 A, Stage 4's literal form (c x 5 A), given beside
ROW_PAIRS = [(0, 1), (1, 2), (2, 3)]    # four cells in one row


@contextlib.contextmanager
def gap_set(gap_m):
    """Stage 1's network with another gap between neighbours: its own formulae, its constants restored afterwards."""
    if gap_m is None:
        yield TL.G_STRIP
        return
    keep = (TL.G_GAP, TL.F_VIEW)
    x = 1.0 + gap_m / TL.D_CELL
    TL.F_VIEW = (math.sqrt(x * x - 1.0) + math.asin(1.0 / x) - x) / math.pi
    TL.G_GAP = TL.K_AIR * TL.A_FACE / gap_m
    try:
        yield 90.0 * 0.2e-3 * 8e-3 / (TL.D_CELL + gap_m)          # the strip's conductance at this pitch
    finally:
        TL.G_GAP, TL.F_VIEW = keep


def row_case(T_C, h, gap_mm, R, current_A, pairs=ROW_PAIRS):
    q = current_A ** 2 * R
    with gap_set(None if gap_mm is None else gap_mm * 1e-3) as g_strip:
        T, bal, info = TL.module_steady(q, h, T_amb=T_C + 273.15, g_strip=g_strip, pairs=pairs)
        f_view, g_gap = TL.F_VIEW, TL.G_GAP
    rise = T - (T_C + 273.15)
    return {"ambient_C": T_C, "h": h, "gap_mm": 2.0 if gap_mm is None else gap_mm,
            "gap_source": "Stage 1's constants" if gap_mm is None else "bracket",
            "current_A": current_A, "R_ohm": R, "q_cell_W": q,
            "rise_cell1_K": float(rise[0]), "rise_cell2_K": float(rise[1]),
            "rise_cell3_K": float(rise[2]), "rise_cell4_K": float(rise[3]),
            "rise_mean_K": float(rise.mean()), "spread_K": float(T.max() - T.min()),
            "inner_minus_outer_K": float(0.5 * (rise[1] + rise[2]) - 0.5 * (rise[0] + rise[3])),
            "g_strip_W_per_K": float(g_strip), "g_gap_W_per_K": float(g_gap), "F_view": float(f_view),
            "balance_W": bal, "newton_iterations": info["iterations"],
            "converged": bool(abs(bal) <= 1e-9 and info["iterations"] < 100)}


def resistances():
    """R(ambient) by Stage 4's procedure: archived at 10 and 25 C; at 40 C from this stage's run, if made."""
    used = json.load(open(os.path.join(ROOT, "results", "stage4_resistance.json")))["R_used_ohm"]
    R = {10.0: (float(used["10"]), "results/stage4_resistance.json"),
         25.0: (float(used["25"]), "results/stage4_resistance.json")}
    p40 = os.path.join(ROOT, "results", "stage8_a0_resistance40.json")
    if os.path.exists(p40):
        R[40.0] = (float(json.load(open(p40))["registered"]["R_DC_ohm"]), "results/stage8_a0_resistance40.json")
    return R


def main():
    R = resistances()
    rows = []
    for T_C in AMBIENTS_C:
        if T_C not in R:
            continue
        for h in H_LIST:
            for gap in GAPS_MM:
                for name, cur in (("dataset", I_DATASET_A), ("stage4_form", I_STAGE4_A)):
                    r = row_case(T_C, h, gap, R[T_C][0], cur)
                    r["current_form"] = name
                    r["R_file"] = R[T_C][1]
                    rows.append(r)
    if not all(r["converged"] for r in rows):
        raise SystemExit("a case did not converge")
    central = {f"{r['ambient_C']:g}": r["spread_K"] for r in rows
               if r["h"] == 10.0 and r["gap_source"] == "Stage 1's constants" and r["current_form"] == "dataset"}
    reg = [r for r in rows if r["current_form"] == "dataset"]
    bracket = {f"{T:g}": [min(r["spread_K"] for r in reg if r["ambient_C"] == T),
                          max(r["spread_K"] for r in reg if r["ambient_C"] == T)] for T in AMBIENTS_C if T in R}
    doc = {"what": "Stage 8 A0 item 6: Stage 1's network, four cells in one row, equal heat I^2 R(ambient), steady",
           "ambients_done_C": [T for T in AMBIENTS_C if T in R],
           "ambients_pending_C": [T for T in AMBIENTS_C if T not in R],
           "R_ohm": {f"{T:g}": {"value": v[0], "file": v[1]} for T, v in R.items()},
           "current_dataset_A": I_DATASET_A, "current_stage4_form_A": I_STAGE4_A,
           "central_spread_K_h10_gap2mm_dataset_current": central,
           "bracket_spread_K_dataset_current": bracket,
           "cell": {"D_m": TL.D_CELL, "L_m": TL.L_CELL}, "rows": rows}
    out = os.path.join(ROOT, "results")
    json.dump(doc, open(os.path.join(out, "stage8_a0_forecast.json"), "w"), indent=1)
    keys = list(rows[0].keys())
    with open(os.path.join(out, "stage8_a0_forecast.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    for T in AMBIENTS_C:
        if T not in R:
            print(f"{T:g} C: pending (no resistance at this ambient yet)")
            continue
        print(f"{T:g} C: central {central[f'{T:g}']:.6f} K, bracket {bracket[f'{T:g}'][0]:.6f} to {bracket[f'{T:g}'][1]:.6f} K")
    return doc


if __name__ == "__main__":
    main()
