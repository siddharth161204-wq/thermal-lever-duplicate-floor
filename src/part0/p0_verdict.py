#!/usr/bin/env python3
"""Part 0 of Brief 39 (DECISIONS.md D135): the comparison and its rule, in the workspace. Post hoc throughout.

Reads the laptop part's p0_laptop.json and Stage 8's registered shares (results/stage8_tests.csv) and writes
results/part0_test32.json: Y1's capacity and resistance beside the fresh cells', the model's error on the five other
NMC tests at 25 C, the yardstick, the simulated shares with Y1 and with a fresh cell in position 4, and the verdict
by D135 (6).

Usage: python3 -I src/part0/p0_verdict.py P0_LAPTOP_JSON [--tests results/stage8_tests.csv] [--out results/part0_test32.json]
"""
import argparse
import csv
import json
import os
import statistics as stx

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RECORDED_32 = 32
CALIBRATION_TESTS = (3, 27, 28, 53, 54)           # D135 (5)
YARDSTICK_TESTS = (5, 23, 30, 52, 53)             # D135 (6): NMC, four fresh cells, 0 and 1 mOhm, test 32 left out
TEST32_CELLS = ("P20", "P11", "P17")


def summary(xs):
    xs = sorted(xs)
    return {"n": len(xs), "median": stx.median(xs), "min": xs[0], "max": xs[-1], "mean": stx.fmean(xs),
            "sd": stx.stdev(xs) if len(xs) > 1 else None}


def verdict(rec32, s_y1, s_fresh, w, e):
    """D135 (6)."""
    delta = s_fresh - s_y1
    d_y, d_f = abs(rec32 - s_y1), abs(rec32 - s_fresh)
    bar = max(w, 2.0 * e)
    if abs(delta) > bar and d_y < d_f:
        v = "Y1 in position 4"
    elif abs(delta) > bar and d_f < d_y:
        v = "a fresh cell in position 4"
    else:
        v = "not decided"
    return {"delta": delta, "d_Y1": d_y, "d_fresh": d_f, "bar": bar, "verdict": v}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("laptop")
    ap.add_argument("--tests", default=os.path.join(ROOT, "results", "stage8_tests.csv"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "part0_test32.json"))
    a = ap.parse_args(argv)
    L = json.load(open(a.laptop, encoding="utf-8"))
    rec = {int(r["test"]): r for r in csv.DictReader(open(a.tests, newline="", encoding="utf-8"))}
    share4 = {n: float(rec[n]["share_4"]) for n in rec}
    C = L["cells"]
    fresh = [c for c in C if c.startswith("P")]
    cells = {"Y1": {"Q_end_Ah": C["Y1"]["Q_end_Ah"], "R10_dis_ohm": C["Y1"]["R10_dis_ohm"],
                    "R0_dis_ohm": C["Y1"]["R0_dis_ohm"]},
             "fresh_Q_end_Ah": summary([C[c]["Q_end_Ah"] for c in fresh]),
             "fresh_R10_dis_ohm": summary([C[c]["R10_dis_ohm"] for c in fresh]),
             "fresh_R0_dis_ohm": summary([C[c]["R0_dis_ohm"] for c in fresh]),
             "pulses": {c: [C[c]["n_discharge_pulses"], C[c]["n_charge_pulses"]] for c in sorted(C)}}
    T = L["tests"]
    checks = {}
    for k, t in T.items():
        n = int(k)
        checks[k] = {"recomputed_vs_registered_max_abs": max(abs(t["recomputed_shares"][i] - float(rec[n]["share_%d" % (i + 1)]))
                                                             for i in range(4))}
    model = {}
    for n in CALIBRATION_TESTS:
        t = T[str(n)]
        model[str(n)] = {"cells": t["as_recorded"]["cells"], "simulated": t["as_recorded"]["shares"],
                         "recorded": [float(rec[n]["share_%d" % (i + 1)]) for i in range(4)],
                         "err_pos4": t["as_recorded"]["shares"][3] - share4[n],
                         "held_cell_rows": t["as_recorded"]["held_cell_rows"]}
    e = max(abs(m["err_pos4"]) for m in model.values())
    ys = [share4[n] for n in YARDSTICK_TESTS]
    w = max(ys) - min(ys)
    t32 = T[str(RECORDED_32)]
    s_y1 = t32["as_recorded"]["shares"][3]
    subs = {c: v["shares"][3] for c, v in t32["substitutes"].items()}
    s_fresh = stx.median(subs.values())
    rec32 = share4[RECORDED_32]
    out = {"label": "post hoc (D135); not a registered result",
           "cells": cells, "recompute_check": checks,
           "model_error": {"tests": model, "e_max_abs_pos4": e},
           "yardstick": {"tests": list(YARDSTICK_TESTS), "shares_pos4": ys, "w_range": w, "sd": stx.stdev(ys)},
           "test32": {"recorded_share4": rec32, "simulated_share4_Y1": s_y1,
                      "simulated_share4_fresh_median": s_fresh, "fresh_substitutes": subs,
                      "fresh_substitutes_range": [min(subs.values()), max(subs.values())],
                      "static_share4_Y1": t32["as_recorded"]["static_shares"][3],
                      "static_share4_fresh_median": stx.median(v["static_shares"][3] for v in t32["substitutes"].values()),
                      "held_cell_rows_Y1": t32["as_recorded"]["held_cell_rows"]},
           "beside_recorded_ranges": {
               "Y1_pos4_single_chemistry": summary([share4[n] for n in rec if rec[n]["cell_4"] == "Y1"
                                                    and rec[n]["chemistry"] == "NMC" and n != RECORDED_32]),
               "fresh_NMC_0_1_mohm": summary(ys)}}
    out["test32"].update(verdict(rec32, s_y1, s_fresh, w, e))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print("verdict:", out["test32"]["verdict"], "| delta %.5f, bar %.5f, d_Y1 %.5f, d_fresh %.5f" % (
        out["test32"]["delta"], out["test32"]["bar"], out["test32"]["d_Y1"], out["test32"]["d_fresh"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
