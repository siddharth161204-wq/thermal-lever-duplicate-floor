#!/usr/bin/env python3
"""Stage 9, Part A0 item 9 (D155): the discharge window and the registered cycle from Stage 8's committed tables.

NOT BLIND: every number here is computed from results/stage8_laptop/main/cells.csv and tests.csv after their outcomes
were known. It is a basis of predictions_stage9.md and none of its predictions. No window but the discharge and the
registered cycle is computed, figure_series.csv is not opened, and what the two windows together imply about the rest
of the cycle is not computed cell by cell.

For all 54 tests: the four offsets over the discharge and over the cycle, with the rest correction and without it,
v_T with its interval and whether it is resolved (D152), and the share at the band's median, at every lever of the
band and at the lever measured inside packs, under the registered floor; for the nine registered modules also under
the band of floors. Writes results/stage9_a0_seen.csv (one row a test, window and correction) and .json (the nine).

Usage: python3 -I src/stage9/a0_seen.py
"""
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s9_core as K                                        # noqa: E402


def step_times():
    by = {}
    with open(os.path.join(K.ROOT, "results", "stage8_a0_columns", "processed", "steps.csv"), newline="") as f:
        for r in csv.DictReader(f):
            by.setdefault(r["label"], {})[int(r["step_index"])] = (float(r["t_start_s"]), float(r["t_end_s"]),
                                                                    abs(float(r["current_mean_A"])))
    return by


def seen(tests, cells, steps):
    """label -> window -> correction -> {o, v, u, ...} for the two windows Stage 8 committed."""
    out = {}
    for l, t in tests.items():
        cs = cells[l]
        R = np.array([float(c["rest_C"]) for c in cs])
        s = [float(c["scatter_K"]) for c in cs]
        F = float(t["F_K"])
        out[l] = {}
        for w, col, T_eff in (("discharge", "discharge_mean_rise_K", steps[l][5][1] - steps[l][5][0]),
                              ("cycle", "cycle_mean_rise_K", steps[l][8][1] - steps[l][2][0])):
            x = np.array([float(c[col]) for c in cs])
            out[l][w] = {}
            for corr, y, rr in (("corrected", x, None), ("uncorrected", x + R, R)):
                v = K.v_pop(y)
                r = K.resolution(v, K.error_sd(F, s, T_eff, rr))
                r.update({"offsets_K": K.offsets(y).tolist(), "v_T_K2": v, "warmest": int(np.argmax(y)) + 1})
                out[l][w][corr] = r
    return out


def main():
    tests, cells = K.stage8_tables()
    S, fl = K.levers(), K.floors()
    out = seen(tests, cells, step_times())
    head = ["label", "chemistry", "ageing", "cells", "window", "correction", "offset_1_K", "offset_2_K", "offset_3_K",
            "offset_4_K", "sd_K", "v_T_K2", "u_K", "v_lo_K2", "v_hi_K2", "resolved", "share_median", "share_median_lo",
            "share_median_hi", "share_band_smallest", "share_band_largest", "band_levers_at_or_above_5pct", "share_pack"]
    band_cols = sorted(set(K.WARM + K.COLD))
    rows = []
    for l in sorted(out, key=lambda x: int(tests[x]["number"])):
        b = K.band_of(tests[l]["T_C"])
        js = K.COLD if b == "cold" else K.WARM
        for w in ("discharge", "cycle"):
            for c in ("corrected", "uncorrected"):
                r = out[l][w][c]
                v, m = r["v_T_K2"], S[K.MEDIAN[b]]
                sh = {j: K.share(S[j], v) for j in js}
                r["share_median"], r["share_pack"] = K.share(m, v), K.share(S[K.PACK], v)
                r["share_median_interval"] = [K.share(m, r["v_lo_K2"]), K.share(m, r["v_hi_K2"])]
                rows.append([l, tests[l]["chemistry"], tests[l]["ageing"], " ".join(x["cell"] for x in cells[l]), w, c]
                            + [repr(x) for x in r["offsets_K"]] + [repr(r["sd_K"]), repr(v), repr(r["u_K"]),
                            repr(r["v_lo_K2"]), repr(r["v_hi_K2"]), r["resolved"], repr(r["share_median"]),
                            repr(r["share_median_interval"][0]), repr(r["share_median_interval"][1]),
                            repr(min(sh.values())), repr(max(sh.values())), sum(1 for x in sh.values() if x >= 0.05),
                            repr(r["share_pack"])] + [repr(sh[j]) if j in sh else "" for j in band_cols])
    with open(os.path.join(K.ROOT, "results", "stage9_a0_seen.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head + ["share_j%d" % j for j in band_cols])
        w.writerows(rows)
    nine = {}
    for l in K.NINE:
        b = K.band_of(tests[l]["T_C"])
        js = K.COLD if b == "cold" else K.WARM
        nine[l] = {}
        for w in ("cycle", "discharge"):
            for c in ("corrected", "uncorrected"):
                r = dict(out[l][w][c])
                v = r["v_T_K2"]
                r["share"] = {name: {"median": K.share(S[K.MEDIAN[b]], v, f["sd_e"]), "pack": K.share(S[K.PACK], v, f["sd_e"]),
                                     "band_smallest": min(K.share(S[j], v, f["sd_e"]) for j in js),
                                     "band_largest": max(K.share(S[j], v, f["sd_e"]) for j in js)}
                              for name, f in fl.items()}
                nine[l][w + "/" + c] = r
    n54 = {w + "/" + c: {"tests": 54, "resolved": sum(out[l][w][c]["resolved"] for l in out),
                         "share_median_at_or_above_5pct": sum(out[l][w][c]["share_median"] >= 0.05 for l in out),
                         "share_pack_at_or_above_5pct": sum(out[l][w][c]["share_pack"] >= 0.05 for l in out)}
           for w in ("cycle", "discharge") for c in ("corrected", "uncorrected")}
    same = sum(out[l]["cycle"]["corrected"]["warmest"] == out[l]["discharge"]["corrected"]["warmest"] for l in out)
    with open(os.path.join(K.ROOT, "results", "stage9_a0_seen.json"), "w") as f:
        json.dump({"what": "not blind: computed from Stage 8's committed tables after their outcomes were known",
                   "nine": nine, "all_54": n54, "same_warmest_cycle_and_discharge": same}, f, indent=1)
        f.write("\n")
    for l in K.NINE:
        for k in ("cycle/corrected", "discharge/corrected", "discharge/uncorrected"):
            r = nine[l][k]
            print("%-22s %-22s sd %.3f u %.3f %-5s share med %5.2f%% [%.2f, %.2f] lo/hi floor %5.2f/%5.2f KIT %5.2f band %.3f-%5.1f pack %5.2f"
                  % (l, k, r["sd_K"], r["u_K"], r["resolved"], 100 * r["share_median"], *[100 * x for x in r["share_median_interval"]],
                     *[100 * r["share"][q]["median"] for q in ("lo", "hi", "KIT")], 100 * r["share"]["point"]["band_smallest"],
                     100 * r["share"]["point"]["band_largest"], 100 * r["share_pack"]))
    print(n54, same)


if __name__ == "__main__":
    main()
