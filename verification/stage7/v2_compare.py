#!/usr/bin/env python3
"""Stage 7, V2 (DECISIONS.md D108, D112): the main analysis against the independent recomputation.

Reads the main results (results/stage7_partA.json, _partB.json, _partC.json, _scorecard.json) and the checker's frozen
code's output (verification/stage7/independent/ind7_results.json). The registered rule (D108): every deterministic
number to 1e-9 relative, every interval end within three Monte Carlo standard deviations of the difference, and every
verdict. Compared:
  - deterministic numbers the two share, to 1e-9 relative (an absolute 1e-12 to 1e-15 where named below, for residuals
    and for values that are differences of near-equal numbers);
  - interval ends (Part A's bootstrap ends, every form and mode the two share): attempt 1 takes each code's own
    standard deviation of the end from its 20 batches, sqrt(sd_main^2 + sd_checker^2); attempt 2 (--replicates, D112)
    takes each code's standard deviation of the end over its replicate runs with new seeds
    (verification/stage7/v2_replicates.json, written by v2_replicates.py), as Stage 6 measured its checker's (D96);
  - beside, not in the registered rule: Monte Carlo estimates that are not interval ends (V5's simulated detectable
    |s|; Part C's gap statistics, simulated shares, paired differences and V7 power), each with the two codes' own
    standard deviations; where the main code records none (Part C's gap statistics) its own is taken equal to the
    checker's, which comes from the same number of draws of the same estimator (the bound is then 3 sqrt(2) sd);
    reported with the numbers beyond 2 and 3 standard deviations and the numbers expected by chance;
  - every verdict of P1 to P7, and each clause in its order.
Writes verification/stage7/v2_attempt<k>.json and .md (every comparison and the summary).

Usage: python3 -I verification/stage7/v2_compare.py [--replicates]
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HELD = {"P32.5/+25.0": "Pp25", "P32.5/-25.0": "Pm25", "P32.5/-12.5": "Pm12p5"}
UNI = {"P20.0/0.0": "P20", "P32.5/0.0": "P32p5", "P45.0/0.0": "P45"}
FORMS = {"registered": "reg", "rate_form": "rate", "without_first": "nofirst", "lambda_form": "lambda"}
ARR = {"registered": "registered_equally_spaced", "bracket_ends": "bracket_two_at_each_end",
       "bracket_mid": "bracket_one_at_each_end_two_at_the_mean"}
HEAT = {"registered": "registered_1C_5Ah", "paper_capacity": "beside_1C_4.85Ah", "c3_charge": "beside_C3_charge_5Ah"}
LEV_A = {"s1": "s1_pct_per_K", "s2": "s2_pct_per_K", "s_b": "sb_pct_per_K", "s_w": "sw_pct_per_K",
         "s_pf": "spf_pct_per_K", "beta": "beta", "beta_piecewise": "beta_interp", "tau": "tau", "pi": "pi"}
MISSING = object()


def get(d, *path):
    for p in path:
        if isinstance(d, dict) and p in d:
            d = d[p]
        elif isinstance(d, list) and isinstance(p, int) and p < len(d):
            d = d[p]
        else:
            return MISSING
    return d


class Cmp:
    def __init__(self, rep=None):
        self.det, self.mc, self.end, self.verdicts, self.missing = [], [], [], [], []
        self.rep = rep

    def d(self, name, a, b, rel=1e-9, abs_tol=None):
        if a is MISSING or b is MISSING or a is None or b is None:
            self.missing.append({"name": name, "main_missing": a is MISSING or a is None,
                                 "checker_missing": b is MISSING or b is None})
            return
        if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str):
            self.det.append({"name": name, "main": a, "checker": b, "rel": 0.0 if a == b else 1.0, "pass": a == b})
            return
        a, b = float(a), float(b)
        diff = abs(a - b)
        scale = max(abs(a), abs(b))
        r = diff / scale if scale > 0 else 0.0
        ok = r <= rel or (abs_tol is not None and diff <= abs_tol)
        self.det.append({"name": name, "main": a, "checker": b, "rel": r, "abs": diff, "pass": bool(ok)})

    def dl(self, name, a, b, **kw):
        if a is MISSING or b is MISSING:
            self.d(name, a, b, **kw)
            return
        if len(a) != len(b):
            self.det.append({"name": name, "main": a, "checker": b, "rel": 1.0, "pass": False, "note": "lengths differ"})
            return
        for i, (x, y) in enumerate(zip(a, b)):
            self.d(f"{name}[{i}]", x, y, **kw)

    def m(self, name, a, sa, b, sb, k=3.0):
        """A Monte Carlo estimate that is not an interval end (beside the registered rule)."""
        if MISSING in (a, sa, b, sb) or None in (a, sa, b, sb):
            self.missing.append({"name": name})
            return
        sd = math.sqrt(float(sa) ** 2 + float(sb) ** 2)
        diff = abs(float(a) - float(b))
        z = diff / sd if sd > 0 else (0.0 if diff == 0 else math.inf)
        self.mc.append({"name": name, "main": float(a), "main_mc_sd": float(sa), "checker": float(b),
                        "checker_mc_sd": float(sb), "diff_in_sd": z, "pass": bool(z <= k)})

    def ends(self, name, A, mp, K, kp, k=3.0):
        """Both ends of one interval: mp and kp are the paths of the interval's record in the main's and the checker's
        output (each holding "ci95" and "mc_sd"). Attempt 1: the batch standard deviations each code records; attempt 2:
        each code's standard deviation over its replicate runs."""
        for i in (0, 1):
            nm = f"{name}[{'lo' if i == 0 else 'hi'}]"
            a, b = get(A, *mp, "ci95", i), get(K, *kp, "ci95", i)
            sa, sb = get(A, *mp, "mc_sd", i), get(K, *kp, "mc_sd", i)
            if MISSING in (a, b) or None in (a, b):
                self.missing.append({"name": nm})
                continue
            diff = abs(float(a) - float(b))
            rec = {"name": nm, "main": float(a), "checker": float(b), "diff": diff,
                   "main_path": "/".join(map(str, mp + ("ci95", i))), "checker_path": "/".join(map(str, kp + ("ci95", i)))}
            if self.rep is None:
                sd = math.sqrt(float(sa) ** 2 + float(sb) ** 2)
                rec.update({"main_mc_sd": float(sa), "checker_mc_sd": float(sb), "sd_source": "20 batches each"})
            else:
                ra = self.rep["main"]["ends"].get(rec["main_path"])
                rb = self.rep["checker"]["ends"].get(rec["checker_path"])
                if ra is None or rb is None or ra["sd"] is None or rb["sd"] is None:
                    self.missing.append({"name": nm, "note": "no replicate spread"})
                    continue
                sd = math.hypot(ra["sd"], rb["sd"])
                rec.update({"main_mc_sd": ra["sd"], "checker_mc_sd": rb["sd"], "main_rep_mean": ra["mean"],
                            "checker_rep_mean": rb["mean"], "replicates": [ra["n"], rb["n"]],
                            "sd_source": "replicate runs with new seeds"})
            z = diff / sd if sd > 0 else (0.0 if diff == 0 else math.inf)
            rec.update({"diff_in_sd": z, "pass": bool(z <= k)})
            self.end.append(rec)


def part_a(c, A, K):
    ka = K["partA"]
    c.d("A.c", A["c"], ka["c"])
    c.d("A.m", A["m"], ka["m"])
    c.d("A.J", A["J"], ka["J"])
    c.d("A.fallback", A["fallback_used"], ka["fallback_applies"])
    c.d("A.c_prime", A["without_first"]["c_prime"], get(ka, "without_first_interval", "c_prime"))
    c.d("A.m_prime", A["without_first"]["m_prime"], get(ka, "without_first_interval", "m_prime"))
    for x in A["cells"]:
        kc = get(ka, "cells", x["cell"])
        n = f"A.cell.{x['cell']}"
        for mine, theirs in (("Q0_Ah", "Q0_Ah"), ("loss_final", "final_loss"), ("loss_1", "l1"), ("lambda", "lambda"),
                             ("neg_ln_lambda", "neg_ln_lambda"), ("kstar", "k_star"), ("f", "f"), ("L_cycles", "L_cycles"),
                             ("ln_L", "ln_L"), ("L_Ah", "L_Ah"), ("A_at_L_whole_cycles", "L_Ah_wholecycle_at_L"),
                             ("A_2000_Ah", "throughput_tot_Ah"), ("A_dch_Ah", "throughput_dch_Ah"),
                             ("L_prime_cycles_from_125", "L_prime_cycles_from_125")):
            c.d(f"{n}.{mine}", x.get(mine, MISSING), get(kc, theirs))
        c.dl(f"{n}.Q_Ah", x["Q_Ah"], get(kc, "Q_Ah"))
        c.dl(f"{n}.loss", x["loss"], get(kc, "loss"), abs_tol=1e-15)
        for mine, theirs in (("L_range_uniform_pairs", "L_range_uniform_sigma"), ("L_range_Geslin", "L_range_Geslin_cell_scale"),
                             ("L_range_KIT", "L_range_KIT_cell_scale")):
            c.dl(f"{n}.{mine}", x.get(mine, MISSING), get(kc, theirs))
    lnL = {x["cell"]: x["ln_L"] for x in A["cells"]}
    for form, kf in FORMS.items():
        blk = A[form] if form != "registered" else A["registered"]
        pt = blk["point"]
        kp = get(ka, "forms", kf, "point")
        n = f"A.{kf}"
        c.d(f"{n}.sigma", blk["sigma"], get(ka, "forms", kf, "sigma"))
        c.d(f"{n}.sd_e_u", blk["sd_e_u"], get(ka, "forms", kf, "sd_e_u"))
        for mine, theirs in LEV_A.items():
            c.d(f"{n}.{mine}", pt.get(mine, MISSING), get(kp, theirs), abs_tol=1e-13 if mine in ("tau", "pi") else None)
        for p, kh in HELD.items():
            c.d(f"{n}.{p}.d", pt[f"d|{p}"], get(kp, kh, "d"))
            c.d(f"{n}.{p}.s_p", pt[f"s_p|{p}"], get(kp, kh, "s_pct_per_K"))
            c.d(f"{n}.{p}.p_interp", pt.get(f"p_piecewise|{p}", MISSING), get(kp, kh, "p_interp"))
            dT = get(kp, kh, "dT_K")
            if dT is not MISSING:
                c.d(f"{n}.{p}.p_registered", -pt["s_b"] / 100.0 * dT, get(kp, kh, "p_registered"))
            if form in ("registered", "without_first"):       # the rate and lambda forms carry no lifetime in cycles
                c.d(f"{n}.{p}.dL_cycles", pt.get(f"dL_cycles|{p}", MISSING), get(kp, kh, "dL_cycles"))
        for p, ku in UNI.items():
            c.d(f"{n}.{p}.pi_u", pt[f"pi_u|{p}"], get(kp, ku, "pi_u"), abs_tol=1e-13)
            c.d(f"{n}.{p}.pair_diff", pt[f"pair_diff|{p}"], get(kp, ku, "pair_diff"))
        # interval ends: the chi-square bootstrap of every form; the floors' fixed-scale bootstraps of the registered form
        mform = {"registered": "registered", "rate_form": "rate_form", "without_first": "without_first",
                 "lambda_form": "lambda_form"}[form]
        boots = [("bootstrap_chi2", (mform, "bootstrap", "q"))]
        if form == "registered":
            boots += [("bootstrap_fixed_geslin", ("registered", "bootstrap_floors", "Geslin", "q")),
                      ("bootstrap_fixed_kit", ("registered", "bootstrap_floors", "KIT", "q"))]
        cyc = form in ("registered", "without_first")      # the rate and lambda forms carry no lifetime in cycles
        for kb, mroot in boots:
            q = get(A, *mroot)
            kroot = ("partA", "forms", kf, kb)
            for mine, theirs in LEV_A.items():
                if mine in q:
                    c.ends(f"{n}.{kb}.{mine}", A, mroot + (mine,), K, kroot + (theirs,))
            for p, kh in HELD.items():
                for mine, theirs in (("d", "d"), ("s_p", "s_pct_per_K"), ("dL_cycles", "dL_cycles"), ("dL_Ah", "dL_Ah"),
                                     ("dL_Ah_extended", "dL_Ah_extrapolated_beyond_2000")):
                    key = f"{mine}|{p}"
                    if key in q and (cyc or mine not in ("dL_cycles",)):
                        c.ends(f"{n}.{kb}.{p}.{mine}", A, mroot + (key,), K, kroot + (kh, theirs))
            for p, ku in UNI.items():
                for mine in ("pair_diff", "pi_u"):
                    key = f"{mine}|{p}"
                    if key in q:
                        c.ends(f"{n}.{kb}.{p}.{mine}", A, mroot + (key,), K, kroot + (ku, mine))
    # Stage 2's form (registered)
    for mine, theirs in (("s1", "s1"), ("s2", "s2"), ("s_b", "sb")):
        s2f = A["registered"]["stage2_form"][mine]
        kk = get(ka, "forms", "reg", "stage2_form", theirs)
        c.d(f"A.reg.stage2_form.{mine}.se", s2f["se"], get(kk, "se_pct_per_K"))
        c.dl(f"A.reg.stage2_form.{mine}.z", s2f["z"], get(kk, "ci95_z196_pct_per_K"))
        c.dl(f"A.reg.stage2_form.{mine}.t3", s2f["t3"], get(kk, "ci95_t3_pct_per_K"))
    # throughput shares and their intervals
    sh = A["shares"]
    c.d("A.sd_sh.total", sh["total"]["sd_sh"], get(ka, "sd_sh", "registered_from_total_shares"))
    c.d("A.sd_sh.discharge", sh["discharge"]["sd_sh"], get(ka, "sd_sh", "beside_from_discharge_shares"))
    c.d("A.sd_sh.to_first_crossing", sh["to_first_crossing"]["sd_sh"], get(ka, "sd_sh", "beside_from_shares_upto_earlier_crossing"))
    for p, ku in UNI.items():
        for kind, kk in (("total", "tot"), ("discharge", "dch"), ("to_first_crossing", "early")):
            c.d(f"A.{p}.share_B1.{kind}", sh[kind]["uniform_B1_shares"][p], get(ka, "packs", ku, "share_B1", kk))
    held = {h["pack"]: h for h in A["held"]}
    for p, kh in HELD.items():
        h, kp = held[p], get(ka, "packs", kh)
        c.d(f"A.{p}.warm", h["warm"], get(kp, "warm_cell"))
        c.d(f"A.{p}.cool", h["cool"], get(kp, "cool_cell"))
        c.d(f"A.{p}.share_total", h["share_total"], get(kp, "share_warm_tot"))
        c.d(f"A.{p}.share_discharge", h["share_discharge"], get(kp, "share_warm_dch"))
        c.d(f"A.{p}.share_to_first_crossing", h["share_to_first_crossing"], get(kp, "share_warm_upto_earlier_crossing"))
        c.dl(f"A.{p}.share_total.z", sh["total"][p]["z"], get(kp, "share_warm_tot_ci95_z196"))
        c.dl(f"A.{p}.share_total.t3", sh["total"][p]["t3"], get(kp, "share_warm_tot_ci95_t3"))
        c.dl(f"A.{p}.share_discharge.z_own", sh["discharge"][p]["z"], get(kp, "share_warm_dch_ci95_z196_own_kind_sd_sh"))
        c.dl(f"A.{p}.share_to_first_crossing.z_own", sh["to_first_crossing"][p]["z"],
             get(kp, "share_warm_upto_earlier_crossing_ci95_z196_own_kind_sd_sh"))
        c.d(f"A.{p}.dL_cycles", h["dL_cycles"], get(kp, "dL_cycles_warm_minus_cool"))
        c.d(f"A.{p}.dL_Ah", h["dL_Ah"], get(kp, "dL_Ah_warm_minus_cool"))
        c.d(f"A.{p}.first_to_reach_c", h["first_to_reach_c"], get(kp, "earlier_cell"))
        c.d(f"A.{p}.warm_first", h["warm_first"], get(kp, "warm_reaches_first_scored_form"))
    # power with the uniform pairs' noise (calculated values), and V5
    pw = A["power_uniform_pairs"]
    kp = get(ka, "power", "uniform_pairs_reg")
    for mine, theirs in (("stage5_calc_df2", "stage5_calc_df2_pct_per_K"), ("t_df3", "t_df3_pct_per_K"),
                         ("normal", "normal_pct_per_K")):
        c.d(f"A.power.within.{mine}", 100.0 * pw["within"][mine], get(kp, "within", theirs))
    for dt in ("12.5", "25"):
        for mine, theirs in (("t_df3", "t_df3_pct_per_K"), ("normal", "normal_pct_per_K")):
            c.d(f"A.power.between.{dt}.{mine}", 100.0 * pw["between"][f"dT_{dt}"][mine],
                get(kp, "between", f"dT_{dt}", theirs))
    for mine, theirs in (("stage5_calc_df2", "stage5_calc_df2"), ("t_df3", "t_df3"), ("normal", "normal")):
        c.d(f"A.power.beta_detectable.{mine}", pw["beta_detectable"][mine], get(kp, "beta_min", theirs))
    a0 = json.load(open(os.path.join(ROOT, "results", "stage7_a0_power.json")))
    for fl in ("Geslin", "KIT"):
        kf = get(ka, "power", fl)
        c.d(f"A.power.{fl}.within.calc", 100.0 * a0["floors"][fl]["within"]["stage5_calc_df2"],
            get(kf, "within", "stage5_calc_df2_pct_per_K"))
        sim_m = 100.0 * a0["floors"][fl]["within"]["stage5_sim_df2_lognormal"]
        rep_sd = get(kf, "within", "stage5_sim_df2_lognormal_replicate_sd_pct_per_K")
        c.m(f"A.power.{fl}.within.simulated (main: one run of 10,000; checker: mean of 20)", sim_m, rep_sd,
            get(kf, "within", "stage5_sim_df2_lognormal_pct_per_K"),
            get(kf, "within", "stage5_sim_df2_lognormal_mc_sd_of_mean_pct_per_K"))


def part_b(c, B, K):
    kb = K["partB"]
    c.d("B.V6.dT_cell_K", B["V6"]["resolved"]["dT_cell_K"], get(kb, "V6_stage4_rerun", "dT_cell_K"))
    for r in B["resolved"]:
        kr = get(kb, "resolved", HEAT[r["heat_key"]], f"h_{r['h']:g}")
        n = f"B.{r['heat_key']}.h{r['h']:g}"
        for k in ("q_W", "T_max_C", "T_min_C", "T_vol_mean_C", "T_surface_mean_C", "dT_cell_K", "dT_hot_minus_mean_K"):
            c.d(f"{n}.{k}", r[k], get(kr, k))
        c.d(f"{n}.over_0.471", r["over_0.471"], get(kr, "ratio_over_0.471"))
        c.d(f"{n}.over_0.227", r["over_0.227"], get(kr, "ratio_over_0.227"))
        c.d(f"{n}.energy_residual_rel", r["energy_residual_rel"], get(kr, "energy_residual_rel"), abs_tol=1e-12)
        for side in ("hot", "cold"):
            for k in ("r_mm", "z_mm", "theta_deg"):
                c.d(f"{n}.{side}.{k}", r[side][k], get(kr, f"{side}_node", k), abs_tol=1e-12)
    for r in B["radial"]["rows"]:
        kr = get(kb, "radial_beside", HEAT["registered"], f"h_{r['h']:g}")
        n = f"B.radial.h{r['h']:g}"
        for mine, theirs in (("q_vol_W_m3", "q_W_per_m3"), ("R_m", "R_m"), ("H_m", "H_m"), ("beta", "beta_W_per_m3K"),
                             ("k_z", "k_z_W_per_mK"), ("k_across", "k_across_W_per_mK"), ("nodes", "nodes"),
                             ("T_core_C", "T_core_C"), ("T_surface_C", "T_surface_C"),
                             ("core_minus_surface_K", "dT_core_minus_surface_K"), ("delta_axis_K", "Delta_core_K"),
                             ("delta_surface_K", "Delta_surface_K"), ("hottest_minus_coldest_K", "dT_hot_minus_cold_K")):
            c.d(f"{n}.{mine}", r[mine], get(kr, theirs))
        c.d(f"{n}.V6_diff_K", r["V6_max_abs_diff_from_analytic_K"], get(kr, "V6_max_abs_diff_from_analytic_steady_K"),
            abs_tol=1e-12)


def checker_label(lever_id, labels):
    """The checker's label of a band lever: Part A's levers by their key, the archived ones by name."""
    i = lever_id
    if i.startswith("Stage 7 "):
        pre = f"Part A {i.split()[-1]} ("
        hits = [x for x in labels if x.startswith(pre)]
        return hits[0] if len(hits) == 1 else MISSING
    if i.startswith("KIT "):
        return i if i in labels else MISSING
    if i.startswith("Sandia "):
        x = i + " (registered 1C)"
        return x if x in labels else MISSING
    if i.startswith("Stage 6 "):
        _, _, ds, lev = i.split()
        kind = "within-set lever s_w" if lev == "s_w" else "between-policy lever s_b"
        x = f"Stage 6 {kind}, {ds}"
        return x if x in labels else MISSING
    return MISSING


def part_c(c, Cc, K):
    kc = K["partC"]
    band = {b["label"]: b for b in get(kc, "band")}
    labels = list(band)
    c.d("C.band.count", len(Cc["levers"]), len(labels))
    for l in Cc["levers"]:
        lab = checker_label(l["id"], labels)
        c.d(f"C.{l['id']}.label_found", lab is not MISSING, True)
        if lab is MISSING:
            continue
        kl = band[lab]
        c.d(f"C.{l['id']}.s", l["s_pct_per_K"], get(kl, "s_pct_per_K"))
        if not l["id"].startswith("Stage 7 "):         # Part A's intervals are bootstrap ends, compared in Part A
            c.dl(f"C.{l['id']}.ci95", l["ci95"], get(kl, "ci95_pct_per_K"))
        m52 = l["measures_52"]
        c.d(f"C.{l['id']}.divergence", m52["divergence_at_0471_pct"], get(kc, "divergence", lab, "divergence_pct"))
        k52 = get(kc, "measures_52", "levers", lab)
        c.d(f"C.{l['id']}.measure_i", m52["i_change_hot_cold_lnL_pct"],
            get(k52, "measure_i_change_in_hot_cold_lnL_difference_pct"))
        c.d(f"C.{l['id']}.measure_ii", m52["ii_rate_change_pct"], get(k52, "measure_ii_relative_change_in_mean_ageing_rate_pct"))
        for model, rec in l["gap"].items():
            for arr, ka in ARR.items():
                g = rec["arrangements"][arr]
                kg = get(kc, "gaps", model, "arrangements", ka, "levers", lab)
                n = f"C.{l['id']}.{model}.{arr}"
                c.d(f"{n}.share_analytic", g["share_analytic"], get(kg, "thermal_share_analytic"))
                c.m(f"{n}.share_simulated", g["share_simulated"], g["share_simulated_mc_sd"],
                    get(kg, "thermal_share_simulated"), get(kg, "thermal_share_simulated_mc_sd"))
                sdw, sd0 = get(kg, "mc_sd", "with"), get(kg, "mc_sd", "without")
                order = get(kg, "mc_sd", "order")
                order = order.split(", ") if isinstance(order, str) else ["median", "mean", "p95"]
                for st in ("median", "mean", "p95"):
                    i = order.index(st)
                    # the main code records no spread for these; its own is taken equal to the checker's (same estimator,
                    # same number of modules)
                    c.m(f"{n}.with.{st}", g["with"][st], get(sdw, i), get(kg, "with_thermal", st), get(sdw, i))
                    c.m(f"{n}.without.{st}", rec["without"][st], get(sd0, i), get(kg, "without_thermal", st), get(sd0, i))
                sdi = get(kg, "mc_sd", "increase_pct_points")
                for st, key in (("median_diff", "increase_median_pct_points"), ("mean_diff", "increase_mean_pct_points"),
                                ("p95_diff", "increase_p95_pct_points")):
                    i = order.index(st.split("_")[0])
                    c.m(f"{n}.{st}_pp", 100.0 * g[st], get(sdi, i), get(kg, key), get(sdi, i))
        for model in ("Geslin", "KIT"):
            pr = l["pairs"][model]
            kp = get(kc, "pairs_needed", model, "levers", lab)
            c.m(f"C.{l['id']}.{model}.delta", pr["delta"], pr["delta_mc_sd"], get(kp, "delta"), get(kp, "delta_mc_sd"))
            c.d(f"C.{l['id']}.{model}.sd_pair (Monte Carlo, 1e-2 relative)", pr["sd_pair"], get(kp, "sd_pair_difference"),
                rel=1e-2)
    meds = get(kc, "band_median_labels")
    for b in ("warm", "cold"):
        mine = Cc["V7"]["power"]["cases"][b]
        theirs = get(kc, "V7_power", b)
        # n is computed from each code's own simulated delta and spread of the pair difference (Part C (3)), so it is a
        # Monte Carlo quantity; its spread is taken from delta's, n being proportional to delta^-2 (D112)
        lab = get(meds, b)
        lm = [l for l in Cc["levers"] if checker_label(l["id"], [lab]) == lab]
        pm, pk = (lm[0]["pairs"]["Geslin"] if lm else MISSING), get(kc, "pairs_needed", "Geslin", "levers", lab)
        if lm and pk is not MISSING:
            c.m(f"C.V7.n.{b}", mine["pairs"], 2.0 * mine["pairs"] * pm["delta_mc_sd"] / abs(pm["delta"]),
                get(theirs, "pairs"), 2.0 * get(theirs, "pairs") * get(pk, "delta_mc_sd") / abs(get(pk, "delta")))
        else:
            c.missing.append({"name": f"C.V7.n.{b}"})
        c.m(f"C.V7.power.{b}", mine.get("power", MISSING), mine.get("power_mc_sd", MISSING),
            get(theirs, "simulated_power"), get(theirs, "mc_sd_of_power"))


def verdicts(c, S, K):
    ks = K["scorecard"]
    for r in S["rows"]:
        kr = get(ks, r["id"])
        theirs = get(kr, "holds")
        c.verdicts.append({"id": r["id"], "main": r["holds"], "checker": theirs, "pass": r["holds"] == theirs})
        kcl = get(kr, "clauses")
        mine = list(r["clauses"].values())
        if kcl is not MISSING and len(kcl) == len(mine):
            for i, (a, x) in enumerate(zip(mine, kcl)):
                c.verdicts.append({"id": f"{r['id']} clause {i + 1}", "main": a, "checker": x.get("holds"),
                                   "checker_clause": x.get("clause"), "main_clause": list(r["clauses"])[i],
                                   "pass": a == x.get("holds")})
        else:
            c.verdicts.append({"id": f"{r['id']} clauses", "main": mine, "checker": None if kcl is MISSING else
                               [x.get("holds") for x in kcl], "pass": None,
                               "note": "clause lists differ in length; compared by verdict only"})


def tail_expected(rows, df_of):
    """The number of rows expected beyond 2 and beyond 3 standard deviations by chance alone, each row's z taken as t
    with df_of(row) degrees of freedom (Welch's for two estimated standard deviations; infinite for an analytic one)."""
    from scipy import stats
    e2 = e3 = 0.0
    for r in rows:
        df = df_of(r)
        if df is None or not math.isfinite(df):
            e2 += 2 * stats.norm.sf(2.0)
            e3 += 2 * stats.norm.sf(3.0)
        else:
            e2 += 2 * stats.t.sf(2.0, df)
            e3 += 2 * stats.t.sf(3.0, df)
    return e2, e3


def welch_df(sa, sb, na, nb):
    va, vb = sa * sa, sb * sb
    den = (va * va / na if na else 0.0) + (vb * vb / nb if nb else 0.0)
    return (va + vb) ** 2 / den if den > 0 else math.inf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replicates", action="store_true",
                    help="attempt 2: interval ends against the replicate-measured spread (v2_replicates.json)")
    a = ap.parse_args()
    j = lambda *p: json.load(open(os.path.join(ROOT, *p)))
    A, B, Cc, S = j("results", "stage7_partA.json"), j("results", "stage7_partB.json"), j("results", "stage7_partC.json"), \
        j("results", "stage7_scorecard.json")
    K = j("verification", "stage7", "independent", "ind7_results.json")
    rep = j("verification", "stage7", "v2_replicates.json") if a.replicates else None
    attempt = 2 if a.replicates else 1
    c = Cmp(rep)
    part_a(c, A, K)
    part_b(c, B, K)
    part_c(c, Cc, K)
    verdicts(c, S, K)
    det_fail = [x for x in c.det if not x["pass"]]
    end_fail = [x for x in c.end if not x["pass"]]
    mc_far = [x for x in c.mc if not x["pass"]]
    v_fail = [x for x in c.verdicts if x["pass"] is False]
    worst_det = max(c.det, key=lambda x: x["rel"])
    worst_end = max(c.end, key=lambda x: x["diff_in_sd"])
    worst_mc = max(c.mc, key=lambda x: x["diff_in_sd"])
    if rep is None:
        e_df = lambda r: welch_df(r["main_mc_sd"], r["checker_mc_sd"], 19, 19)
    else:
        e_df = lambda r: welch_df(r["main_mc_sd"], r["checker_mc_sd"], r["replicates"][0] - 1, r["replicates"][1] - 1)
    gap_like = lambda r: any(f".{w}." in r["name"] for w in ("with", "without")) or r["name"].endswith("_pp")
    m_df = lambda r: 19.0 if gap_like(r) else (19.0 if r["name"].startswith("A.power") else None)
    ee2, ee3 = tail_expected(c.end, e_df)
    me2, me3 = tail_expected(c.mc, m_df)
    res = {"attempt": attempt,
           "rule": "D108 V2: every deterministic number to 1e-9 relative, every interval end within three Monte Carlo "
                   "standard deviations of the difference, and every verdict",
           "sd_of_interval_ends": ("each code's 20 batches" if rep is None else
                                   f"each code's replicate runs with new seeds ({rep['replicates']} each; D112)"),
           "counts": {"deterministic": len(c.det), "deterministic_failed": len(det_fail),
                      "interval_ends": len(c.end), "interval_ends_beyond_3_sd": len(end_fail),
                      "interval_ends_beyond_2_sd": sum(x["diff_in_sd"] > 2 for x in c.end),
                      "interval_ends_expected_beyond_2_sd_by_chance": ee2,
                      "interval_ends_expected_beyond_3_sd_by_chance": ee3,
                      "verdicts_and_clauses": len(c.verdicts), "verdicts_failed": len(v_fail),
                      "beside_monte_carlo_estimates": len(c.mc), "beside_beyond_3_sd": len(mc_far),
                      "beside_beyond_2_sd": sum(x["diff_in_sd"] > 2 for x in c.mc),
                      "beside_expected_beyond_2_sd_by_chance": me2, "beside_expected_beyond_3_sd_by_chance": me3,
                      "beside_rms_z": math.sqrt(sum(x["diff_in_sd"] ** 2 for x in c.mc) / len(c.mc)),
                      "interval_ends_rms_z": math.sqrt(sum(x["diff_in_sd"] ** 2 for x in c.end) / len(c.end)),
                      "not_compared_missing_on_one_side": len(c.missing)},
           "worst_deterministic": worst_det, "worst_interval_end": worst_end, "worst_beside": worst_mc,
           "deterministic_failed": det_fail, "interval_ends_failed": end_fail, "verdicts_failed": v_fail,
           "beside_beyond_3_sd": mc_far, "verdicts": c.verdicts, "missing": c.missing,
           "deterministic": c.det, "interval_ends": c.end, "beside": c.mc,
           "expected_counts_note": "post hoc (D112): each row's z taken as t with Welch's degrees of freedom of its two "
                                   "estimated standard deviations (19 per batch estimate, replicates minus one per "
                                   "replicate estimate), or normal where a standard deviation is analytic"}
    res["pass"] = not det_fail and not end_fail and not v_fail
    out = os.path.join(HERE, f"v2_attempt{attempt}")
    json.dump(res, open(out + ".json", "w"), indent=1)
    k = res["counts"]
    lines = [f"# V2, attempt {attempt}: the main analysis against the independent recomputation", "",
             f"Rule (D108): every deterministic number to 1e-9 relative, every interval end within three Monte Carlo "
             f"standard deviations of the difference, every verdict. Spread of the interval ends: {res['sd_of_interval_ends']}.", "",
             f"Deterministic numbers compared: {k['deterministic']}; outside 1e-9 relative: {k['deterministic_failed']}. "
             f"Largest relative difference: {worst_det['rel']:.3g} ({worst_det['name']}).",
             f"Interval ends compared: {k['interval_ends']}; beyond three standard deviations: {k['interval_ends_beyond_3_sd']} "
             f"(expected by chance {ee3:.1f}); beyond two: {k['interval_ends_beyond_2_sd']} (expected {ee2:.1f}); "
             f"root mean square z {k['interval_ends_rms_z']:.2f}. Largest: {worst_end['diff_in_sd']:.2f} ({worst_end['name']}).",
             f"Verdicts and clauses compared: {k['verdicts_and_clauses']}; disagreeing: {k['verdicts_failed']}.",
             f"Beside, Monte Carlo estimates that are not interval ends: {k['beside_monte_carlo_estimates']}; beyond three "
             f"standard deviations {k['beside_beyond_3_sd']} (expected by chance {me3:.1f}), beyond two "
             f"{k['beside_beyond_2_sd']} (expected {me2:.1f}); root mean square z {k['beside_rms_z']:.2f}. Largest: "
             f"{worst_mc['diff_in_sd']:.2f} ({worst_mc['name']}).",
             f"Keys present on one side only (not compared): {k['not_compared_missing_on_one_side']}.", "",
             "| Prediction | Main | Checker |", "|---|---|---|"]
    for v in c.verdicts:
        if " " not in v["id"]:
            lines.append(f"| {v['id']} | {'holds' if v['main'] else 'fails'} | {'holds' if v['checker'] else 'fails'} |")
    for title, rows in (("Deterministic numbers outside 1e-9", det_fail), ("Interval ends beyond three standard deviations", end_fail),
                        ("Verdicts that disagree", v_fail)):
        if rows:
            lines += ["", f"## {title}", ""] + [f"- {json.dumps(r)}" for r in rows]
    lines += ["", f"V2, attempt {attempt}: {'passes' if res['pass'] else 'fails'}."]
    open(out + ".md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[2:9]))
    print(f"V2 attempt {attempt}: {'PASS' if res['pass'] else 'FAIL'}")
    return res["pass"]


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
