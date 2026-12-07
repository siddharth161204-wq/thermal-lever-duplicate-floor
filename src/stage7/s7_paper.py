#!/usr/bin/env python3
"""Stage 7: every number that the README's Stage 7 section, the note's Stage 7 lines and the state document quote,
gathered from the results files, and the mechanical trace of the two texts (DECISIONS.md D113 (5)).

Writes results/stage7_paper_numbers.json: each quoted number in the unit it is printed in (% per K, %, K, cycles, Ah,
pairs), under a key whose section names the file it comes from (`_from`). The section `sources` holds what the papers,
the dataset and the decisions print, each with its place; `posthoc` holds the readings of D112 (4) and D113.

With --check it also reads README.md's Stage 7 section (from its heading to the next heading of the same level) and the
Stage 7 section of note/thermal_lever_note.md, takes every number out of them and finds each among the gathered
numbers at the precision printed (magnitudes are compared, the sign being read from the words around it), writing
verification/stage7/text_trace.csv (text, line, the number as printed, the keys it matches). Names are taken out first
and listed in the trace as names: cells (B1103), positions (B1), packs (P32.5/-25.0), decisions, predictions and checks
(D112, P5, V2), stages, figures, rates and protocols (2C, C/3, 0.33/0.33C, 10-90 %), cell types (SLPB11543140H5),
versions, DOIs, links, citations, code spans (file names) and sub-items such as (5). Commits are checked against
verification/stage7/push_times.json, the times of day against the same record, and the SHA-256 printed for
predictions_stage7.md against the file at its commit. Any number that is neither gathered nor a listed literal is
printed, and the check exits 1.

Usage:
  python3 -I src/stage7/s7_paper.py            (writes results/stage7_paper_numbers.json)
  python3 -I src/stage7/s7_paper.py --check    (and the trace of the README and the note)
"""
import argparse
import csv
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "results", "stage7_paper_numbers.json")
TRACE = os.path.join(ROOT, "verification", "stage7", "text_trace.csv")
HELD = ["P32.5/+25.0", "P32.5/-25.0", "P32.5/-12.5"]
UNIFORM = ["P20.0/0.0", "P32.5/0.0", "P45.0/0.0"]


def j(rel):
    with open(os.path.join(ROOT, rel)) as f:
        return json.load(f)


def ci(q):
    return [q["ci95"][0], q["ci95"][1]]


def pct(x):
    return 100.0 * x


def gather():
    A = j("results/stage7_partA.json")
    B = j("results/stage7_partB.json")
    C = j("results/stage7_partC.json")
    S = j("results/stage7_scorecard.json")
    P0 = j("results/stage7_a0_power.json")
    V3 = j("verification/stage7/v3.json")
    V6 = j("verification/stage7/v6.json")
    V7 = j("verification/stage7/v7.json")
    W1 = j("verification/stage7/v2_attempt1.json")
    W2 = j("verification/stage7/v2_attempt2.json")
    REP = j("verification/stage7/v2_replicates.json")
    IND = j("verification/stage7/independent/ind7_results.json")
    PT = j("verification/stage7/push_times.json")
    with open(os.path.join(ROOT, "results", "stage7_cells.csv")) as f:
        cells = list(csv.DictReader(f))
    out = {"what": "Stage 7: every number the README's Stage 7 section, the note's Stage 7 lines and the state document "
                   "quote, in the unit printed (DECISIONS.md D113 (5))"}

    # --- commits and times
    out["commits"] = {"_from": "verification/stage7/push_times.json (git and GitHub's activity record)",
                      **{k: {"short": v["short"], "sha": v["sha"], "committed_utc": v["committed_utc"],
                             "pushed_utc": v["pushed_utc"]} for k, v in PT["commits"].items()},
                      "predictions_sha256": PT["predictions_sha256_at_commit"],
                      "predictions_unchanged_since": PT["predictions_sha256_at_commit"] == PT["predictions_sha256_now"]}

    # --- what the sources print (with places)
    out["sources"] = {
        "_from": "inputs/naylor2024/SOURCES.md, inputs/fasolato2025/SOURCES.md, DECISIONS.md D100 to D110 (each value's place below)",
        "naylor": {"cells": 12, "packs": 6, "cells_per_pack": 2, "nominal_Ah": 5, "cycles_per_pack": 2000,
                   "check_interval_cycles": 125, "checks": 17, "first_check_cycle": 0, "check_temperature_C": 20,
                   "set_points_C": [20.0, 32.5, 45.0, 38.8, 26.3], "held_mean_C": 32.5, "held_dT_K": [25.0, 25.0, 12.5],
                   "plate_hold_C": 0.10, "plate_centre_to_edge_C_at_20C": 0.82, "plate_centre_to_edge_C_at_45C": 1.26,
                   "pause_months": 3, "pause_storage_below_C": 10, "year": 2024, "volume": 3, "article": 2,
                   "_places": "paper pp. 3 and 4, Table 1; Supplementary pp. 4 and 6 (SOURCES.md items 1 to 6, 'The pause')"},
        "fasolato": {"cells": 4, "cycles_simulated": 500, "ambient_C": 25, "spread_before_C": 0.471, "spread_after_C": 0.227,
                     "energy_loss_change_pct": 5.2, "E_lost_pct": [-7.83, -7.42], "sei_spread_change_pct": 60.9,
                     "capacity_Ah": 4.85, "year": 2025, "volume": 129, "article": 116942, "cell_format": 21700,
                     "_places": "pp. 3, 7, 9, 10 and 12 (SOURCES.md items 1 to 6)"},
        "d110_first_cycles_counted": 28,
        "rules": {"_places": "DECISIONS.md D103, D105, D107, D108, D109",
                  "interval_pct": 95, "z": 1.96, "t3_registered": 3.182, "alpha_pct": 5, "power_pct": 80,
                  "v1_tolerance_Ah": 1e-9, "v2_relative": 1e-9, "v2_sd": 3, "v5_pct": 15, "v7_share_pct": 2,
                  "v7_share_above_pct": 1, "v7_power": [0.75, 0.85], "p3_beta": [0.75, 1.33], "p6_ratio": [0.9, 1.4],
                  "p7_share_pct": 5, "p7_gap_points": 1, "p7_pairs": 1000, "p7_rate_pct": 0.1,
                  "geslin_cells_cycled_at_C": 35, "v6_case_ambient_C": 35, "chance_all_three_same_sign": "1 in 8",
                  "beta_reference_values": [0, 1]},
    }
    try:
        from scipy import stats
        out["sources"]["rules"]["t3_exact"] = float(stats.t.ppf(0.975, 3))
    except Exception:                                   # scipy is in requirements.txt; the value is 3.182446305284263
        out["sources"]["rules"]["t3_exact"] = 3.182446305284263

    # --- Part A: the data, the cells
    v1 = A["v1"]
    steps = []
    for pk, rec in v1["packs"].items():
        for col in ("col2", "col3"):
            v = rec[f"tot_cumsum_{col}_min_step_Ah"]
            if v < 0:
                steps.append(v)
    out["data"] = {"_from": "results/stage7_partA.json (v1)",
                   "files_matching_manifest": sum(1 for f in v1["files"].values() if f["matches_manifest"]),
                   "negative_steps": len(steps), "largest_fall_Ah": -min(steps),
                   "ah_break_max_dev_Ah": max(r["ah_break_max_abs_dev_Ah"] for r in v1["packs"].values())}
    rows = []
    for c in cells:
        rows.append({"pack": c["pack"], "cell": c["cell"], "position": c["position"], "T_C": float(c["T"]),
                     "L_cycles": float(c["L_cycles"]), "L_Ah": float(c["L_Ah"]),
                     "loss_final_pct": pct(float(c["loss_final"])), "loss_125_pct": pct(float(c["loss_1"])),
                     "throughput_Ah": float(c["A_2000_Ah"])})
    out["cells"] = {"_from": "results/stage7_cells.csv", "rows": rows}
    lossf = [r["loss_final_pct"] for r in rows]
    loss1 = [r["loss_125_pct"] for r in rows]
    Ls = [r["L_cycles"] for r in rows]
    out["lifetimes"] = {"_from": "results/stage7_partA.json, results/stage7_cells.csv",
                        "c_pct": pct(A["c"]), "smallest_final_loss_pct": pct(A["m"]), "smallest_final_loss_cell": A["m_cell"],
                        "fallback_used": A["fallback_used"], "L_min": min(Ls), "L_max": max(Ls),
                        "loss_125_min_pct": min(loss1), "loss_125_max_pct": max(loss1),
                        "loss_125_min_cell": rows[loss1.index(min(loss1))]["cell"],
                        "loss_125_max_cell": rows[loss1.index(max(loss1))]["cell"],
                        "loss_final_min_pct": min(lossf), "loss_final_max_pct": max(lossf)}

    # --- Part A: levers (registered and side forms)
    def forms(block):
        pt, q = block["point"], block["bootstrap"]["q"]
        keys = ["s1", "s2", "s_b", "s_w", "beta", "s_pf", "tau", "pi"] + [f"d|{p}" for p in HELD] + [f"s_p|{p}" for p in HELD]
        return {k: {"value": pt[k], "ci95": ci(q[k])} for k in keys if k in pt}
    reg = A["registered"]
    out["levers"] = {"_from": "results/stage7_partA.json (registered, rate_form, without_first, lambda_form)",
                     "registered": forms(reg),
                     "registered_geslin_scale": {k: ci(reg["bootstrap_floors"]["Geslin"]["q"][k]) for k in ("s1", "s2", "s_b", "s_w", "beta")},
                     "registered_kit_scale": {k: ci(reg["bootstrap_floors"]["KIT"]["q"][k]) for k in ("s1", "s2", "s_b", "s_w", "beta")},
                     "stage2_form": {k: {"z": reg["stage2_form"][k]["z"], "t3": reg["stage2_form"][k]["t3"],
                                         "t3_value": reg["stage2_form"][k]["t3_value"]} for k in ("s1", "s2", "s_b")},
                     "rate_form": forms(A["rate_form"]), "without_first": forms(A["without_first"]),
                     "without_first_c_prime_pct": pct(A["without_first"]["c_prime"]),
                     "lambda_form": forms(A["lambda_form"])}
    q = reg["bootstrap"]["q"]
    held = {}
    for h in A["held"]:
        p = h["pack"]
        held[p] = {"warm": h["warm"], "cool": h["cool"], "T_warm": h["T_warm"], "T_cool": h["T_cool"],
                   "L_warm": h["L_warm"], "L_cool": h["L_cool"], "L_ratio": h["L_warm"] / h["L_cool"],
                   "L_Ah_warm": h["L_Ah_warm"], "L_Ah_cool": h["L_Ah_cool"], "L_Ah_ratio": h["L_Ah_warm"] / h["L_Ah_cool"],
                   "dL_cycles": h["dL_cycles"], "dL_cycles_ci95": ci(q[f"dL_cycles|{p}"]),
                   "dL_Ah": h["dL_Ah"], "dL_Ah_ci95": ci(q[f"dL_Ah|{p}"]),
                   "share_total": h["share_total"], "share_discharge": h["share_discharge"],
                   "share_to_first_crossing": h["share_to_first_crossing"], "first_to_reach_c": h["first_to_reach_c"],
                   "warm_first": h["warm_first"], "warm_L_Ah_shorter": h["warm_L_Ah_shorter"]}
    sd_sh = A["shares"]["total"]["sd_sh"]
    out["held"] = {"_from": "results/stage7_partA.json (held, shares, registered.bootstrap)", "packs": held,
                   "share_sd": sd_sh, "share_pm_196": 1.96 * sd_sh,
                   "share_min": min(h["share_total"] for h in held.values()),
                   "share_max": max(h["share_total"] for h in held.values()),
                   "L_Ah_ratio_min": min(h["L_Ah_ratio"] for h in held.values()),
                   "L_Ah_ratio_max": max(h["L_Ah_ratio"] for h in held.values()),
                   "s_p_min": min(reg["point"][f"s_p|{p}"] for p in HELD),
                   "s_p_max": max(reg["point"][f"s_p|{p}"] for p in HELD)}
    pairs = {}
    for p in UNIFORM:
        pairs[p] = {"pair_diff_pct": pct(reg["point"][f"pair_diff|{p}"]),
                    "pair_diff_ci95_pct": [pct(x) for x in q[f"pair_diff|{p}"]["ci95"]],
                    "pi_u": reg["point"][f"pi_u|{p}"]}
    pw = A["power_uniform_pairs"]
    fl = C["floors"]
    out["noise"] = {"_from": "results/stage7_partA.json (registered, power_uniform_pairs, v5), results/stage7_a0_power.json, results/stage7_partC.json (floors)",
                    "pairs": pairs, "sigma_cell": reg["sigma"], "sd_e_u": reg["sd_e_u"],
                    "pair_diff_min_pct": min(v["pair_diff_pct"] for v in pairs.values()),
                    "pair_diff_max_pct": max(v["pair_diff_pct"] for v in pairs.values()),
                    "geslin_p95_pct": pct(fl["Geslin"]["p95"]), "geslin_mean_pct": pct(fl["Geslin"]["mean"]),
                    "sd_e_geslin": fl["Geslin"]["sd_e"], "sd_e_kit": fl["KIT"]["sd_e"],
                    "detectable_within_uniform_pct_per_K": pct(pw["within"]["stage5_calc_df2"]),
                    "detectable_within_geslin_pct_per_K": pct(P0["floors"]["Geslin"]["within"]["stage5_calc_df2"]),
                    "detectable_within_kit_pct_per_K": pct(P0["floors"]["KIT"]["within"]["stage5_calc_df2"]),
                    "detectable_between_uniform_pct_per_K": {k: pct(v["t_df3"]) for k, v in pw["between"].items()},
                    "beta_detectable_uniform": pw["beta_detectable"]["stage5_calc_df2"],
                    "beta_detectable_geslin": pw["beta_detectable_Geslin"], "beta_detectable_kit": pw["beta_detectable_KIT"],
                    "uniform_B1_shorter": sum(1 for v in pairs.values() if v["pi_u"] < 0)}

    # --- Part B
    reg_b = B["registered"]
    res = {(r["heat_key"], r["h"]): r for r in B["resolved"]}
    rad = {r["h"]: r for r in B["radial"]["rows"]}
    out["partB"] = {"_from": "results/stage7_partB.json",
                    "q_W": B["conditions"]["q_registered_W"], "h_list": B["conditions"]["h_list"],
                    "emissivity": B["conditions"]["emissivity"], "T_amb_C": B["conditions"]["T_amb_C"],
                    "dT_h10_K": reg_b["dT_cell_K"], "over_0471": reg_b["over_0.471"], "over_0227": reg_b["over_0.227"],
                    "hot_r_mm": reg_b["hot"]["r_mm"], "hot_z_mm": reg_b["hot"]["z_mm"],
                    "cold_r_mm": reg_b["cold"]["r_mm"], "cold_z_mm": reg_b["cold"]["z_mm"],
                    "dT_h5_K": res[("registered", 5.0)]["dT_cell_K"], "dT_h25_K": res[("registered", 25.0)]["dT_cell_K"],
                    "paper_capacity_q_W": res[("paper_capacity", 10.0)]["q_W"],
                    "paper_capacity_dT_K": res[("paper_capacity", 10.0)]["dT_cell_K"],
                    "paper_capacity_over_0471": res[("paper_capacity", 10.0)]["over_0.471"],
                    "c3_dT_K": res[("c3_charge", 10.0)]["dT_cell_K"], "c3_over_0471": res[("c3_charge", 10.0)]["over_0.471"],
                    "resolved_T_mean_h10_C": res[("registered", 10.0)]["T_vol_mean_C"],
                    "radial_hottest_minus_coldest_h10_K": rad[10.0]["hottest_minus_coldest_K"],
                    "radial_over_0471": rad[10.0]["over_0.471"],
                    "radial_core_minus_surface_h10_K": rad[10.0]["core_minus_surface_K"],
                    "radial_T_mean_h10_C": rad[10.0]["T_mean_C"],
                    "radial_k_across": rad[10.0]["k_across"],
                    "radial_hotter_K": rad[10.0]["T_mean_C"] - res[("registered", 10.0)]["T_vol_mean_C"]}

    # --- Part C
    L = C["levers"]
    by_id = {l["id"]: l for l in L}
    srcs = {}
    for l in L:
        srcs.setdefault(l["source"], []).append(l["s_pct_per_K"])
    gw = [l["gap"]["Geslin"]["without"] for l in L]
    bm = C["band_medians"]

    def lever_c(l):
        g = l["gap"]["Geslin"]
        a = g["arrangements"]["registered"]
        return {"s_pct_per_K": l["s_pct_per_K"], "share_pct": pct(a["share_analytic"]),
                "median_without_pct": pct(g["without"]["median"]), "median_with_pct": pct(a["with"]["median"]),
                "median_rise_points": pct(a["median_diff"]), "divergence_pct": l["measures_52"]["divergence_at_0471_pct"]
                if "measures_52" in l else None}
    with open(os.path.join(ROOT, "results", "stage7_partC_levers.csv")) as f:
        lev_rows = {r["id"]: r for r in csv.DictReader(f)}
    pairs_g = {i: int(r["pairs_needed_Geslin"]) for i, r in lev_rows.items() if r["pairs_needed_Geslin"]}
    min_pairs_id = min(pairs_g, key=pairs_g.get)
    rate = {i: float(r["ii_rate_change_pct"]) for i, r in lev_rows.items()}
    ich = {i: float(r["i_change_hot_cold_lnL_pct"]) for i, r in lev_rows.items()}
    largest = max(L, key=lambda l: abs(l["s_pct_per_K"]))
    # Stage 4's warm band (D109, P1): the KIT levers from 25 to 40 C and Sandia's from 25 to 35 C
    wb = [l["s_pct_per_K"] for l in L if l["id"].endswith("25 to 40 C") or l["id"].endswith("25 to 35 C")]
    rule = next(r["rule"] for r in S["rows"] if r["id"] == "P1")
    lo_r, hi_r = (float(x) for x in re.findall(r"(-3\.\d+) <= s1 <= \+(1\.\d+)", rule)[0])
    warm_band = {"n": len(wb), "min": min(wb), "max": max(wb), "rule_min": lo_r, "rule_max": hi_r,
                 "agrees_with_rule": abs(min(wb) - lo_r) < 5e-5 and abs(max(wb) - hi_r) < 5e-5}
    out["partC"] = {"_from": "results/stage7_partC.json, results/stage7_partC_levers.csv",
                    "levers": len(L), "by_source": {k: {"n": len(v), "min": min(v), "max": max(v)} for k, v in srcs.items()},
                    "offsets_K": C["offsets"]["registered"], "spreads_C": C["spreads_C"],
                    "spread_change_K": C["spreads_C"][0] - C["spreads_C"][1],
                    "modules_per_lever": C["modules_per_lever_and_arrangement"], "modules_for_pairs": C["modules_for_pairs"],
                    "median_without_min_pct": pct(min(g["median"] for g in gw)), "median_without_max_pct": pct(max(g["median"] for g in gw)),
                    "p95_without_min_pct": pct(min(g["p95"] for g in gw)), "p95_without_max_pct": pct(max(g["p95"] for g in gw)),
                    "warm_median": {"id": bm["warm"]["id"], "s": bm["warm"]["s_pct_per_K"], "share_pct": pct(bm["warm"]["share_analytic"]),
                                    "median_rise_points": bm["warm"]["median_gap_diff_pp"], "pairs": bm["warm"]["pairs_needed_Geslin"],
                                    "modules": bm["warm"]["modules_needed_Geslin"], "pairs_kit": bm["warm"]["pairs_needed_KIT"],
                                    "pairs_kit_million": bm["warm"]["pairs_needed_KIT"] / 1e6,
                                    "rate_change_pct": bm["warm"]["measures_52"]["ii_rate_change_pct"],
                                    "lnL_change_pct": bm["warm"]["measures_52"]["i_change_hot_cold_lnL_pct"],
                                    "median_without_pct": pct(bm["warm"]["median_gap_without"]),
                                    "median_with_pct": pct(bm["warm"]["median_gap_with"])},
                    "cold_median": {"id": bm["cold"]["id"], "s": bm["cold"]["s_pct_per_K"], "share_pct": pct(bm["cold"]["share_analytic"]),
                                    "median_rise_points": bm["cold"]["median_gap_diff_pp"], "pairs": bm["cold"]["pairs_needed_Geslin"],
                                    "modules": bm["cold"]["modules_needed_Geslin"], "pairs_kit": bm["cold"]["pairs_needed_KIT"],
                                    "rate_change_pct": bm["cold"]["measures_52"]["ii_rate_change_pct"],
                                    "lnL_change_pct": bm["cold"]["measures_52"]["i_change_hot_cold_lnL_pct"],
                                    "median_without_pct": pct(bm["cold"]["median_gap_without"]),
                                    "median_with_pct": pct(bm["cold"]["median_gap_with"])},
                    "this_stage": {k: lever_c(by_id[f"Stage 7 {k}"]) for k in ("s1", "s2", "s_b", "s_w", "s_pf")},
                    "this_stage_pairs": {k: C["named"][k]["pairs_needed_Geslin"] for k in ("s_b", "s_w")},
                    "this_stage_modules": {k: C["named"][k]["modules_needed_Geslin"] for k in ("s_b", "s_w")},
                    "largest": {"id": largest["id"], **lever_c(largest)},
                    "fewest_pairs": {"id": min_pairs_id, "pairs": pairs_g[min_pairs_id], "s": by_id[min_pairs_id]["s_pct_per_K"]},
                    "largest_rate_change": {"id": C["largest_rate_change"]["id"], "pct": C["largest_rate_change"]["ii_rate_change_pct"],
                                            "s": C["largest_rate_change"]["s_pct_per_K"]},
                    "largest_lnL_change": {"id": max(ich, key=ich.get), "pct": max(ich.values())},
                    "max_rate_change_check": max(rate.values()),
                    "warm_band": warm_band,
                    "kit_temperatures_C": sorted({float(t) for l in L if l["id"].startswith("KIT")
                                                  for t in re.findall(r"(\d+) to (\d+) C", l["id"])[0]})}
    sw = out["partC"]["this_stage"]
    out["partC"]["this_stage_share_min_pct"] = min(v["share_pct"] for v in sw.values())
    out["partC"]["this_stage_share_max_pct"] = max(v["share_pct"] for v in sw.values())
    out["partC"]["this_stage_rise_min_points"] = min(v["median_rise_points"] for v in sw.values())
    out["partC"]["this_stage_rise_max_points"] = max(v["median_rise_points"] for v in sw.values())

    # --- scorecard
    out["scorecard"] = {"_from": "results/stage7_scorecard.json",
                        **{r["id"]: ("holds" if r["holds"] else "fails") if "holds" in r else r.get("verdict")
                           for r in S["rows"]}}

    # --- checks
    v5 = A["v5"]["relative_differences"]
    ip = IND["partA"]["power"]
    v7s = V7["share"]["levers"]
    with open(os.path.join(ROOT, "verification", "stage7", "v4_synthetic_after_d111.log")) as f:
        v4_lines = f.read().splitlines()
    det1 = [d["name"] for d in W1["deterministic_failed"]]
    out["checks"] = {
        "_from": "verification/stage7/v3.json, v4_synthetic_after_d111.log, v6.json, v7.json, v2_attempt1.json, "
                 "v2_attempt2.json, v2_replicates.json, independent/ind7_results.json; results/stage7_partA.json (v5)",
        "v3_pass": V3["pass"], "v3_max_rel": max(c["rel"] for c in V3["compare"].values()),
        "v4_checks": sum(1 for s in v4_lines if s.startswith("PASS")), "v4_failed": sum(1 for s in v4_lines if s.startswith("FAIL")),
        "v5_geslin_pct": -pct(v5["Geslin"]), "v5_kit_pct": -pct(v5["KIT"]),
        "v5_uniform_normal_pct": -pct(v5["uniform_pairs_normal_shape"]),
        "v5_geslin_sim_pct_per_K": pct(P0["floors"]["Geslin"]["within"]["stage5_sim_df2_lognormal"]),
        "v5_geslin_calc_pct_per_K": pct(P0["floors"]["Geslin"]["within"]["stage5_calc_df2"]),
        "v5_checker_geslin_pct": -pct(ip["Geslin"]["V5_rel_diff"]), "v5_checker_kit_pct": -pct(ip["KIT"]["V5_rel_diff"]),
        "v5_checker_geslin_runs_inside": ip["Geslin"]["V5_replicates_passing_within_15pct"],
        "v5_checker_kit_runs_inside": ip["KIT"]["V5_replicates_passing_within_15pct"],
        "v5_checker_runs": IND["settings"]["v5_replicates"],
        "v6_resolved_K": abs(V6["resolved"]["diff_K"]), "v6_radial_K": max(r["max_abs_diff_K"] for r in V6["radial"]),
        "v7_levers_scored": len(v7s), "v7_max_rel_dev_pct": pct(max(abs(x["relative_deviation"]) for x in v7s)),
        "v7_power_warm": V7["power"]["cases"]["warm"]["power"], "v7_power_cold": V7["power"]["cases"]["cold"]["power"],
        "v2_attempt1": {"deterministic": W1["counts"]["deterministic"], "deterministic_failed": W1["counts"]["deterministic_failed"],
                        "t3_failed": sum(1 for d in det1 if ".t3[" in d), "v7_n_failed": sum(1 for d in det1 if "V7.n" in d),
                        "ends": W1["counts"]["interval_ends"], "ends_beyond_3": W1["counts"]["interval_ends_beyond_3_sd"],
                        "ends_quantities": len({e["name"].split("[")[0].replace("_extended", "").replace("s_pf", "tau")
                                              for e in W1["interval_ends_failed"]}),   # s_pf = -tau / 25: one quantity
                        "batches": int(re.search(r"(\d+) batches", W1["sd_of_interval_ends"]).group(1)), "verdicts": W1["counts"]["verdicts_and_clauses"], "verdicts_failed": W1["counts"]["verdicts_failed"],
                        "largest_end_sd": W1["worst_interval_end"]["diff_in_sd"]},
        "v2_attempt2": {"deterministic": W2["counts"]["deterministic"], "deterministic_failed": W2["counts"]["deterministic_failed"],
                        "ends": W2["counts"]["interval_ends"], "ends_beyond_3": W2["counts"]["interval_ends_beyond_3_sd"],
                        "ends_expected_beyond_3": W2["counts"]["interval_ends_expected_beyond_3_sd_by_chance"],
                        "replicates": REP["replicates"], "verdicts": W2["counts"]["verdicts_and_clauses"],
                        "verdicts_failed": W2["counts"]["verdicts_failed"],
                        "failing_end": W2["worst_interval_end"]["name"], "failing_end_sd": W2["worst_interval_end"]["diff_in_sd"],
                        "failing_end_main": W2["worst_interval_end"]["main"], "failing_end_checker": W2["worst_interval_end"]["checker"],
                        "beside": W2["counts"]["beside_monte_carlo_estimates"], "beside_beyond_3": W2["counts"]["beside_beyond_3_sd"],
                        "beside_expected_beyond_3": W2["counts"]["beside_expected_beyond_3_sd_by_chance"]},
    }

    # --- post hoc readings (D112 (4), D113)
    ends = W2["interval_ends"]
    zs = []
    for e in ends:
        se = math.sqrt(e["main_mc_sd"] ** 2 / e["replicates"][0] + e["checker_mc_sd"] ** 2 / e["replicates"][1])
        zs.append((e["main_rep_mean"] - e["checker_rep_mean"]) / se if se > 0 else 0.0)
    fe = W2["worst_interval_end"]
    crep = REP["checker"]["ends"][fe["checker_path"]]
    mrep = REP["main"]["ends"][fe["main_path"]]
    held_ph = {p: {"L_ratio": held[p]["L_ratio"], "L_Ah_ratio": held[p]["L_Ah_ratio"],
                   "ah_share_of_d_pct": 100.0 * math.log(held[p]["L_Ah_ratio"]) / math.log(held[p]["L_ratio"])} for p in HELD}
    out["posthoc"] = {"_from": "computed here from the files above (D112 (4), D113 (1) to (3))",
                      "v2_replicate_means_max_abs_z": max(abs(z) for z in zs),
                      "v2_replicate_means_rms_z": math.sqrt(sum(z * z for z in zs) / len(zs)),
                      "v2_replicate_means_ends": len(zs),
                      "v2_replicate_sd_ratio_median": sorted(e["main_mc_sd"] / e["checker_mc_sd"] for e in ends if e["checker_mc_sd"] > 0)[len(ends) // 2],
                      "v2_failing_end_checker_runs": crep["n"], "v2_failing_end_checker_min": crep["min"],
                      "v2_failing_end_checker_mean": crep["mean"], "v2_failing_end_checker_sd": crep["sd"],
                      "v2_failing_end_checker_runs_above_registered": sum(1 for x in crep["values"] if x > fe["checker"]),
                      "v2_failing_end_checker_z": (fe["checker"] - crep["mean"]) / crep["sd"],
                      "v2_failing_end_main_mean": mrep["mean"], "v2_failing_end_main_z": (fe["main"] - mrep["mean"]) / mrep["sd"],
                      "held": held_ph,
                      "ah_share_of_d_min_pct": min(v["ah_share_of_d_pct"] for v in held_ph.values()),
                      "ah_share_of_d_max_pct": max(v["ah_share_of_d_pct"] for v in held_ph.values()),
                      "uniform_B1_shorter": out["noise"]["uniform_B1_shorter"], "chance_all_three": "1 in 8",
                      "radial_hotter_K": out["partB"]["radial_hotter_K"]}

    # the raw archive, read after the outcomes (D114, post hoc; beside the set points only)
    RH = j("verification/stage7/raw_archive_hash.json")
    TC = j("verification/stage7/raw_archive_tc08_headers.json")
    LT = j("results/stage7_logged_temperature.json")
    with open(os.path.join(ROOT, "results", "stage7_logged_temperature.csv")) as f:
        lrows = list(csv.DictReader(f))
    with open(os.path.join(ROOT, "inputs", "naylor2024", "raw_archive_names.txt")) as f:
        n_members = sum(1 for line in f if line.strip())
    t1 = {p: d["channels"]["T1"] for p, d in LT["packs"].items()}
    t2 = LT["packs"]["P20.0/0.0"]["channels"]["T_2"]
    t2_rows = [r for r in lrows if r["channel"] == "T_2"]
    t2_first = [x for x in LT["T_2"] if x["interval"] == 1][0]
    out["raw_archive"] = {
        "_from": "verification/stage7/raw_archive_hash.json, raw_archive_tc08_headers.json, inputs/naylor2024/raw_archive_names.txt, "
                 "results/stage7_logged_temperature.json and .csv (D114, post hoc)",
        "bytes": RH["bytes"], "members": n_members, "tc08_channels": TC["channel_count"],
        "tc08_channels_in_mV": TC["channels_in_mV"], "cycling_exports_read": LT["members_read"],
        "T1": {p: {"set_point_B1_C": LT["packs"][p]["set_point_B1_C"], "B1": LT["packs"][p]["B1"],
                   "mean_C": c["mean_time_weighted_C"], "minus_set_point_B1_K": c["mean_minus_set_point_B1_K"],
                   "median_C": c["median_rows_C"], "values": c["values"],
                   "interval_means_lowest_C": c["interval_means_lowest_C"],
                   "interval_means_highest_C": c["interval_means_highest_C"]} for p, c in t1.items()},
        "T1_mean_lowest_C": min(c["mean_time_weighted_C"] for c in t1.values()),
        "T1_mean_highest_C": max(c["mean_time_weighted_C"] for c in t1.values()),
        "T1_interval_means_within_K": max(max(abs(c["interval_means_lowest_C"] - c["mean_time_weighted_C"]),
                                              abs(c["interval_means_highest_C"] - c["mean_time_weighted_C"])) for c in t1.values()),
        "T_2_first_interval_abs_difference_K": t2_first["abs_difference_of_means_K"],
        "T_2_later_interval_means_lowest_C": min(float(r["mean_time_weighted_C"]) for r in t2_rows if int(r["interval"]) > 1),
        "T_2_later_interval_means_highest_C": max(float(r["mean_time_weighted_C"]) for r in t2_rows if int(r["interval"]) > 1),
        "values_below_0C": sum(d["channels"][k]["values_below_0C"] for d in LT["packs"].values() for k in d["channels"]),
        "lowest_value_C": min(d["channels"][k]["min_C"] for d in LT["packs"].values() for k in d["channels"]),
        "values_per_pack_fewest_million": min(c["values"] for c in t1.values()) / 1e6,
        "values_per_pack_most_million": max(c["values"] for c in t1.values()) / 1e6,
        "largest_change_without_below_0C_K": max(abs(c["mean_time_weighted_C"] - c["mean_time_weighted_without_below_0C_C"])
                                                 for d in LT["packs"].values() for c in d["channels"].values()),
        "T_2_mean_C": t2["mean_time_weighted_C"]}
    return out


# ----------------------------------------------------------------------------------------------- the trace of the texts
NAME_RULES = [
    ("code", r"`[^`]*`"),
    ("markup", r"!\[[^\]]*\]\([^)]*\)\{[^}]*\}|!\[[^\]]*\]\([^)]*\)"),
    ("link", r"\]\([^)]*\)"),
    ("url", r"https?://\S+"),
    ("doi", r"(?:doi\.org/|doi:)?10\.\d{4,}/[^\s,;)]+"),
    ("citation", r"Communications Engineering 3, 2, 2024|Journal of Energy Storage 129, 116942, 2025"),
    ("date", r"\b\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}\b"),
    ("time", r"\b\d\d:\d\d:\d\d UTC\b"),
    ("version", r"\bv\d+\.\d+\.\d+\b"),
    ("hash_name", r"\bSHA-256\b"),
    ("licence", r"\bCC BY 4\.0\b"),
    ("pack", r"\bP\d+\.\d/[+\-−]?\d+\.\d\b"),
    ("protocol", r"\b\d{1,3}-\d{2,3} % \d\.\d\d/\d\.\d\dC\b|\b\d\.\d\d/\d\.\d\dC\b"),
    ("rate", r"\bC/\d+\b"),
    ("stage", r"\bStages? \d+(?:(?:, \d+)*,? (?:and|to) \d+)?\b"),
    ("figure", r"\bFigure \d+\b"),
    ("t3", r"\bt\(3\)"),
    ("power2", r"\^\d"),
    ("subitem", r"\((?:\d{1,2}|[a-c])\)"),
    ("identifier", r"\b[A-Za-z_]+\d[\w]*\b"),
    ("ordinal_or_unit", r"\b\d+(?:\.\d+)?(?![eE][+\-−]?\d)[A-Za-z]+\w*\b"),
]
NUM = re.compile(r"(?<![\w.])([+\-−]?)((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:e[+\-−]?\d+)?)(\s+million)?(?![\w])")


def flatten(o, path=""):
    if isinstance(o, bool):
        return
    if isinstance(o, (int, float)):
        yield path, float(o)
    elif isinstance(o, dict):
        for k, v in o.items():
            if not k.startswith("_"):
                yield from flatten(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from flatten(v, f"{path}[{i}]")


def section(path, heading):
    lines = open(path, encoding="utf-8").read().splitlines()
    start = next(i for i, s in enumerate(lines) if s.startswith(heading))
    level = len(heading) - len(heading.lstrip("#"))
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("#" * level + " ") and not lines[i].startswith("#" * (level + 1))), len(lines))
    return [(i + 1, lines[i]) for i in range(start, end)]


def tolerance(tok):
    t = tok.replace(",", "").replace("−", "-")
    if "e" in t:
        mant, exp = t.split("e")
        d = len(mant.split(".")[1]) if "." in mant else 0
        return 0.5 * 10 ** (int(exp) - d)
    d = len(t.split(".")[1]) if "." in t else 0
    return 0.5 * 10 ** (-d)


def trace(numbers):
    flat = list(flatten(numbers))
    commits = numbers["commits"]
    shas = {v["sha"] for k, v in commits.items() if isinstance(v, dict)}
    times = set()
    for v in commits.values():
        if isinstance(v, dict):
            for key in ("committed_utc", "pushed_utc"):
                if v.get(key):
                    times.add(v[key][11:19])
    texts = [("README.md", section(os.path.join(ROOT, "README.md"), "## Stage 7")),
             ("note/thermal_lever_note.md", section(os.path.join(ROOT, "note", "thermal_lever_note.md"), "## Stage 7"))]
    rows, missing = [], []
    for name, lines in texts:
        for ln, s in lines:
            work = s
            for kind, rx in NAME_RULES:
                for m in re.finditer(rx, work):
                    tok = m.group(0)
                    note = ""
                    if kind == "code":
                        inner = tok.strip("`")
                        if re.fullmatch(r"[0-9a-f]{7,40}", inner):
                            ok = any(sha.startswith(inner) for sha in shas) or inner == commits["predictions_sha256"]
                            note = "commit or SHA-256 in push_times.json" if ok else "NOT FOUND"
                            if not ok:
                                missing.append((name, ln, tok))
                    if kind == "time":
                        ok = tok[:8] in times
                        note = "time in push_times.json" if ok else "NOT FOUND"
                        if not ok:
                            missing.append((name, ln, tok))
                    rows.append([name, ln, tok, kind, note])
                work = re.sub(rx, lambda m: " " * len(m.group(0)), work)
            for m in NUM.finditer(work):
                sign, tok, mil = m.group(1), m.group(2), m.group(3)
                x = float(tok.replace(",", "").replace("−", "-"))
                tol = tolerance(tok)
                if mil:
                    x, tol = x * 1e6, tol * 1e6
                signed = -x if sign in ("-", "−") else x
                hits = [(k, v) for k, v in flat if abs(abs(v) - abs(x)) <= tol * (1 + 1e-9) + 1e-12 * max(1.0, abs(x))]
                # the order shown: with a printed sign, values of that sign first; then the nearest first
                hits.sort(key=lambda kv: ((sign != "" and (kv[1] < 0) != (signed < 0)), abs(abs(kv[1]) - abs(x))))
                hits = [k for k, _ in hits]
                rows.append([name, ln, sign + tok + (mil or ""), "number", "; ".join(hits[:10]) + (" ..." if len(hits) > 10 else "")
                             if hits else "NOT FOUND"])
                if not hits:
                    missing.append((name, ln, sign + tok + (mil or "")))
    os.makedirs(os.path.dirname(TRACE), exist_ok=True)
    with open(TRACE, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["text", "line", "as_printed", "kind", "matches (keys of results/stage7_paper_numbers.json) or note"])
        w.writerows(rows)
    n_num = sum(1 for r in rows if r[3] == "number")
    print(f"trace: {n_num} numbers and {len(rows) - n_num} names in the README's Stage 7 section and the note's Stage 7 lines; "
          f"not found: {len(missing)} (verification/stage7/text_trace.csv)")
    for mm in missing:
        print("  NOT FOUND", mm)
    return not missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    numbers = gather()
    with open(OUT, "w") as f:
        json.dump(numbers, f, indent=1)
        f.write("\n")
    print("wrote", os.path.relpath(OUT, ROOT))
    if args.check:
        sys.exit(0 if trace(numbers) else 1)


if __name__ == "__main__":
    main()
