#!/usr/bin/env python3
"""Stage 7: the scoring of predictions_stage7.md by the rules fixed in DECISIONS.md D109 before any outcome was opened.

The point values score; the intervals are reported beside each verdict. If the fallback of D102 (5) is used, P1 to P5
are scored on it and the scorecard says so. Two readings of the rules' words are fixed here, in the code pushed before
any outcome was opened: in P7 (a) "exceeds ... by less than one percentage point" holds whenever the difference of the
medians is below one percentage point, a negative difference included; in P7 (b) a lever whose effect delta is not
positive has no finite number of pairs, which counts as more than 1,000.

Reads results/stage7_partA.json, results/stage7_partB.json, results/stage7_partC.json.
Writes results/stage7_scorecard.json and results/stage7_scorecard.md.

Usage: python3 -I src/stage7/s7_score.py
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
for _p in (os.path.join(SRC, "stage4"), os.path.join(SRC, "stage5"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import s7_common as C                     # noqa: E402
import s5_inputs as S5                    # noqa: E402

HELD = ("P32.5/+25.0", "P32.5/-25.0", "P32.5/-12.5")
UNIFORM = ("P20.0/0.0", "P32.5/0.0", "P45.0/0.0")


def warm_band():
    kit = S5.kit_levers()
    warm = {p: 100.0 * v["warm"]["s"] for p, v in kit.items()}
    hi_p, lo_p = max(warm, key=warm.get), min(warm, key=warm.get)
    if round(warm[hi_p], 4) != 1.9097 or hi_p != "10-90 0.33/0.33C" or round(warm[lo_p], 4) != -3.4548:
        raise SystemExit("Stage 4's warm band differs from D109")
    return warm[lo_p], warm[hi_p]


def fmt(x, d=4):
    return "none" if x is None else f"{x:+.{d}f}"


def score(A, B, Cc):
    pt = A["registered"]["point"]
    q = A["registered"]["bootstrap"]["q"]
    fb = bool(A["fallback_used"])
    form = A["registered"]["form"]
    lo, hi = warm_band()
    geslin_p95 = S5.noise()["Geslin"]["p95"]
    rows = []

    def ci(k):
        return q[k]["ci95"]

    # P1
    s1, s2, sb = pt["s1"], pt["s2"], pt["s_b"]
    clauses = {"s2 > 0": s2 > 0, "s2 > s1": s2 > s1, "s2 > +1.9097": s2 > hi, "s1 within -3.4548 to +1.9097": lo <= s1 <= hi}
    rows.append({"id": "P1", "question": "Do the levers between the uniform packs fall where the bands of Stages 2 and 3 put them: "
                 "s2 (32.5 to 45 C) positive, above s1 (20 to 32.5 C) and above the warm band's largest lever, with s1 inside "
                 "the warm band?",
                 "rule": "s2 > 0, s2 > s1, s2 > +1.9097 % per K, and -3.4548 <= s1 <= +1.9097 % per K",
                 "predicted": "s1 +1.5, s2 +6.2, s_b +3.8 % per K; uncertain (the clause on s1 at risk)",
                 "observed": {"s1": s1, "s2": s2, "s_b": sb}, "intervals": {"s1": ci("s1"), "s2": ci("s2"), "s_b": ci("s_b")},
                 "stage2_form": A["registered"]["stage2_form"], "clauses": clauses, "holds": all(clauses.values())})
    # P2
    cl2 = {p: pt[f"d|{p}"] < 0 for p in HELD}
    rows.append({"id": "P2", "question": "In each of the three held-apart packs, does the warmer cell have the shorter lifetime L?",
                 "rule": "d_p = ln(L_w / L_c) < 0 in each held-apart pack",
                 "predicted": "L_w / L_c about 0.38 in both 25 K packs and 0.62 in the 12.5 K pack; likely",
                 "observed": {p: {"d": pt[f"d|{p}"], "L_w_over_L_c": math.exp(pt[f"d|{p}"])} for p in HELD},
                 "intervals": {p: ci(f"d|{p}") for p in HELD}, "clauses": cl2, "holds": all(cl2.values())})
    # P3
    beta = pt["beta"]
    rows.append({"id": "P3", "question": "Does the recovery coefficient beta = s_w / s_b lie between 0.75 and 1.33?",
                 "rule": "0.75 <= beta <= 1.33", "predicted": "beta 1.0 (plausible 0.85 to 1.2); likely",
                 "observed": {"beta": beta, "s_w": pt["s_w"], "s_b": sb, "beta_piecewise": pt.get("beta_piecewise")},
                 "intervals": {"beta": ci("beta"), "s_w": ci("s_w")}, "clauses": {"0.75 <= beta <= 1.33": 0.75 <= beta <= 1.33},
                 "holds": 0.75 <= beta <= 1.33})
    # P4
    held = {h["pack"]: h for h in A["held"]}
    cl4, obs4, int4 = {}, {}, {}
    for p in HELD:
        h = held[p]
        cl4[f"{p}: warm share > 0.5"] = h["share_total"] > 0.5
        cl4[f"{p}: warm cell reaches c first"] = bool(h["warm_first"])
        cl4[f"{p}: warm cell's L_Ah shorter"] = bool(h["warm_L_Ah_shorter"])
        obs4[p] = {"warm": h["warm"], "cool": h["cool"], "share_total": h["share_total"],
                   "share_discharge": h["share_discharge"], "share_to_first_crossing": h["share_to_first_crossing"],
                   "first_to_reach_c": h["first_to_reach_c"], "L_Ah_warm": h["L_Ah_warm"], "L_Ah_cool": h["L_Ah_cool"],
                   "ageing_goes_with_throughput": h["ageing_goes_with_throughput"]}
        int4[p] = {"share_total_pm_1.96_sd_sh": A["shares"]["total"][p]["z"], "share_total_t3": A["shares"]["total"][p]["t3"],
                   "dL_Ah": ci(f"dL_Ah|{p}") if f"dL_Ah|{p}" in q else None}
    rows.append({"id": "P4", "question": "In each held-apart pack, does the warmer cell carry more than half the throughput, reach "
                 "the common loss level first, and have the shorter lifetime in Ah of its own throughput?",
                 "rule": "in each held-apart pack: warm share of total throughput > 0.5, warm cell reaches c first, warm L_Ah shorter",
                 "predicted": "warm share about 0.57 (25 K packs) and 0.53 (12.5 K pack); L_Ah ratio 0.51 and 0.70; likely",
                 "observed": obs4, "intervals": int4, "clauses": cl4, "holds": all(cl4.values())})
    # P5
    cl5 = {p: pt[f"pair_diff|{p}"] <= geslin_p95 for p in UNIFORM}
    rows.append({"id": "P5", "question": "Is each uniform pack's pair difference |L_B1 - L_B2| / mean at most the Geslin floor's "
                 "95th percentile (8.7176 %)?",
                 "rule": "pair difference <= 8.7176 % in each uniform pack",
                 "predicted": "P20.0/0.0 7.6 %, P45.0/0.0 4.9 %, P32.5/0.0 3.0 %; uncertain (the 20 C pair)",
                 "observed": {p: 100.0 * pt[f"pair_diff|{p}"] for p in UNIFORM},
                 "intervals": {p: [100.0 * x for x in ci(f"pair_diff|{p}")] for p in UNIFORM},
                 "threshold_pct": 100.0 * geslin_p95, "clauses": cl5, "holds": all(cl5.values())})
    # P6
    dT = B["registered"]["dT_cell_K"]
    beside6 = {f"h = {r['h']:g}, {r['heat_key']}": r["dT_cell_K"] for r in B["resolved"]}
    ok6 = 0.9 * 0.471 <= dT <= 1.4 * 0.471
    rows.append({"id": "P6", "question": "At the model paper's conditions (1C discharge, 25 C ambient), is the resolved cell's "
                 "hottest-minus-coldest difference at h = 10 W/(m2 K) between 0.9 and 1.4 times the paper's 0.471 C?",
                 "rule": "0.4239 <= dT <= 0.6594 K (0.9 and 1.4 times 0.471)",
                 "predicted": "0.524 K, 1.11 times 0.471 and 2.31 times 0.227 C; likely",
                 "observed": {"dT_cell_K": dT, "over_0.471": B["registered"]["over_0.471"], "over_0.227": B["registered"]["over_0.227"]},
                 "intervals": {"bracket_h_and_heat": beside6,
                               "radial_beside": {f"h = {r['h']:g}": {"hottest_minus_coldest_K": r["hottest_minus_coldest_K"],
                                                                      "core_minus_surface_K": r["core_minus_surface_K"]}
                                                 for r in B["radial"]["rows"]}},
                 "clauses": {"0.9 x 0.471 <= dT <= 1.4 x 0.471": ok6}, "holds": ok6})
    # P7
    med = Cc["band_medians"]
    a_share = {b: med[b]["share_analytic"] < 0.05 for b in ("warm", "cold")}
    a_gap = {b: med[b]["median_gap_diff_pp"] < 1.0 for b in ("warm", "cold")}
    b_pairs = {b: (med[b]["pairs_needed_Geslin"] is None or med[b]["pairs_needed_Geslin"] > 1000) for b in ("warm", "cold")}
    worst = Cc["largest_rate_change"]
    c_rate = abs(worst["ii_rate_change_rel"]) < 0.001
    cl7 = {"(a) share < 5 % at the warm median": a_share["warm"], "(a) share < 5 % at the cold median": a_share["cold"],
           "(a) median gap rise < 1 pp at the warm median": a_gap["warm"],
           "(a) median gap rise < 1 pp at the cold median": a_gap["cold"],
           "(b) more than 1,000 pairs at the warm median": b_pairs["warm"],
           "(b) more than 1,000 pairs at the cold median": b_pairs["cold"],
           "(c) no lever of the band implies a rate change of 0.1 % or more": c_rate}
    rows.append({"id": "P7", "question": "Under the Geslin floor with 0.471 C across a four-cell module, is the thermal share of "
                 "the within-module variance of ln L below 5 % and the median gap's rise below one percentage point at both "
                 "band medians; does the paired comparison of 0.471 against 0.227 C need more than 1,000 pairs at both; and "
                 "does no lever of the band imply a change of 0.1 % or more in the module's mean cell ageing rate?",
                 "rule": "(a) share < 5 % and median gap rise < 1 pp at both band medians; (b) > 1,000 pairs at both; "
                         "(c) every band lever's rate change < 0.1 %",
                 "predicted": "(a) shares 0.52 and 3.83 %, gap rises about 0.02 and 0.17 pp; (b) about 390,000 and 6,900 pairs; "
                              "(c) largest 0.016 % (-11.59 % per K); likely",
                 "observed": {"warm": {k: med["warm"][k] for k in ("s_pct_per_K", "share_analytic", "share_simulated",
                                                                    "median_gap_diff_pp", "mean_gap_diff_pp", "pairs_needed_Geslin",
                                                                    "modules_needed_Geslin", "pairs_needed_KIT")},
                              "cold": {k: med["cold"][k] for k in ("s_pct_per_K", "share_analytic", "share_simulated",
                                                                    "median_gap_diff_pp", "mean_gap_diff_pp", "pairs_needed_Geslin",
                                                                    "modules_needed_Geslin", "pairs_needed_KIT")},
                              "largest_rate_change": worst},
                 "intervals": {"note": "no interval is registered for Part C; Monte Carlo standard deviations are in results/stage7_partC.json"},
                 "clauses": cl7, "holds": all(cl7.values())})
    for r in rows:
        r["verdict"] = "holds" if r["holds"] else "fails"
        if fb and r["id"] in ("P1", "P2", "P3", "P4", "P5"):
            r["fallback_note"] = f"scored on the fallback of D102 (5): {form}"
    return {"rules": "DECISIONS.md D109", "fallback_used": fb, "registered_form": form, "c": A["c"],
            "readings_fixed_before_outcomes": [
                "P7 (a): the median gap's rise is below one percentage point, a negative difference included",
                "P7 (b): a lever whose effect is not positive needs no finite number of pairs, counted as more than 1,000"],
            "rows": rows, "held": sum(r["holds"] for r in rows), "of": len(rows)}


def write_md(sc, path):
    lines = ["| Prediction | Rule | Predicted | Found | Verdict |", "|---|---|---|---|---|"]
    for r in sc["rows"]:
        o = r["observed"]
        if r["id"] == "P1":
            found = (f"s1 {fmt(o['s1'])} [{fmt(r['intervals']['s1'][0])}, {fmt(r['intervals']['s1'][1])}], "
                     f"s2 {fmt(o['s2'])} [{fmt(r['intervals']['s2'][0])}, {fmt(r['intervals']['s2'][1])}], "
                     f"s_b {fmt(o['s_b'])} [{fmt(r['intervals']['s_b'][0])}, {fmt(r['intervals']['s_b'][1])}] % per K")
        elif r["id"] == "P2":
            found = "; ".join(f"{p} L_w/L_c {o[p]['L_w_over_L_c']:.3f} (d {fmt(o[p]['d'])} [{fmt(r['intervals'][p][0])}, "
                              f"{fmt(r['intervals'][p][1])}])" for p in HELD)
        elif r["id"] == "P3":
            found = f"beta {o['beta']:.4f} [{r['intervals']['beta'][0]:.4f}, {r['intervals']['beta'][1]:.4f}]"
        elif r["id"] == "P4":
            found = "; ".join(f"{p} share {o[p]['share_total']:.4f}, first {o[p]['first_to_reach_c']}, "
                              f"L_Ah {o[p]['L_Ah_warm']:.0f} against {o[p]['L_Ah_cool']:.0f} Ah" for p in HELD)
        elif r["id"] == "P5":
            found = "; ".join(f"{p} {o[p]:.2f} % [{r['intervals'][p][0]:.2f}, {r['intervals'][p][1]:.2f}]" for p in UNIFORM)
        elif r["id"] == "P6":
            found = f"{o['dT_cell_K']:.4f} K, {o['over_0.471']:.3f} times 0.471 and {o['over_0.227']:.3f} times 0.227 C"
        else:
            w, c = o["warm"], o["cold"]
            found = (f"shares {100 * w['share_analytic']:.3f} and {100 * c['share_analytic']:.3f} %; median gap rises "
                     f"{w['median_gap_diff_pp']:+.3f} and {c['median_gap_diff_pp']:+.3f} pp; pairs {w['pairs_needed_Geslin']} and "
                     f"{c['pairs_needed_Geslin']}; largest rate change {o['largest_rate_change']['ii_rate_change_pct']:.4f} % "
                     f"({o['largest_rate_change']['id']})")
        lines.append(f"| {r['id']} | {r['rule']} | {r['predicted']} | {found} | {r['verdict']} |")
    open(path, "w").write("\n".join(lines) + "\n")


def main():
    A = json.load(open(C.path("results", "stage7_partA.json")))
    B = json.load(open(C.path("results", "stage7_partB.json")))
    Cc = json.load(open(C.path("results", "stage7_partC.json")))
    sc = score(A, B, Cc)
    json.dump(sc, open(C.path("results", "stage7_scorecard.json"), "w"), indent=1, default=C._default)
    write_md(sc, C.path("results", "stage7_scorecard.md"))
    for r in sc["rows"]:
        print(r["id"], r["verdict"], {k: v for k, v in r["clauses"].items() if not v} or "")
    print(f"{sc['held']} of {sc['of']} hold")


if __name__ == "__main__":
    main()
