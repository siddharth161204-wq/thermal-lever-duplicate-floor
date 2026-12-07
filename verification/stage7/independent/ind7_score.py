"""Independent checker of Stage 7: the verdicts of P1 to P7 (DECISIONS.md D109), each sub-clause from point values.

If the fallback of D102 (5) is used (c < 2 %), P1 to P5 are scored on the -ln lambda form and say so; the registered
form's values are reported beside. The point values score; the intervals are reported beside each verdict
(`intervals`), from the scored form's registered bootstrap (D103 (2)), Stage 2's form (D103 (3)) and the shares'
sd_sh (D103 (5)); Part C's Monte Carlo quantities carry their Monte Carlo standard deviations instead.
"""
import ind7_common as CM
import ind7_partC as PC

# D109's thresholds at the precision of the archived files; each is checked against the value read by the caller
WARM_BAND_MAX = 0.019097399938944624      # +1.9097 % per K, the largest lever of Stage 4's warm band
WARM_BAND_MIN = -0.03454761765373426      # -3.4548 % per K, its smallest
GESLIN_P95 = 0.08717631863980334          # 8.7176 %, the Geslin floor's 95th percentile (P5)


def _clause(name, holds, got, want):
    return {"clause": name, "holds": bool(holds), "value": got, "rule": want}


def _ci(rec):
    """An interval record of the bootstrap, as [lo, hi] with its Monte Carlo standard deviations."""
    if rec is None:
        return None
    return {"ci95": rec["ci95"], "mc_sd": rec["mc_sd"]}


def score(A, B, C, warm_band, floors):
    if warm_band["max"] != WARM_BAND_MAX or warm_band["min"] != WARM_BAND_MIN:
        raise SystemExit("Stage 4's warm band read from the files differs from the thresholds of D109")
    if floors["Geslin"]["p95"] != GESLIN_P95:
        raise SystemExit("the Geslin floor's 95th percentile read from the files differs from D109")
    out = {}
    fallback = A["fallback_applies"] if A else None
    scored = A["scored_form"] if A else None
    if A is not None and not A["forms"][scored].get("defined"):
        out["P1_to_P5_not_scored"] = ("the scored form (%s) is not defined for every cell: %s"
                                      % (scored, A["forms"][scored].get("note", "")))
        A = None
    if A is not None:
        form = A["forms"][scored]
        pt = form["point"]
        reg = A["forms"]["reg"]["point"]
        bt = form.get("bootstrap_chi2", {})
        s2f = form.get("stage2_form", {})
        note = ("scored on the fallback of D102 (5), -ln lambda in place of ln L, since c = %.2f %% < 2 %%" % (100 * A["c"])
                if fallback else "scored on the registered form, ln L")
        # ---- P1
        s1, s2 = pt["s1_pct_per_K"] / 100.0, pt["s2_pct_per_K"] / 100.0
        cl = [_clause("s2 > 0", s2 > 0, 100 * s2, "s2 above zero"),
              _clause("s2 > s1", s2 > s1, [100 * s2, 100 * s1], "s2 above s1"),
              _clause("s2 > +1.9097 % per K", s2 > WARM_BAND_MAX, 100 * s2,
                      "s2 above the largest lever of Stage 4's warm band, %.16g %% per K" % (100 * WARM_BAND_MAX)),
              _clause("s1 in [-3.4548, +1.9097] % per K", WARM_BAND_MIN <= s1 <= WARM_BAND_MAX, 100 * s1,
                      "s1 inside Stage 4's warm band range, ends included")]
        out["P1"] = {"holds": all(c["holds"] for c in cl), "clauses": cl, "note": note,
                     "warm_band_range_pct_per_K": [100 * warm_band["min"], 100 * warm_band["max"]],
                     "intervals": {k: {"bootstrap_chi2_pct_per_K": _ci(bt.get(k + "_pct_per_K")),
                                       "stage2_form_z196_pct_per_K": s2f.get(k, {}).get("ci95_z196_pct_per_K"),
                                       "stage2_form_t3_pct_per_K": s2f.get(k, {}).get("ci95_t3_pct_per_K")}
                                   for k in ("s1", "s2")}}
        # ---- P2
        cl, iv = [], {}
        for pid in CM.HELD_IDS:
            p = A["packs"][pid]
            y_w = form["y_by_cell"][p["warm_cell"]]
            y_c = form["y_by_cell"][p["cool_cell"]]
            cl.append(_clause(f"{p['name']}: the warmer cell has the shorter L", y_w < y_c,
                              {"warm_cell": p["warm_cell"], "cool_cell": p["cool_cell"],
                               "L_cycles": p["L_cycles"], "scored_form_value_warm": y_w, "scored_form_value_cool": y_c},
                              "warm below cool in the scored form"))
            iv[pid] = {"d": _ci(bt.get(pid, {}).get("d")), "dL_cycles": _ci(bt.get(pid, {}).get("dL_cycles"))}
        out["P2"] = {"holds": all(c["holds"] for c in cl), "clauses": cl, "note": note, "intervals": iv}
        # ---- P3
        beta = pt["beta"]
        out["P3"] = {"holds": bool(0.75 <= beta <= 1.33),
                     "clauses": [_clause("0.75 <= beta <= 1.33", 0.75 <= beta <= 1.33, beta,
                                         "beta between 0.75 and 1.33, ends included")],
                     "note": note, "beta_registered_form": reg["beta"], "beta_interp_beside": pt["beta_interp"],
                     "intervals": {"beta": _ci(bt.get("beta")),
                                   "beta_draws_left_out_for_s_b_zero": bt.get("sb_zero_draws_left_out_of_beta")}}
        # ---- P4
        cl, iv = [], {}
        for pid in CM.HELD_IDS:
            p = A["packs"][pid]
            y_w = form["y_by_cell"][p["warm_cell"]]
            y_c = form["y_by_cell"][p["cool_cell"]]
            first = y_w < y_c
            cl.append(_clause(f"{p['name']}: the warmer cell's share of throughput exceeds 0.5",
                              p["share_warm_tot"] > 0.5, p["share_warm_tot"], "share above 0.5"))
            cl.append(_clause(f"{p['name']}: the warmer cell reaches c first", first,
                              {"scored_form_value_warm": y_w, "scored_form_value_cool": y_c}, "warm first"))
            cl.append(_clause(f"{p['name']}: the warmer cell's L_Ah is the shorter",
                              p["L_Ah"]["warm"] < p["L_Ah"]["cool"], p["L_Ah"], "warm L_Ah below cool L_Ah"))
            iv[pid] = {"share_warm_tot_z196": p["share_warm_tot_ci95_z196"], "share_warm_tot_t3": p["share_warm_tot_ci95_t3"],
                       "d": _ci(bt.get(pid, {}).get("d")),
                       "dL_Ah": _ci(A["forms"]["reg"].get("bootstrap_chi2", {}).get(pid, {}).get("dL_Ah"))}
        out["P4"] = {"holds": all(c["holds"] for c in cl), "clauses": cl, "intervals": iv, "note": note +
                     ("; the L_Ah clause is scored on L_Ah as D102 (4) defines it, which the fallback does not replace"
                      if fallback else "")}
        # ---- P5
        cl, iv = [], {}
        for pid in CM.UNIFORM_IDS:
            v = pt[pid]["pair_diff"]
            cl.append(_clause(f"{CM.PACK_BY_ID[pid]['name']}: pair difference at most 8.7176 %", v <= GESLIN_P95,
                              100 * v, "at most the Geslin floor's 95th percentile, %.16g %%" % (100 * GESLIN_P95)))
            iv[pid] = _ci(bt.get(pid, {}).get("pair_diff"))
        out["P5"] = {"holds": all(c["holds"] for c in cl), "clauses": cl, "note": note, "intervals_fraction": iv,
                     "pair_differences_registered_form_pct": {pid: 100 * reg[pid]["pair_diff"] for pid in CM.UNIFORM_IDS}}
    # ---- P6
    if B is not None:
        d = B["reading"]["registered_within_cell_difference_K"]
        r = d / PC.SPREAD_REF
        out["P6"] = {"holds": bool(0.9 <= r <= 1.4),
                     "clauses": [_clause("0.9 <= within-cell difference / 0.471 <= 1.4", 0.9 <= r <= 1.4,
                                         {"dT_cell_K": d, "ratio": r}, "between 0.9 and 1.4 times 0.471 C, ends included")],
                     "note": "the resolved cell at h = 10 W/(m2 K), 25 C ambient, q = (1 x 5 A)^2 R(25 C)",
                     "beside_h_5_and_25_ratio_over_0.471": {
                         h: B["resolved"]["registered_1C_5Ah"][h]["ratio_over_0.471"] for h in ("h_5", "h_25")}}
    # ---- P7
    if C is not None:
        g = C["gaps"]["Geslin"]["arrangements"]["registered_equally_spaced"]["levers"]
        pn = C["pairs_needed"]["Geslin"]["levers"]
        cl = []
        meds = {}
        for bandname, lab in C["band_median_labels"].items():
            rec = g[lab]
            n = pn[lab]["pairs_needed"]
            meds[bandname] = {"label": lab, "thermal_share_analytic": rec["thermal_share_analytic"],
                              "thermal_share_simulated": rec["thermal_share_simulated"],
                              "thermal_share_simulated_mc_sd": rec["thermal_share_simulated_mc_sd"],
                              "median_increase_pct_points": rec["increase_median_pct_points"],
                              "pairs_needed": n, "delta": pn[lab]["delta"], "delta_mc_sd": pn[lab]["delta_mc_sd"]}
            cl.append(_clause(f"(a) thermal share below 5 % at the {bandname} median", rec["thermal_share_analytic"] < 0.05,
                              100 * rec["thermal_share_analytic"], "below 5 % (the analytic share of D107 (2))"))
            cl.append(_clause(f"(a) median gap increase below one percentage point at the {bandname} median",
                              rec["increase_median_pct_points"] < 1.0, rec["increase_median_pct_points"],
                              "the median of G with the thermal term minus the median without, below one percentage point"))
            # n is None when delta <= 0: no number of pairs detects the thermal term, so more than 1,000 are needed
            cl.append(_clause(f"(b) more than 1,000 pairs needed at the {bandname} median",
                              (n is None) or (n > 1000), n,
                              "above 1,000 pairs (none, when delta <= 0, counts as above: no n detects it)"))
        worst_label, worst = max(C["measures_52"]["levers"].items(),
                                 key=lambda kv: kv[1]["measure_ii_relative_change_in_mean_ageing_rate_pct"])
        cl.append(_clause("(c) no lever implies a relative change in the mean cell ageing rate of 0.1 % or more",
                          worst["measure_ii_relative_change_in_mean_ageing_rate_pct"] < 0.1,
                          {"largest_pct": worst["measure_ii_relative_change_in_mean_ageing_rate_pct"],
                           "lever": worst_label}, "every lever of the band below 0.1 %"))
        out["P7"] = {"holds": all(c["holds"] for c in cl), "clauses": cl, "band_medians": meds,
                     "note": "under the Geslin floor at 0.471 C with the registered offsets (D107 (2) to (4))"}
    out["fallback_applies"] = fallback
    out["scored_form"] = scored
    out["verdicts"] = {k: out[k]["holds"] for k in ("P1", "P2", "P3", "P4", "P5", "P6", "P7") if k in out}
    out["not_scored"] = [k for k in ("P1", "P2", "P3", "P4", "P5", "P6", "P7") if k not in out]
    return out
