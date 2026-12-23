#!/usr/bin/env python3
"""Stage 9, Part A0 item 10 (D157): the study's forecast of v_T in the windows not yet seen.

From the steps' lengths and mean currents (D126), Stage 8's working values (Stage 1's heat capacity and outer area; the
loss coefficients 5, 10 and 25 W/(m2 K) of D119, and Stage 8's measured median) and item 9's two standard deviations a
test, over the discharge and over the registered cycle. No other temperature is used and no window is computed from
readings.

The four cells' offsets are taken to keep one pattern through the cycle, so that a window's standard deviation is that
of the discharge times a factor of the window. The factor is the window's mean of a first-order response,
tau = C / (h A), to the resistive heat I^2 R, relative to its mean over the discharge. The response is split into what
the discharge's heat gives and what the charges' heat gives. Three readings of what lies outside the discharge:
  heat      the charges count as the heat model has them (nothing taken from the cycle's standard deviation);
  anchored  the charges' part times one number, set so that the registered cycle comes out as Stage 8 measured it;
  flat      the charges' part replaced by one constant offset through the cycle (a shift of the zeros), set the same way.
The central value is the mean of anchored and flat at the measured h; the bracket runs over the three readings and the
four h. The anchoring uses what the committed cycle and discharge together imply of the rest of the cycle, in the one
number a test: said in the predictions file.

Writes results/stage9_a0_forecast.csv (one row a test and window) and .json.    Usage: python3 -I src/stage9/a0_forecast9.py
"""
import csv
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s9_core as K                                        # noqa: E402
import a0_seen as SN                                       # noqa: E402

WINDOWS = {"cycle": (2, 3, 4, 5, 6, 7, 8), "discharge": (5,), "charge_after": (7, 8), "charges": (2, 3, 7, 8),
           "loaded": (2, 3, 5, 7, 8), "repeated": (5, 6, 7, 8)}
DT = 5.0


def current(steps):
    """(times from the first charge's start, step of each instant, |module current|). A step held at 4.2 V falls as one
    exponential from the constant current to its last value of 1 A."""
    t0 = steps[2][0]
    t = np.arange(0.0, steps[8][1] - t0, DT)
    k = np.zeros(t.size, dtype=int)
    I = np.zeros(t.size)
    for s in range(2, 9):
        a, b, m = steps[s][0] - t0, steps[s][1] - t0, steps[s][2]
        w = t >= a
        k[w] = s
        if s in (3, 8):
            I[w] = steps[s - 1][2] * np.exp(-(t[w] - a) / (b - a) * math.log(steps[s - 1][2] / 1.0))
        else:
            I[w] = m
    return t, k, I


def response(q, tau):
    """du/dt = (q - u) / tau from u = 0, exactly for q constant within a step of DT."""
    g = 1.0 - math.exp(-DT / tau)
    u, x = np.empty(q.size), 0.0
    for i, v in enumerate(q):
        u[i] = x
        x += g * (v - x)
    return u


def factors(steps, tau):
    """window -> (mean of the discharge heat's response, of the charges', of one) with the discharge's mean heat as 1."""
    t, k, I = current(steps)
    q = I * I / steps[5][2] ** 2
    ud, uc = response(np.where(k == 5, q, 0.0), tau), response(np.where(k != 5, q, 0.0), tau)
    out = {}
    for w, ss in WINDOWS.items():
        m = np.isin(k, ss)
        out[w] = (float(ud[m].mean()), float(uc[m].mean()), 1.0)
    out["throughput"] = (float((ud * I).sum() / I.sum()), float((uc * I).sum() / I.sum()), 1.0)
    return out


def predict(f, ratio):
    """reading -> window -> sd over the discharge's sd; ratio = the seen sd(cycle) / sd(discharge)."""
    out = {}
    D, C = f["discharge"], f["cycle"]
    for name, j in (("heat", 1), ("anchored", 1), ("flat", 2)):
        x = 1.0 if name == "heat" else (ratio * D[0] - C[0]) / (C[j] - ratio * D[j])
        den = D[0] + x * D[j]
        out[name] = {w: abs((v[0] + x * v[j]) / den) for w, v in f.items()}
        out[name]["_x"] = x
    return out


def main():
    tests, cells = K.stage8_tables()
    steps = SN.step_times()
    S = K.levers()
    see = SN.seen(tests, cells, steps)
    C = json.load(open(os.path.join(K.ROOT, "results", "posthoc.json")))["time_constants"]["C_cell_J_per_K"]
    import thermal_lever as TL
    h_med = json.load(open(os.path.join(K.ROOT, "results", "stage8_results.json")))["B/median_h_P9"]
    H = {"5": 5.0, "10": 10.0, "measured": h_med, "25": 25.0}
    res, rows = {}, []
    for l in sorted(tests, key=lambda x: int(tests[x]["number"])):
        sd_d, sd_c = see[l]["discharge"]["corrected"]["sd_K"], see[l]["cycle"]["corrected"]["sd_K"]
        P = {h: predict(factors(steps[l], C / (v * TL.A_OUTER)), sd_c / sd_d) for h, v in H.items()}
        med = S[K.MEDIAN[K.band_of(tests[l]["T_C"])]]
        res[l] = {"sd_discharge_seen_K": sd_d, "sd_cycle_seen_K": sd_c, "windows": {},
                  "charge_factor_anchored": P["measured"]["anchored"]["_x"]}
        for w in list(WINDOWS) + ["throughput"]:
            c = 0.5 * (P["measured"]["anchored"][w] + P["measured"]["flat"][w])
            al = [P[h][r][w] for h in H for r in P[h]]
            v = [(x * sd_d) ** 2 for x in (c, min(al), max(al))]
            rec = {"sd_K": c * sd_d, "sd_lo_K": min(al) * sd_d, "sd_hi_K": max(al) * sd_d, "v_over_discharge": c * c,
                   "v_over_cycle": v[0] / sd_c ** 2, "share_median": [K.share(med, x) for x in v],
                   "share_pack": [K.share(S[K.PACK], x) for x in v],
                   "heat_only_v_over_discharge": P["measured"]["heat"][w] ** 2}
            res[l]["windows"][w] = rec
            rows.append([l, w] + [repr(rec[k]) for k in ("sd_K", "sd_lo_K", "sd_hi_K", "v_over_discharge", "v_over_cycle")]
                        + [repr(x) for x in rec["share_median"] + rec["share_pack"]])
    # counts over the nine registered modules, at the central value and at the bracket's two ends
    fl = K.floors()
    count = {}
    for w in list(WINDOWS) + ["throughput"]:
        c = count[w] = {}
        for name in fl:
            c["share_below_5pct_floor_" + name] = [sum(K.share(S[K.MEDIAN[K.band_of(tests[l]["T_C"])]], res[l]["windows"][w][k] ** 2,
                                                   fl[name]["sd_e"]) < 0.05 for l in K.NINE) for k in ("sd_K", "sd_lo_K", "sd_hi_K")]
        # u hardly depends on the window (D152): the cycle's is used for every window
        c["resolved"] = [sum(res[l]["windows"][w][k] > K.Q_BALL * see[l]["cycle"]["corrected"]["u_K"] for l in K.NINE)
                         for k in ("sd_K", "sd_lo_K", "sd_hi_K")]
        for i, k in enumerate(("central", "lo", "hi")):
            top = max(K.NINE, key=lambda l: res[l]["windows"][w]["share_pack"][i])
            c["largest_pack_share_" + k] = [res[top]["windows"][w]["share_pack"][i], top]
        c["above_cycle"] = {"nine": sum(res[l]["windows"][w]["v_over_cycle"] > 1 + 1e-9 for l in K.NINE),
                            "all_54": sum(res[l]["windows"][w]["v_over_cycle"] > 1 + 1e-9 for l in res)}
    med54 = {w: {k: float(np.median([res[l]["windows"][w][k] for l in res])) for k in
                 ("v_over_discharge", "v_over_cycle", "heat_only_v_over_discharge")} for w in list(WINDOWS) + ["throughput"]}
    with open(os.path.join(K.ROOT, "results", "stage9_a0_forecast.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["label", "window", "sd_K", "sd_lo_K", "sd_hi_K", "v_over_discharge", "v_over_cycle", "share_median",
                    "share_median_lo", "share_median_hi", "share_pack", "share_pack_lo", "share_pack_hi"])
        w.writerows(rows)
    with open(os.path.join(K.ROOT, "results", "stage9_a0_forecast.json"), "w") as f:
        json.dump({"h_W_m2K": H, "C_J_per_K": C, "A_outer_m2": TL.A_OUTER, "median_over_54_tests": med54,
                   "counts_central_lo_hi": count,
                   "nine": {l: res[l] for l in K.NINE}}, f, indent=1)
        f.write("\n")
    for w, m in med54.items():
        print("%-13s v/v_dis %.3f  v/v_cyc %.2f  heat-only v/v_dis %.3f" % (w, m["v_over_discharge"], m["v_over_cycle"], m["heat_only_v_over_discharge"]))
    for l in K.NINE:
        print(l, "x=%.2f" % res[l]["charge_factor_anchored"], " ".join("%s %.3f[%.3f,%.3f] %.2f%%[%.2f,%.2f] p%.1f" % (
            w[:6], r["sd_K"], r["sd_lo_K"], r["sd_hi_K"], *[100 * x for x in r["share_median"]], 100 * r["share_pack"][0])
            for w, r in res[l]["windows"].items()))
    for w, c in count.items():
        print(w, c)


if __name__ == "__main__":
    main()
