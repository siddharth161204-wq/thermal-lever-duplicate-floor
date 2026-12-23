#!/usr/bin/env python3
"""Stage 9: the README's section, the note's lines and the state document, written from templates in which every
result is a key and not a number, so that each number printed comes from a results file through this script.

The templates are src/stage9/texts/readme.md, note.md and state.md. A field reads [[key|format]] or [[table:name]].
Keys are paths into the numbers gathered here, written to results/stage9_paper_numbers.json, where every section's
`_from` names its file. What a template prints as a plain number is a constant that the brief, the predictions, SPEC or
an entry of DECISIONS.md fixes; each such constant is listed in CONSTANTS with its place, and one that is not listed
stops the check.

Usage:
  python3 -I src/stage9/s9_paper.py            (gathers the numbers and writes the three texts into their places)
  python3 -I src/stage9/s9_paper.py --check    (gathers again, renders again, asks that the three texts in place are the
                                                same to the last character, and lists every number in
                                                verification/stage9/text_trace.csv; exit 1 on any difference)
"""
import argparse
import csv
import json
import math
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "results", "stage9_paper_numbers.json")
TRACE = os.path.join(ROOT, "verification", "stage9", "text_trace.csv")
TEXTS = os.path.join(HERE, "texts")

NINE = [("T10R0", "M1_NMC_Unaged_R0_T10", "10 C, 0 mOhm"), ("T10R1", "M2_NMC_Unaged_R1_T10", "10 C, 1 mOhm"),
        ("T10R3", "M1_NMC_Unaged_R3_T10", "10 C, 3 mOhm"), ("T25R0", "M1_NMC_Unaged_R0_T25", "25 C, 0 mOhm"),
        ("T25R1", "M2_NMC_Unaged_R1_T25", "25 C, 1 mOhm"), ("T25R3", "M1_NMC_Unaged_R3_T25", "25 C, 3 mOhm"),
        ("T40R0", "M1_NMC_Unaged_R0_T40", "40 C, 0 mOhm"), ("T40R1", "M2_NMC_Unaged_R1_T40", "40 C, 1 mOhm"),
        ("T40R3", "M1_NMC_Unaged_R3_T40", "40 C, 3 mOhm")]
WIN = [("cycle", "the cycle (registered)"), ("charge_after", "the charge after the discharge"),
       ("charges", "both charges"), ("loaded", "the loaded part"), ("repeated", "the repeated cycle"),
       ("throughput_own", "the cycle by own current"), ("discharge", "the discharge")]
HEAD = {"cycle": "Cycle", "charge_after": "Charge after", "charges": "Both charges", "loaded": "Loaded part",
        "repeated": "Repeated cycle", "throughput_own": "By own current", "discharge": "Discharge"}
MED = {"10": 12, "25": 5, "40": 5}
PACK = 3
R_CHI2_95_3 = 7.814727903251179   # the 95 % point of chi-square with 3 degrees of freedom (D152 (3))

# every plain number a template may print, with the place that fixes it
CONSTANTS = {
    "D131, D156 (the share's form and the design)": [2, 3, 4, 0.80, 80, 5],
    "Brief 42; Stage 8's factorial: ambients, resistances, tests, modules, cells, positions": [10, 25, 40, 0, 1, 3, 54, 9, 39, 216],
    "Brief 42 and D156: simulated modules and experiments": [100000, 1000000, 10000, 1000],
    "D152: the interval's level": [95],
    "D153: the pairs, their resamples and percentile": [45, 100000, 95],
    "D158 (1): the registered windows computed again must equal Stage 8's to this": [1e-9],
    "D159, the pass rules of predictions_stage9.md": [0.15, 1.3, 3.5, 6, 36, 8, 45, 27, 7, 2.5, 14, 18, 0.75, 0.85, 0.90,
                                                      15, 120, 50, 12, 0.02, 1, 2, 4],
    "D154 (3), Stage 7: the mean of the packs' set points": [32.5],
    "inputs/floor.json: the floor's temperature": [35],
    "D160 (6), SPEC 8: the powers' limit in standard errors": [4.5],
}


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def rows(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def gather():
    R = j("results/stage9_results.json")
    N = {"what": "Stage 9: every number that the README's Stage 9 section, the note's Stage 9 lines and stage9_state.md "
                 "print, before rounding (src/stage9/s9_paper.py)"}
    short = {full: s for s, full, _ in NINE}

    share = {(r["label"], r["window"]): r for r in rows("results/stage9_share_all.csv")}
    nine = {(r["label"], r["window"]): r for r in rows("results/stage9_share_nine.csv")}
    windows = {(r["label"], r["window"]): r for r in rows("results/stage9_windows.csv")}
    gaps = {(r["label"], r["window"], r["lever"]): r for r in rows("results/stage9_gap_pairs.csv")}
    design = {(r["label"], r["window"], r["lever"]): r for r in rows("results/stage9_design.csv")}
    labels = list(dict.fromkeys(k[0] for k in share))
    allwin = [w for w, _ in WIN] + ["throughput_module"]

    # --- the nine modules, window by window
    N["m"] = {"_from": "results/stage9_share_nine.csv, stage9_windows.csv, stage9_gap_pairs.csv and stage9_design.csv"}
    for s, full, _ in NINE:
        N["m"][s] = {}
        for w in allwin:
            r, x = nine[full, w], windows[full, w]
            d = {"registered": float(r["stage8_registered_share"]), "sd_K": float(r["sd_K"]), "u_K": float(x["cor_u_K"]),
                 "resolved": r["resolved"] == "True", "share": float(r["point_median"]),
                 "tc_lo": float(r["point_median_lo"]), "tc_hi": float(r["point_median_hi"]),
                 "pack": float(r["point_pack"]), "small": float(r["point_band_smallest"]),
                 "large": float(r["point_band_largest"]), "lo": float(r["lo_median"]), "hi": float(r["hi_median"]),
                 "KIT": float(r["KIT_median"]), "uncorrected": float(r["uncorrected_point_median"])}
            for lev in ("median", "pack"):
                g, q = gaps[full, w, lev], design[full, w, lev]
                d[lev + "_"] = {"gap": float(g["median_gap_diff_points"]), "gap_se": float(g["median_gap_diff_points_mcse"]),
                                "pairs": int(g["pairs_needed"]), "pairs_se": float(g["pairs_needed_mcse"]),
                                "N": int(q["modules_within"]), "pair_modules": int(q["modules_pair_design"]),
                                "ratio": float(q["ratio"]),
                                "power": float(q["power_simulated"]) if q["power_simulated"] else None}
            jm = MED[full.split("_T")[1]]
            for fl in ("lo", "hi", "KIT"):
                d["N_" + fl] = R[f"t/{full}/{w}/cor/within/{fl}/{jm}/N"]
            N["m"][s][w] = d

    # --- each window over the nine and over the 54
    N["w"] = {"_from": "results/stage9_share_all.csv, stage9_windows.csv, stage9_gap_pairs.csv and stage9_design.csv"}
    med = {}
    for w in allwin:
        M = {s: N["m"][s][w] for s, _, _ in NINE}
        A = [share[l, w] for l in labels]
        W = [windows[l, w] for l in labels]
        top = max(M, key=lambda s: M[s]["share"])
        d = {"length_s": statistics.median(float(x["length_s"]) for x in W),
             "sd_min": min(v["sd_K"] for v in M.values()), "sd_max": max(v["sd_K"] for v in M.values()),
             "resolved_nine": sum(v["resolved"] for v in M.values()),
             "resolved_54": sum(x["cor_resolved"] == "True" for x in W),
             "uncorrected_resolved_54": sum(x["unc_resolved"] == "True" for x in W),
             "above_error_54": sum(float(x["cor_v_less_noise_K2"]) > 0 for x in W),
             "above_error_nine": sum(float(windows[f, w]["cor_v_less_noise_K2"]) > 0 for _, f, _ in NINE),
             "share_min": min(v["share"] for v in M.values()), "share_max": max(v["share"] for v in M.values()),
             "below5_nine": sum(v["share"] < 0.05 for v in M.values()),
             "atleast5_nine": sum(v["share"] >= 0.05 for v in M.values()),
             "atleast5_54": sum(float(a["point_median"]) >= 0.05 for a in A),
             "atleast5_54_unresolved": sum(float(a["point_median"]) >= 0.05 and a["resolved"] != "True" for a in A),
             "atleast5_54_not10C": sum(float(a["point_median"]) >= 0.05 and a["ambient_C"] != "10" for a in A),
             "tc_reaches5_nine": sum(v["tc_hi"] >= 0.05 for v in M.values()),
             "atleast5_nine_pack": sum(v["pack"] >= 0.05 for v in M.values()),
             "atleast5_54_pack": sum(float(a["point_pack"]) >= 0.05 for a in A),
             "largest54": max(float(a["point_median"]) for a in A),
             "pack_min": min(v["pack"] for v in M.values()), "pack_max": max(v["pack"] for v in M.values()),
             "small_max": max(v["small"] for v in M.values()), "large_max": max(v["large"] for v in M.values()),
             "lo_max": max(v["lo"] for v in M.values()), "hi_max": max(v["hi"] for v in M.values()),
             "KIT_max": max(v["KIT"] for v in M.values()),
             "below5_lo": sum(v["lo"] < 0.05 for v in M.values()), "below5_hi": sum(v["hi"] < 0.05 for v in M.values()),
             "below5_KIT": sum(v["KIT"] < 0.05 for v in M.values()),
             "uncorrected_max": max(v["uncorrected"] for v in M.values())}
        vc = [float(windows[l, w]["cor_v_T_K2"]) / float(windows[l, "cycle"]["cor_v_T_K2"]) for l in labels]
        vd = [float(windows[l, w]["cor_v_T_K2"]) / float(windows[l, "discharge"]["cor_v_T_K2"]) for l in labels]
        d["v_over_cycle"], d["v_over_discharge"] = statistics.median(vc), statistics.median(vd)
        d["same_warmest_nine"] = sum(windows[f, w]["cor_warmest"] == windows[f, "discharge"]["cor_warmest"] for _, f, _ in NINE)
        for lev in ("median", "pack"):
            v = {s: M[s][lev + "_"] for s in M}
            big = max(v, key=lambda s: v[s]["gap"])
            few, many = min(v, key=lambda s: v[s]["pairs"]), max(v, key=lambda s: v[s]["pairs"])
            d[lev + "_"] = {"gap": v[big]["gap"], "gap_se": v[big]["gap_se"], "pairs_min": v[few]["pairs"],
                            "pairs_min_se": v[few]["pairs_se"], "pairs_max": v[many]["pairs"], "pairs_max_se": v[many]["pairs_se"],
                            "N_min": min(x["N"] for x in v.values()), "N_max": max(x["N"] for x in v.values()),
                            "pair_modules_min": min(x["pair_modules"] for x in v.values()),
                            "pair_modules_max": max(x["pair_modules"] for x in v.values()),
                            "ratio_min": min(x["ratio"] for x in v.values()), "ratio_max": max(x["ratio"] for x in v.values()),
                            "largest_gap_in": big, "fewest_pairs_in": few, "most_pairs_in": many}
        d["largest_share_in"] = top
        N["w"][w] = d

    # --- over the windows
    M = N["m"]
    ws = [w for w, _ in WIN]
    odds = lambda p: p / (1 - p)
    N["over"] = {
        "_from": "results/stage9_share_nine.csv, stage9_windows.csv and stage9_design.csv; share over (1 - share) is "
                 "s^2 v_T / (sd(e)^2 / 2), a product of the window's, the lever's and the floor's parts",
        "share_min": min(M[s][w]["share"] for s in M if s != "_from" for w in ws),
        "share_max": max(M[s][w]["share"] for s in M if s != "_from" for w in ws),
        "u_min": min(M[s][w]["u_K"] for s in M if s != "_from" for w in ws),
        "u_max": max(M[s][w]["u_K"] for s in M if s != "_from" for w in ws),
        "gap_share_max": max(float(g["share_simulated_mcse"]) for g in gaps.values()),
        "power_min": min(float(q["power_simulated"]) for q in design.values() if q["power_simulated"]),
        "power_max": max(float(q["power_simulated"]) for q in design.values() if q["power_simulated"]),
        "power_n": sum(1 for q in design.values() if q["power_simulated"]),
        "power_max_N": max(q["modules_within"] and int(q["modules_within"]) for q in design.values() if q["power_simulated"]),
        "ratio_min_median": min(M[s][w]["median_"]["ratio"] for s in M if s != "_from" for w in ws),
        "ratio_min_repeated": min(M[s]["repeated"]["median_"]["ratio"] for s in M if s != "_from"),
        "own_below_module_R3": sum(float(windows[l, "throughput_own"]["cor_v_T_K2"]) < float(windows[l, "throughput_module"]["cor_v_T_K2"])
                                   for l in labels if "_R3_" in l),
        "own_rest_part_max": max(v for k, v in R.items() if "/throughput_own/c/" in k and k.endswith("/rest_part"))}
    fold = {}
    for s in [x for x in M if x != "_from"]:
        o = [odds(M[s][w]["share"]) for w in ws]
        fold[s] = {"window": max(o) / min(o), "lever": odds(M[s]["repeated"]["large"]) / odds(M[s]["repeated"]["small"]),
                   "floor_interval": odds(M[s]["repeated"]["lo"]) / odds(M[s]["repeated"]["hi"]),
                   "floor_all": odds(M[s]["repeated"]["lo"]) / odds(M[s]["repeated"]["KIT"])}
    N["fold"] = {"_from": "as `over`; the largest over the smallest share/(1 - share), one input moved at a time", **fold,
                 "window_min": min(v["window"] for v in fold.values()), "window_max": max(v["window"] for v in fold.values()),
                 "lever_cold": fold["T10R3"]["lever"], "lever_warm": fold["T25R0"]["lever"],
                 "floor_interval": fold["T10R3"]["floor_interval"], "floor_all": fold["T10R3"]["floor_all"]}

    # --- the levers
    lv = {int(r["j"]): float(r["s_pct_per_K"]) for r in rows("results/stage7_partC_levers.csv")}
    cur = {(r["band"], r["lever"]): float(r["s_pct_per_K"]) for r in rows("results/stage9_curve.csv")}
    N["lever"] = {"_from": "results/stage7_partC_levers.csv and results/stage9_curve.csv", "warm_median": lv[5], "cold_median": lv[12],
                  "pack": float(gaps[NINE[0][1], "cycle", "pack"]["s_pct_per_K"]),
                  **{f"{b}_{l}": v for (b, l), v in cur.items()}}

    # --- the floor
    F = j("results/stage9_floor.json")
    N["floor"] = {"_from": "results/stage9_floor.json", **{k: v for k, v in F.items() if k != "record"}}
    N["pairs45"] = {"_from": "results/stage9_floor_pairs.csv",
                    "d": [float(r["pair_difference"]) for r in rows("results/stage9_floor_pairs.csv")]}

    # --- the predictions
    SC = j("results/stage9_scorecard.json")
    N["P"] = {"_from": "results/stage9_results.json", **{k[2:].replace("/", "."): v for k, v in R.items() if k.startswith("P/")}}
    N["P"]["held"] = sum(v["verdict"] == "holds" for v in SC["registered"].values())
    N["P"]["failed"] = sum(v["verdict"] == "fails" for v in SC["registered"].values())
    N["P"]["n"] = len(SC["registered"])
    N["P"]["agree"] = sum(v["verdict"] == v["independent"] for v in SC["registered"].values())
    N["verdict"] = {"_from": "results/stage9_scorecard.json",
                    **{k: {"holds": "Held", "fails": "Failed"}[v["verdict"]] for k, v in SC["registered"].items()}}

    # --- the forecast of D157, for the comparison with what was measured
    fc = j("results/stage9_a0_forecast.json")["median_over_54_tests"]
    N["forecast"] = {"_from": "results/stage9_a0_forecast.json (D157 (3)), medians over the 54 tests",
                     **{w: fc[w]["v_over_cycle"] for w in ("charge_after", "charges", "loaded", "repeated", "throughput")}}
    N["forecast"]["loaded_T10R3"] = j("results/stage9_a0_forecast.json")["nine"][NINE[2][1]]["windows"]["loaded"]["share_median"][0]

    # --- the comparison and the runs
    C = j("verification/stage9/v_compare9_report.json")
    txt = open(os.path.join(ROOT, "verification", "stage9", "v_compare9.txt")).read()
    N["compare"] = {"_from": "verification/stage9/v_compare9_report.json", **C["compared"], "total": sum(C["compared"].values()),
                    "failed": len(C["failed"]), "replicates": len(C["judged_by_replicates"]),
                    "not_compared": len(C["listed_not_compared"]), "only_main": len(C["only_in_main"]),
                    "only_independent": len(C["only_in_independent"])}
    assert f"compared: {N['compare']['total']}" in txt and f"failed: {N['compare']['failed']};" in txt
    N["push"] = {"_from": "verification/stage9/push_times.json", **j("verification/stage9/push_times.json")}

    N["const_1_3977"] = math.sqrt(R_CHI2_95_3 / 4)

    # --- the positions
    t8 = [share[l, "cycle"] for l in labels]
    cells = [c for r in t8 for c in r["cells"].split()]
    N["cells"] = {"_from": "results/stage9_share_all.csv (the cells of results/stage8_tests.csv)", "positions": len(cells), "cells": len(set(cells))}
    N["settled"] = {"_from": "results/stage9_results.json",
                    "tests": sum(R[f"t/{l}/settled_rises"] for l in labels), "nine": sum(R[f"t/{f}/settled_rises"] for _, f, _ in NINE)}
    N["top54"] = {"_from": "results/stage9_share_all.csv", **{
        w: [{"label": a["label"], "share": float(a["point_median"])} for a in
            sorted((share[l, w] for l in labels), key=lambda a: -float(a["point_median"])) if float(a["point_median"]) >= 0.05]
        for w in ws}}
    return N


# ---------------------------------------------------------------- formats
def sig(x, n):
    if x == 0:
        return "0"
    d = max(0, n - 1 - math.floor(math.log10(abs(x))))
    t = f"{x:.{d}f}"
    if len(t.replace(".", "").replace("-", "").lstrip("0")) > n and d:
        t = f"{x:.{d - 1}f}"
    return t


def fmt(v, f):
    if f == "s":
        return str(v)
    if f == "sh":                      # a share in per cent: two decimals from 1 %, two significant figures below
        p = 100 * v
        return "0" if p == 0 else (f"{p:.2f}" if p >= 0.995 else sig(p, 2))
    if f == "n":
        return f"{int(round(v)):,}"
    if f == "se":                      # a count's standard error: whole, or decimals below ten
        return f"{int(round(v)):,}" if v >= 9.5 else f"{v:.1f}" if v >= 0.95 else f"{v:.2f}"
    if f == "w":                       # a small count in words
        return ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")[v]
    if f == "W":
        return fmt(v, "w").capitalize()
    if f.startswith("p"):
        return f"{100 * v:.{int(f[1:])}f}"
    if f.startswith("+"):
        return f"{v:+.{int(f[1:])}f}"
    if f.startswith("d"):
        return f"{v:.{int(f[1:])}f}"
    if f.startswith("g"):
        return sig(v, int(f[1:]))
    if f == "time":
        return v[11:19]
    raise ValueError(f)


def get(N, path):
    o = N
    parts = path.split("/")
    for i, p in enumerate(parts):
        if isinstance(o, list):
            o = o[int(p)]
        else:
            o = o[p]
    return o


# ---------------------------------------------------------------- tables
def table(N, name):
    """The lines of a table and the keys behind its cells."""
    keys = []

    def c(path, f):
        v = get(N, path)
        t = fmt(v, f)
        keys.append((path, f, t))
        return t
    ws = [w for w, _ in WIN]
    out = []
    if name == "windows":
        out.append("| Window | Length (s, median) | sd of the four offsets in the nine (K) | Resolved, of 9 and of 54 | v_T over the cycle's, median of 54 | Share in the nine at the band's median (%) | At or above 5 %, of 9 and of 54 | Largest share at the lever from packs (%) |")
        out.append("|--|--|--|--|--|--|--|--|")
        for w, t in WIN:
            b = f"w/{w}/"
            out.append(f"| {t[0].upper() + t[1:]} | {c(b + 'length_s', 'n')} | {c(b + 'sd_min', 'd3')} to {c(b + 'sd_max', 'd3')} | "
                       f"{c(b + 'resolved_nine', 'n')} and {c(b + 'resolved_54', 'n')} | {c(b + 'v_over_cycle', 'd2')} | "
                       f"{c(b + 'share_min', 'sh')} to {c(b + 'share_max', 'sh')} | {c(b + 'atleast5_nine', 'n')} and {c(b + 'atleast5_54', 'n')} | "
                       f"{c(b + 'pack_max', 'sh')} |")
    elif name in ("nine_median", "nine_pack"):
        key = "share" if name == "nine_median" else "pack"
        out.append("| Module | Stage 8, registered | " + " | ".join(HEAD[w] for w in ws) + " |")
        out.append("|--|--|" + "--|" * len(ws))
        for s, _, t in NINE:
            out.append(f"| {t} | {c(f'm/{s}/cycle/registered', 'sh')} | " + " | ".join(
                c(f"m/{s}/{w}/{key}", "sh") + ("" if N["m"][s][w]["resolved"] else " u") for w in ws) + " |")
    elif name == "bands":
        out.append("| Window | Floor at its point | Floor, lower end | Floor, upper end | KIT floor | Smallest lever of the band | Largest lever | Lever from packs | Below 5 % of the nine: point, lower, upper, KIT |")
        out.append("|--|--|--|--|--|--|--|--|--|")
        for w, t in WIN:
            b = f"w/{w}/"
            out.append(f"| {t[0].upper() + t[1:]} | " + " | ".join(c(b + k, "sh") for k in
                       ("share_max", "lo_max", "hi_max", "KIT_max", "small_max", "large_max", "pack_max"))
                       + " | " + ", ".join(c(b + k, "n") for k in ("below5_nine", "below5_lo", "below5_hi", "below5_KIT")) + " |")
    elif name == "gaps":
        out.append("| Window | Largest rise of the median gap (points), band's median | Pairs needed, fewest and most | Largest rise, lever from packs | Pairs needed, fewest and most |")
        out.append("|--|--|--|--|--|")
        for w, t in WIN:
            cells = []
            for lev in ("median_", "pack_"):
                b = f"w/{w}/{lev}/"
                cells.append(f"{c(b + 'gap', 'd3')} ({c(b + 'gap_se', 'd3')})")
                cells.append(f"{c(b + 'pairs_min', 'n')} ({c(b + 'pairs_min_se', 'se')}) and {c(b + 'pairs_max', 'n')} ({c(b + 'pairs_max_se', 'se')})")
            out.append(f"| {t[0].upper() + t[1:]} | " + " | ".join(cells) + " |")
    elif name == "design":
        use = ["cycle", "charges", "repeated", "throughput_own", "discharge"]
        out.append("| Module | " + " | ".join(HEAD[w] for w in use) + " |")
        out.append("|--|" + "--|" * len(use))
        for s, _, t in NINE:
            out.append(f"| {t} | " + " | ".join(
                f"{c(f'm/{s}/{w}/median_/N', 'n')}; {c(f'm/{s}/{w}/median_/pair_modules', 'n')}" for w in use) + " |")
    elif name == "floor":
        out.append("| Pair difference of 45 duplicate pairs | Recomputed | 95 % interval, 100,000 resamples | Archived value |")
        out.append("|--|--|--|--|")
        for k, t in (("mean", "Mean"), ("median", "Median"), ("p95", "95th percentile")):
            out.append(f"| {t} | {c(f'floor/point/{k}', 'p4')} % | {c(f'floor/bootstrap/ci95/{k}/0', 'p3')} to {c(f'floor/bootstrap/ci95/{k}/1', 'p3')} % | {c(f'floor/archived/{k}', 'p4')} % |")
        out.append(f"| Root mean square | {c('floor/point/rms', 'p4')} % | {c('floor/bootstrap/ci95/rms/0', 'p3')} to {c('floor/bootstrap/ci95/rms/1', 'p3')} % | not archived |")
        out.append(f"| sd(e) of D61's shape, from the mean and the 95th percentile | {c('floor/shape_D61/sd_e', 'd6')} | {c('floor/band/sd_e_lo', 'd6')} to {c('floor/band/sd_e_hi', 'd6')}, the root mean square's | {c('floor/shape_D61/sd_e_registered', 'd6')} |")
        out.append(f"| Median first-to-last gap of four cells from the floor alone, that shape | {c('floor/four_cells_from_the_floor_alone/log_normal_shape/median_gap', 'p3')} % | standard error {c('floor/four_cells_from_the_floor_alone/log_normal_shape/mcse', 'p3')} | |")
        out.append(f"| The same, normal deviations of the same mean square | {c('floor/four_cells_from_the_floor_alone/normal_same_mean_square/median_gap', 'p3')} % | standard error {c('floor/four_cells_from_the_floor_alone/normal_same_mean_square/mcse', 'p3')} | |")
    elif name == "pairs45":
        out.append(", ".join(c(f"pairs45/d/{i}", "p3") for i in range(len(N["pairs45"]["d"]))))
    elif name == "state":
        out.append("| Registered module | Stage 8's share, over the cycle (%) | Range over the seven windows (%) | Repeated cycle (%) | Discharge (%) | Repeated cycle, lever from packs (%) | Modules for the within-module design, repeated cycle and discharge | Modules for the pair design, the same |")
        out.append("|--|--|--|--|--|--|--|--|")
        for s, _, t in NINE:
            lo = min(ws, key=lambda w: N["m"][s][w]["share"])
            hi = max(ws, key=lambda w: N["m"][s][w]["share"])
            u = lambda w: "" if N["m"][s][w]["resolved"] else " u"
            out.append(f"| {t} | {c(f'm/{s}/cycle/registered', 'sh')} u | {c(f'm/{s}/{lo}/share', 'sh')} to {c(f'm/{s}/{hi}/share', 'sh')} | "
                       f"{c(f'm/{s}/repeated/share', 'sh')}{u('repeated')} | {c(f'm/{s}/discharge/share', 'sh')}{u('discharge')} | {c(f'm/{s}/repeated/pack', 'sh')}{u('repeated')} | "
                       f"{c(f'm/{s}/repeated/median_/N', 'n')} and {c(f'm/{s}/discharge/median_/N', 'n')} | "
                       f"{c(f'm/{s}/repeated/median_/pair_modules', 'n')} and {c(f'm/{s}/discharge/median_/pair_modules', 'n')} |")
    else:
        raise KeyError(name)
    return out, keys


FIELD = re.compile(r"\[\[([^\]]+)\]\]")


def render(N, name):
    """The rendered text, and one trace row for each field and each constant."""
    lines, trace = [], []
    for raw in open(os.path.join(TEXTS, name), encoding="utf-8").read().split("\n"):
        m = re.fullmatch(r"\[\[table:(\w+)\]\]", raw.strip())
        if m:
            t, keys = table(N, m.group(1))
            trace += [(len(lines) + 1, shown, "result", k, src(N, k)) for k, f, shown in keys]
            lines += t
            continue
        ln = len(lines) + 1

        def one(mm):
            inner = mm.group(1)
            if inner.startswith("table:"):
                t, keys = table(N, inner[6:])
                assert len(t) == 1
                trace.extend((ln, shown, "result", k, src(N, k)) for k, f, shown in keys)
                return t[0]
            path, f = inner.split("|")
            shown = fmt(get(N, path), f)
            trace.append((ln, shown, "result", path, src(N, path)))
            return shown
        plain = FIELD.sub(lambda mm: " ", raw)
        for tok, kind, note in literals(plain):
            trace.append((ln, tok, kind, "", note))
        lines.append(FIELD.sub(one, raw))
    return "\n".join(lines), trace


def src(N, path):
    if path == "const_1_3977":
        return "D152 (3): the root of a quarter of 7.8147"
    top = N[path.split("/")[0]]
    return top.get("_from", "") if isinstance(top, dict) else ""


NAMES = [
    ("code", r"`[^`]*`"), ("markup", r"!\[[^\]]*\]\([^)]*\)(?:\{[^}]*\})?"), ("link", r"\]\([^)]*\)"), ("url", r"https?://\S+"),
    ("doi", r"doi:10\.\d{4,}/[^\s,;)]+"), ("citation", r"Data in Brief 53, 110227, 2024|Nature Energy 2025"),
    ("date", r"\b\d{1,2} December 2026\b"), ("licence", r"\bCC BY 4\.0\b"), ("hash_name", r"\bSHA-256\b"),
    ("cell_type", r"\bINR18650HG2\b|\bSLPB11543140H5\b|\b21700\b"),
    ("rate", r"\b\d+(?:\.\d+)?C(?:/\d+(?:\.\d+)?C)?\b"), ("range_soc", r"\b0-100 %"),
    ("stage", r"\bStages? \d+(?:(?:, \d+)* (?:and|to) \d+)?(?:'s)?\b|\bBrief \d+\b"), ("figure", r"\bFigure \d+\b"),
    ("entry", r"\bD\d+\b(?: \(\d+\))?|\bP\d+\b(?: \([a-d]\))?|\bprediction \d+\b"), ("subitem", r"\((?:\d{1,2}|[a-f](?:, [a-f])*)\)"),
    ("section", r"\bSPEC \d+(?:\.\d+)?\b|\bitems? \d+(?:(?:, \d+)* and \d+)?\b"), ("power2", r"\^2\b"),
    ("test", r"\bM[12]_\w+\b"), ("identifier", r"\b[A-Za-z_]+\d\w*\b"), ("list_number", r"^\d\. "),
]
NUMBER = re.compile(r"(?<![\w.])[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:e-?\d+)?(?!\w)")


def literals(s):
    out = []
    allowed = {}
    for place, vals in CONSTANTS.items():
        for v in vals:
            allowed.setdefault(round(float(v), 12), place)
    shas = {v["short"]: k for k, v in j("verification/stage9/push_times.json")["commits"].items()}
    for kind, rx in NAMES:
        for m in re.finditer(rx, s):
            note = ""
            if kind == "code" and re.fullmatch(r"`[0-9a-f]{7,64}`", m.group(0)):
                note = "a commit in push_times.json" if m.group(0).strip("`") in shas else "NOT FOUND"
            out.append((m.group(0), "name: " + kind, note))
        s = re.sub(rx, lambda m: " " * len(m.group(0)), s)
    for m in NUMBER.finditer(s):
        x = round(abs(float(m.group(0).replace(",", ""))), 12)
        out.append((m.group(0), "constant", allowed.get(x, "NOT FOUND")))
    return out


# ---------------------------------------------------------------- the places of the texts
def place(path, heading, text, before, write):
    """The section of `path` that starts at `heading`; written in place, or put before the line `before`."""
    p = os.path.join(ROOT, path)
    t = open(p, encoding="utf-8").read().split("\n")
    at = [i for i, s in enumerate(t) if s.startswith(heading)]
    if at:
        a = at[0]
        b = next((i for i in range(a + 1, len(t)) if t[i].startswith("## ")), len(t))
        old = "\n".join(t[a:b]).rstrip("\n")
    else:
        old = None
        a = b = next(i for i, s in enumerate(t) if s.startswith(before)) if before else len(t)
    if write:
        body = text.rstrip("\n").split("\n") + ([""] if (b < len(t) or before) else [""])
        if not at and not before:
            while t and t[-1] == "":
                t.pop()
            t.append("")
            a = b = len(t)
        new = "\n".join(t[:a] + body + t[b:])
        open(p, "w", encoding="utf-8").write(new.rstrip("\n") + "\n")
    return old


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    N = gather()
    if not a.check:
        with open(OUT, "w") as f:
            json.dump(N, f, indent=1)
            f.write("\n")
    else:
        same = json.load(open(OUT)) == json.loads(json.dumps(N))
        print("results/stage9_paper_numbers.json is what the results give:", same)
    ok = True
    trace = []
    for name, path, heading, before in (("readme.md", "README.md", "## Stage 9", "## Pre-registration"),
                                        ("note.md", "note/thermal_lever_note.md", "## Stage 9", None),
                                        ("state.md", "stage9_state.md", None, None)):
        text, tr = render(N, name)
        trace += [(path,) + r for r in tr]
        if heading:
            old = place(path, heading, text, before, not a.check)
        else:
            p = os.path.join(ROOT, path)
            old = open(p, encoding="utf-8").read().rstrip("\n") if os.path.exists(p) else None
            if not a.check:
                open(p, "w", encoding="utf-8").write(text.rstrip("\n") + "\n")
        if a.check:
            eq = old == text.rstrip("\n")
            ok &= eq
            print(f"{path}: the text in place is what the template and the results give: {eq}")
    if a.check:
        ok &= same
        with open(TRACE, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["text", "line_in_section", "as_printed", "kind", "key in results/stage9_paper_numbers.json", "file, or the place that fixes the constant"])
            w.writerows(trace)
    miss = [r for r in trace if "NOT FOUND" in r[-1] or (r[3] == "result" and not r[-1])]
    print(f"fields from results: {sum(r[3] == 'result' for r in trace)}; constants: {sum(r[3] == 'constant' for r in trace)}; "
          f"names: {sum(r[3].startswith('name') for r in trace)}; not found: {len(miss)}")
    for r in miss:
        print("  NOT FOUND", r)
    if a.check:
        sys.exit(0 if ok and not miss else 1)


if __name__ == "__main__":
    main()
