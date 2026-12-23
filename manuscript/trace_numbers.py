#!/usr/bin/env python3
"""Brief 39: every number of the manuscript, resolved from the results files of the repository.

Each key names one number, the file it comes from, the path inside that file (or a function of named values in
results files, for a count, a range or a sum over a file), and how it is printed. `numbers.tex` defines \\val{key}
for LaTeX; `numbers.json` keeps every key with its source and raw value for the check (numbers_check.py).

No number is typed here. Where a key is a function of several values (a smallest, a largest, a count), the function
reads them from the file; it computes no new statistic.

Usage: python3 -I manuscript/trace_numbers.py
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(ROOT, "results")
_cache = {}


def J(rel, *path):
    f = os.path.join(ROOT, rel)
    if f not in _cache:
        _cache[f] = json.load(open(f, encoding="utf-8"))
    x = _cache[f]
    for p in path:
        x = x[p] if isinstance(x, dict) else x[int(p)]
    return x


def CSV(rel):
    f = os.path.join(ROOT, rel)
    if f not in _cache:
        with open(f, newline="", encoding="utf-8") as h:
            _cache[f] = list(csv.DictReader(l for l in h if not l.startswith("#")))
    return _cache[f]


# --------------------------------------------------------------------------------------------- printing
def fmt(v, kind, d=None):
    if kind == "int":
        s = "{:,}".format(int(round(v)))
    elif kind == "f":
        s = "%.*f" % (d, v)
    elif kind == "pct":                       # a fraction printed in per cent
        s = "%.*f" % (d, 100.0 * v)
    elif kind == "sgn":                       # signed, the plus written
        s = ("+" if v > 0 else "") + "%.*f" % (d, v)
    elif kind == "abs":
        s = "%.*f" % (d, abs(v))
    elif kind == "sci":                       # one significant figure, as a x 10^b
        e = len(str(int(abs(v)))) - 1
        m = int(round(v / 10 ** e))
        if m == 10:
            m, e = 1, e + 1
        s = "%d \\times 10^{%d}" % (m, e)
        return "$" + s + "$"
    elif kind == "text":
        s = str(v)
    else:
        raise SystemExit("unknown kind " + kind)
    return s.replace("-", "$-$") if kind != "text" else s


# --------------------------------------------------------------------------------------------- the verdicts
def verdicts():
    """Each stage's predictions as held, failed or not scored, read from its scorecard."""
    out = {}
    d = J("results/prediction_scorecard.json")
    out[1] = {k: ("held" if v["held"] else "failed") for k, v in d.items()}
    d = J("results/stage2_scorecard.json")
    out[2] = {k: ("held" if v["held"] else "failed") for k, v in d.items() if k.startswith("P")}
    d = J("results/stage3_scorecard.json")
    out[3] = {k: ("not scored" if not v["scored"] else "held" if v["held"] else "failed")
              for k, v in d.items() if k.startswith("P")}
    d = J("results/stage4_scorecard.json")
    out[4] = {k: ("held" if v["held"] else "failed") for k, v in d.items() if k.startswith("P")}
    d = J("results/stage5_scorecard.json")["scorecard"]
    out[5] = {k: ("held" if v["held"] else "failed") for k, v in d.items() if k.startswith("P")}
    d = J("results/stage6_scorecard.json")
    out[6] = {k: ("held" if v["holds"] else "failed") for k, v in d.items() if k.startswith("P")}
    d = J("results/stage7_scorecard.json")["rows"]
    out[7] = {r["id"]: ("held" if r["verdict"] in ("Held", "held", "holds", True) else "failed") for r in d}
    d = J("results/stage8_scorecard.json")["rows"]
    out[8] = {r["prediction"]: ("held" if r["verdict"] == "holds" else "failed") for r in d}
    d = J("results/stage9_scorecard.json")["registered"]
    out[9] = {k: ("held" if v["verdict"] == "holds" else "failed") for k, v in d.items()}
    return out


# The four groups of failures, as the Results name them (a reading of each failed prediction's subject).
FAIL_GROUPS = {"lever": [(1, "P1"), (1, "P5"), (2, "P1"), (3, "P3"), (3, "P10"), (6, "P2"), (6, "P7"), (7, "P1")],
               "floor": [(2, "P4"), (3, "P5"), (6, "P8"), (7, "P5"), (9, "P6")],
               "replicate": [(2, "P5"), (3, "P7"), (5, "P3"), (5, "P7")],
               "module": [(1, "P4"), (4, "P2"), (4, "P5"), (4, "P7")]}


def fail_group(g):
    v = verdicts()
    failed = {(s, p) for s, ps in v.items() for p, x in ps.items() if x == "failed"}
    grouped = {k for ks in FAIL_GROUPS.values() for k in ks}
    if failed != grouped:
        raise SystemExit("the failure groups do not cover the failed predictions: %s" % sorted(failed ^ grouped))
    return len(FAIL_GROUPS[g])


def count(kind):
    return sum(1 for ps in verdicts().values() for x in ps.values() if kind is None or x == kind)


# --------------------------------------------------------------------------------------------- helpers over files
def levers():
    return CSV("results/stage7_partC_levers.csv")


def lever_ids(ids):
    return [float(l["s_pct_per_K"]) for l in levers() if l["id"] in ids]


def kit_secant(sec):
    return [float(l["s_pct_per_K"]) for l in levers() if l["id"].startswith("KIT ") and l["id"].endswith(sec)]


def p11(field, agg):
    d = J("results/stage8_summary.json", "registered", "partC_p11")
    return agg(v[field] for v in d.values())


def stage8_test(label):
    return J("results/stage8_results.json", "t", label)


def offsets_sd(label):
    return R8("t/%s/partC/v_T_K2" % label) ** 0.5


def exp4(chamber, dT, floor):
    return J("results/stage4_paper_numbers.json", "experiment", chamber + "_central", "%d K %s" % (dT, floor), "n")


def exp4_band(chamber, dT, floor, agg):
    rows = [r for r in CSV("results/stage4_experiment.csv") if r["part"] == "C2" and r["chamber"].startswith(chamber)
            and float(r["dT_K"]) == dT and r["floor"] == floor]
    if not rows:
        raise SystemExit("no Stage 4 rows for %s %s %s" % (chamber, dT, floor))
    return agg(int(r["n_pairs"]) for r in rows)


def cal(part, field, agg):
    return agg(x[field] for x in J("manuscript/calibration_check.json")[part])


def s7_pack(pack, which):
    return J("results/stage7_paper_numbers.json", "held", "packs", pack, which)


REGISTERED_P11 = ["M1_NMC_Unaged_R0_T10", "M1_NMC_Unaged_R0_T25", "M1_NMC_Unaged_R0_T40", "M2_NMC_Unaged_R1_T10",
                  "M2_NMC_Unaged_R1_T25", "M2_NMC_Unaged_R1_T40", "M1_NMC_Unaged_R3_T10", "M1_NMC_Unaged_R3_T25",
                  "M1_NMC_Unaged_R3_T40"]
S8P = "results/stage8_paper_numbers.json"
S8S = "results/stage8_summary.json"
S8R = "results/stage8_results.json"
P0 = "results/part0_test32.json"


def R8(key):
    return J(S8R, key)


def f6_tests():
    """The tests drawn in Fig. 6: those with the resolved cell's inside difference and mean for all four cells."""
    d = J(S8R)
    labs = sorted({k.split("/")[1] for k in d if k.startswith("t/") and k.endswith("/partB/ratio1")})
    n = 0
    for lab in labs:
        if d.get("t/%s/partB/ratio1" % lab) is None:
            continue
        v = [d.get("t/%s/c/%d/%s" % (lab, i, f)) for i in (1, 2, 3, 4) for f in ("inside_dT_K", "mean_less_tc_K")]
        n += all(x is not None for x in v)
    return n


def p11_tests(test):
    """A count over the nine registered modules' rows of results/stage8_tests.csv."""
    rows = [r for r in CSV("results/stage8_tests.csv") if r["label"] in REGISTERED_P11]
    if len(rows) != len(REGISTERED_P11):
        raise SystemExit("registered modules not all in stage8_tests.csv")
    return sum(1 for r in rows if test(r))


def p11_lever(j, field, agg):
    """A registered lever's value over the nine registered modules (results/stage8_results.json t/<label>/partC/j)."""
    return agg(R8("t/%s/partC/%d/%s" % (lab, j, field)) for lab in REGISTERED_P11)


def band_signed_median(band):
    ids = {"warm": lambda i: (i.startswith("KIT ") and i.endswith("25 to 40 C")) or i == "Sandia NMC 25 to 35 C",
           "cold": lambda i: (i.startswith("KIT ") and i.endswith("10 to 25 C"))
           or (i.startswith("Sandia ") and i.endswith("15 to 25 C"))}[band]
    v = sorted(float(l["s_pct_per_K"]) for l in levers() if ids(l["id"]))
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def eff(name, part="estimate"):
    return R8("A/effect/S_mean/test32_aged/all/%s/%s" % (name, part))


# --------------------------------------------------------------------------------------------- the table of numbers
# key: (source text, function giving the raw value, kind, decimals)
N = {
    "title": ("manuscript/titles.md, first title", lambda: open(os.path.join(HERE, "titles.md"), encoding="utf-8")
              .read().split("\n1. ", 1)[1].split("\n", 1)[0].strip(), "text", None),
    # registration
    "n_pred": ("every stage's scorecard", lambda: count(None), "int", None),
    "n_held": ("every stage's scorecard", lambda: count("held"), "int", None),
    "n_failed": ("every stage's scorecard", lambda: count("failed"), "int", None),
    "n_unscored": ("every stage's scorecard", lambda: count("not scored"), "int", None),
    "fail_lever": ("scorecards; FAIL_GROUPS", lambda: fail_group("lever"), "int", None),
    "fail_floor": ("scorecards; FAIL_GROUPS", lambda: fail_group("floor"), "int", None),
    "fail_replicate": ("scorecards; FAIL_GROUPS", lambda: fail_group("replicate"), "int", None),
    "fail_module": ("scorecards; FAIL_GROUPS", lambda: fail_group("module"), "int", None),
    # floor
    "floorG_mean_pct": ("inputs/floor.json mean", lambda: J("inputs/floor.json", "mean"), "pct", 1),
    "floorG_median_pct": ("inputs/floor.json median", lambda: J("inputs/floor.json", "median"), "pct", 1),
    "floorG_p95_pct": ("inputs/floor.json p95", lambda: J("inputs/floor.json", "p95"), "pct", 1),
    "floorG_pairs": ("inputs/floor.json n_pairs", lambda: J("inputs/floor.json", "n_pairs"), "int", None),
    "floorK_mean_pct": ("results/stage2_lever.json floor/mean", lambda: J("results/stage2_lever.json", "floor", "mean"), "pct", 1),
    "floorK_p95_pct": ("results/stage2_lever.json floor/p95", lambda: J("results/stage2_lever.json", "floor", "p95"), "pct", 1),
    "floorK_pairs": ("results/stage2_lever.json floor/pairs", lambda: J("results/stage2_lever.json", "floor", "pairs"), "int", None),
    "floorK_all_mean_pct": ("results/stage2_lever.json floor/all_pairs/mean", lambda: J("results/stage2_lever.json", "floor", "all_pairs", "mean"), "pct", 1),
    "floorK_all_p95_pct": ("results/stage2_lever.json floor/all_pairs/p95", lambda: J("results/stage2_lever.json", "floor", "all_pairs", "p95"), "pct", 1),
    "floorK_all_pairs": ("results/stage2_lever.json floor/all_pairs/pairs", lambda: J("results/stage2_lever.json", "floor", "all_pairs", "pairs"), "int", None),
    "sd_e_geslin": ("results/stage4_experiment.json shapes/Geslin/lognormal/sd_e", lambda: J("results/stage4_experiment.json", "shapes", "Geslin", "lognormal", "sd_e"), "f", 3),
    "sd_e_kit": ("results/stage4_experiment.json shapes/KIT/lognormal/sd_e", lambda: J("results/stage4_experiment.json", "shapes", "KIT", "lognormal", "sd_e"), "f", 3),
    "s7_pair_20": ("results/stage7_partA.json registered/point/pair_diff|P20.0/0.0", lambda: J("results/stage7_partA.json", "registered", "point", "pair_diff|P20.0/0.0"), "pct", 2),
    "s7_pair_325": ("results/stage7_partA.json registered/point/pair_diff|P32.5/0.0", lambda: J("results/stage7_partA.json", "registered", "point", "pair_diff|P32.5/0.0"), "pct", 2),
    "s7_pair_45": ("results/stage7_partA.json registered/point/pair_diff|P45.0/0.0", lambda: J("results/stage7_partA.json", "registered", "point", "pair_diff|P45.0/0.0"), "pct", 2),
    "s7_min_final_loss": ("results/stage7_paper_numbers.json lifetimes/smallest_final_loss_pct", lambda: J("results/stage7_paper_numbers.json", "lifetimes", "smallest_final_loss_pct"), "f", 2),
    "geslin_protocols": ("results/dataset_protocol_heat.csv, distinct protocols", lambda: len({r["protocol"] for r in CSV("results/dataset_protocol_heat.csv")}), "int", None),
    "kit_protocols": ("results/stage2_lever.json lever_25_40, entries", lambda: len(J("results/stage2_lever.json", "lever_25_40")), "int", None),
    "sandia_ties": ("results/stage5_paper_numbers.json counts", lambda: J("results/stage5_paper_numbers.json", "counts", "Sandia ties among the 60 with measure (a)"), "int", None),
    "sandia_pairs_swing": ("results/stage5_paper_numbers.json counts", lambda: J("results/stage5_paper_numbers.json", "counts", "Sandia with measure (a)"), "int", None),
    # levers
    "n_levers": ("results/stage7_partC_levers.csv rows", lambda: len(levers()), "int", None),
    "n_warm": ("results/stage8_paper_numbers.json registered_constants/warm_levers", lambda: J(S8P, "registered_constants", "warm_levers"), "int", None),
    "n_cold": ("results/stage8_paper_numbers.json registered_constants/cold_levers", lambda: J(S8P, "registered_constants", "cold_levers"), "int", None),
    "warm_median": ("results/stage8_paper_numbers.json registered_constants/warm_median_pct_per_K", lambda: J(S8P, "registered_constants", "warm_median_pct_per_K"), "sgn", 2),
    "cold_median": ("results/stage8_paper_numbers.json registered_constants/cold_median_pct_per_K", lambda: J(S8P, "registered_constants", "cold_median_pct_per_K"), "sgn", 2),
    "cold_largest": ("results/stage8_paper_numbers.json registered_constants/cold_largest_pct_per_K", lambda: J(S8P, "registered_constants", "cold_largest_pct_per_K"), "sgn", 2),
    "kit_warm_min": ("results/stage7_partC_levers.csv, KIT 25 to 40 C, smallest", lambda: min(kit_secant("25 to 40 C")), "sgn", 2),
    "kit_warm_max": ("results/stage7_partC_levers.csv, KIT 25 to 40 C, largest", lambda: max(kit_secant("25 to 40 C")), "sgn", 2),
    "kit_cold_min": ("results/stage7_partC_levers.csv, KIT 10 to 25 C, nearest zero", lambda: max(kit_secant("10 to 25 C")), "sgn", 2),
    "kit_cold_max": ("results/stage7_partC_levers.csv, KIT 10 to 25 C, steepest", lambda: min(kit_secant("10 to 25 C")), "sgn", 2),
    "kit_ci_halfwidth": ("results/stage2_lever.json lever_25_40/0 ci95 half width", lambda: 100 * (J("results/stage2_lever.json", "lever_25_40", "0", "ci95", "1") - J("results/stage2_lever.json", "lever_25_40", "0", "ci95", "0")) / 2, "f", 1),
    "snl_nmc_warm": ("results/stage7_partC_levers.csv Sandia NMC 25 to 35 C", lambda: lever_ids(["Sandia NMC 25 to 35 C"])[0], "sgn", 2),
    "snl_nca_warm": ("results/stage7_partC_levers.csv Sandia NCA 25 to 35 C", lambda: lever_ids(["Sandia NCA 25 to 35 C"])[0], "sgn", 2),
    "snl_lfp_cold": ("results/stage7_partC_levers.csv Sandia LFP 15 to 25 C", lambda: lever_ids(["Sandia LFP 15 to 25 C"])[0], "sgn", 2),
    "beta_kit": ("results/stage5_paper_numbers.json beta/KIT/beta", lambda: J("results/stage5_paper_numbers.json", "beta", "KIT", "beta"), "sgn", 2),
    "beta_kit_lo": ("results/stage5_paper_numbers.json beta/KIT/ci95/0", lambda: J("results/stage5_paper_numbers.json", "beta", "KIT", "ci95", "0"), "sgn", 2),
    "beta_kit_hi": ("results/stage5_paper_numbers.json beta/KIT/ci95/1", lambda: J("results/stage5_paper_numbers.json", "beta", "KIT", "ci95", "1"), "sgn", 2),
    "kit_scored_pairs": ("results/stage5_paper_numbers.json beta/KIT/pairs", lambda: J("results/stage5_paper_numbers.json", "beta", "KIT", "pairs"), "int", None),
    "kit_detectable": ("results/stage5_paper_numbers.json C1/0/detectable_s_per_K", lambda: J("results/stage5_paper_numbers.json", "C1", "0", "detectable_s_per_K"), "pct", 2),
    "kit_detect_over_warm": ("results/stage5_paper_numbers.json headline", lambda: J("results/stage5_paper_numbers.json", "headline", "KIT detectable over warm median"), "f", 1),
    "kit_warmer_pct": ("results/stage2_lever.json warmer/all/share", lambda: J("results/stage2_lever.json", "warmer", "all", "share"), "pct", 0),
    "kit_v4_in": ("verification/stage2 V4, levers inside their intervals", lambda: v4_stage2()[0], "int", None),
    "kit_v4_of": ("verification/stage2 V4, cases", lambda: v4_stage2()[1], "int", None),
    "s6_sw": ("results/stage6_paper_numbers.json registered/pooled/s_w_pct_per_K/value", lambda: J("results/stage6_paper_numbers.json", "registered", "pooled", "s_w_pct_per_K", "value"), "sgn", 2),
    "s6_sw_lo": ("results/stage6_paper_numbers.json ci95/0", lambda: J("results/stage6_paper_numbers.json", "registered", "pooled", "s_w_pct_per_K", "ci95", "0"), "sgn", 2),
    "s6_sw_hi": ("results/stage6_paper_numbers.json ci95/1", lambda: J("results/stage6_paper_numbers.json", "registered", "pooled", "s_w_pct_per_K", "ci95", "1"), "sgn", 2),
    "s6_sb": ("results/stage6_paper_numbers.json registered/pooled/s_b_pct_per_K/value", lambda: J("results/stage6_paper_numbers.json", "registered", "pooled", "s_b_pct_per_K", "value"), "sgn", 2),
    "s6_within_share_pct": ("results/stage6_paper_numbers.json registered/pooled/C3_share/value", lambda: J("results/stage6_paper_numbers.json", "registered", "pooled", "C3_share", "value"), "pct", 1),
    "pack_dT_small": ("results/stage7_paper_numbers.json held/packs P32.5/-12.5 T_warm less T_cool", lambda: s7_pack("P32.5/-12.5", "T_warm") - s7_pack("P32.5/-12.5", "T_cool"), "f", 1),
    "pack_dT_large": ("results/stage7_paper_numbers.json held/packs P32.5/+25.0 T_warm less T_cool", lambda: s7_pack("P32.5/+25.0", "T_warm") - s7_pack("P32.5/+25.0", "T_cool"), "f", 0),
    "s_w": ("results/stage7_paper_numbers.json levers/registered/s_w/value", lambda: J("results/stage7_paper_numbers.json", "levers", "registered", "s_w", "value"), "sgn", 2),
    "s_w_lo": ("ci95/0", lambda: J("results/stage7_paper_numbers.json", "levers", "registered", "s_w", "ci95", "0"), "sgn", 2),
    "s_w_hi": ("ci95/1", lambda: J("results/stage7_paper_numbers.json", "levers", "registered", "s_w", "ci95", "1"), "sgn", 2),
    "s_b": ("results/stage7_paper_numbers.json levers/registered/s_b/value", lambda: J("results/stage7_paper_numbers.json", "levers", "registered", "s_b", "value"), "sgn", 2),
    "s_b_lo": ("ci95/0", lambda: J("results/stage7_paper_numbers.json", "levers", "registered", "s_b", "ci95", "0"), "sgn", 2),
    "s_b_hi": ("ci95/1", lambda: J("results/stage7_paper_numbers.json", "levers", "registered", "s_b", "ci95", "1"), "sgn", 2),
    "beta_s7": ("results/stage7_paper_numbers.json levers/registered/beta/value", lambda: J("results/stage7_paper_numbers.json", "levers", "registered", "beta", "value"), "f", 2),
    "beta_s7_lo": ("ci95/0", lambda: J("results/stage7_paper_numbers.json", "levers", "registered", "beta", "ci95", "0"), "f", 2),
    "beta_s7_hi": ("ci95/1", lambda: J("results/stage7_paper_numbers.json", "levers", "registered", "beta", "ci95", "1"), "f", 2),
    "s7_Lw_p25": ("results/stage7_paper_numbers.json held/packs/P32.5/+25.0/L_warm", lambda: s7_pack("P32.5/+25.0", "L_warm"), "int", None),
    "s7_Lc_p25": ("L_cool", lambda: s7_pack("P32.5/+25.0", "L_cool"), "int", None),
    "s7_Lw_m25": ("L_warm", lambda: s7_pack("P32.5/-25.0", "L_warm"), "int", None),
    "s7_Lc_m25": ("L_cool", lambda: s7_pack("P32.5/-25.0", "L_cool"), "int", None),
    "s7_Lw_m125": ("L_warm", lambda: s7_pack("P32.5/-12.5", "L_warm"), "int", None),
    "s7_Lc_m125": ("L_cool", lambda: s7_pack("P32.5/-12.5", "L_cool"), "int", None),
    "s7_share_min": ("results/stage7_paper_numbers.json held/share_min", lambda: J("results/stage7_paper_numbers.json", "held", "share_min"), "f", 3),
    "s7_share_max": ("results/stage7_paper_numbers.json held/share_max", lambda: J("results/stage7_paper_numbers.json", "held", "share_max"), "f", 3),
    "s7_LAh_min": ("results/stage7_paper_numbers.json held/L_Ah_ratio_min", lambda: J("results/stage7_paper_numbers.json", "held", "L_Ah_ratio_min"), "f", 2),
    "s7_LAh_max": ("results/stage7_paper_numbers.json held/L_Ah_ratio_max", lambda: J("results/stage7_paper_numbers.json", "held", "L_Ah_ratio_max"), "f", 2),
    # computed spread
    "s1_spread_c2": ("results/stage4_paper_numbers.json spread/35 C C/2/h10_K", lambda: J("results/stage4_paper_numbers.json", "spread", "35 C C/2", "h10_K"), "f", 2),
    "s4_spread_1C_10": ("results/stage4_paper_numbers.json spread/10 C 1C/h10_K", lambda: J("results/stage4_paper_numbers.json", "spread", "10 C 1C", "h10_K"), "f", 2),
    # measured spread
    "n_tests": ("results/stage8_tests.csv rows", lambda: len(CSV("results/stage8_tests.csv")), "int", None),
    "S8_grid_min": ("results/stage8_paper_numbers.json grid/S_mean_mean_min_K", lambda: J(S8P, "grid", "S_mean_mean_min_K"), "f", 2),
    "S8_grid_max": ("results/stage8_paper_numbers.json grid/S_mean_mean_max_K", lambda: J(S8P, "grid", "S_mean_mean_max_K"), "f", 2),
    "S8_grid_T25_R0": ("results/stage8_paper_numbers.json grid/T25_R0/S_mean_mean_K", lambda: J(S8P, "grid", "T25_R0", "S_mean_mean_K"), "f", 2),
    "S8_grid_T25_R3": ("results/stage8_paper_numbers.json grid/T25_R3/S_mean_mean_K", lambda: J(S8P, "grid", "T25_R3", "S_mean_mean_K"), "f", 2),
    "S8_Smean_min": ("results/stage8_paper_numbers.json registered/S_mean/min", lambda: J(S8P, "registered", "S_mean", "min"), "f", 3),
    "S8_Smean_max": ("results/stage8_paper_numbers.json registered/S_mean/max", lambda: J(S8P, "registered", "S_mean", "max"), "f", 3),
    "S8_Smean_median": ("results/stage8_paper_numbers.json registered/S_mean/median", lambda: J(S8P, "registered", "S_mean", "median"), "f", 3),
    "S8_F_min": ("results/stage8_paper_numbers.json registered/F/min", lambda: J(S8P, "registered", "F", "min"), "f", 2),
    "S8_F_max": ("results/stage8_paper_numbers.json registered/F/max", lambda: J(S8P, "registered", "F", "max"), "f", 2),
    "S8_over3F": ("results/stage8_results.json P/4/a", lambda: R8("P/4/a/count"), "int", None),
    "df_factorial": ("results/stage8_results.json A/effect/S_mean/test32_aged/all/R3_0/df", lambda: eff("R3_0", "df"), "int", None),
    "eff_R3": ("results/stage8_results.json A/effect/S_mean/.../R3_0", lambda: eff("R3_0"), "f", 3),
    "eff_R3_lo": ("lo", lambda: eff("R3_0", "lo"), "f", 3),
    "eff_R3_hi": ("hi", lambda: eff("R3_0", "hi"), "f", 3),
    "eff_T40_abs": ("results/stage8_results.json A/effect/S_mean/.../T40_10", lambda: eff("T40_10"), "abs", 3),
    "eff_T40_lo_abs": ("hi, sign changed", lambda: eff("T40_10", "hi"), "abs", 3),
    "eff_T40_hi_abs": ("lo, sign changed", lambda: eff("T40_10", "lo"), "abs", 3),
    "eff_mixed": ("results/stage8_results.json A/effect/S_mean/.../Mixed_NMC", lambda: eff("Mixed_NMC"), "f", 3),
    "eff_aged": ("results/stage8_results.json A/effect/S_mean/.../aged_unaged", lambda: eff("aged_unaged"), "f", 3),
    "eff_aged_lo": ("lo", lambda: eff("aged_unaged", "lo"), "sgn", 3),
    "eff_aged_hi": ("hi", lambda: eff("aged_unaged", "hi"), "sgn", 3),
    "b_own": ("results/stage8_results.json A/whose_heat/b_own", lambda: R8("A/whose_heat/b_own"), "f", 3),
    "b_own_lo": ("b_own_lo", lambda: R8("A/whose_heat/b_own_lo"), "f", 3),
    "b_own_hi": ("b_own_hi", lambda: R8("A/whose_heat/b_own_hi"), "f", 3),
    "b_nb": ("results/stage8_results.json A/whose_heat/b2_neighbours", lambda: R8("A/whose_heat/b2_neighbours"), "f", 3),
    "b_nb_lo": ("b2_neighbours_lo", lambda: R8("A/whose_heat/b2_neighbours_lo"), "f", 3),
    "b_nb_hi": ("b2_neighbours_hi", lambda: R8("A/whose_heat/b2_neighbours_hi"), "f", 3),
    "pos1_carrier_R3": ("results/stage8_paper_numbers.json registered/largest_carrier_by_R/3/1", lambda: J(S8P, "registered", "largest_carrier_by_R", "3", "1"), "int", None),
    "pos1_warmest_R3": ("results/stage8_paper_numbers.json registered/warmest_by_R/3/1", lambda: J(S8P, "registered", "warmest_by_R", "3", "1"), "int", None),
    "r3_tests": ("results/stage8_paper_numbers.json registered/r3_tests", lambda: J(S8P, "registered", "r3_tests"), "int", None),
    "h_median": ("results/stage8_paper_numbers.json registered/h/median", lambda: J(S8P, "registered", "h", "median"), "f", 2),
    "h_n": ("results/stage8_paper_numbers.json registered/h/n", lambda: J(S8P, "registered", "h", "n"), "int", None),
    "h_fits_disagree": ("results/stage8_paper_numbers.json registered/fits_disagree", lambda: J(S8P, "registered", "fits_disagree"), "int", None),
    "inside_dT_median": ("results/stage8_paper_numbers.json registered/inside_dT/median", lambda: J(S8P, "registered", "inside_dT", "median"), "f", 2),
    "mean_less_tc": ("results/stage8_paper_numbers.json registered/mean_less_tc/median", lambda: J(S8P, "registered", "mean_less_tc", "median"), "f", 2),
    "mean_less_tc_min": ("registered/mean_less_tc/min", lambda: J(S8P, "registered", "mean_less_tc", "min"), "f", 3),
    "mean_less_tc_max": ("registered/mean_less_tc/max", lambda: J(S8P, "registered", "mean_less_tc", "max"), "f", 3),
    "ratio2_median": ("results/stage8_paper_numbers.json registered/ratio2/median", lambda: J(S8P, "registered", "ratio2", "median"), "f", 3),
    "ratio2_min": ("registered/ratio2/min", lambda: J(S8P, "registered", "ratio2", "min"), "f", 3),
    "ratio2_max": ("registered/ratio2/max", lambda: J(S8P, "registered", "ratio2", "max"), "f", 3),
    "ratio2_pct": ("results/stage8_paper_numbers.json registered_extra/ratio2_pct", lambda: J(S8P, "registered_extra", "ratio2_pct"), "f", 0),
    "ratio1_median": ("results/stage8_paper_numbers.json registered/ratio1/median", lambda: J(S8P, "registered", "ratio1", "median"), "f", 2),
    # product
    "sd_e_geslin_txt": ("as sd_e_geslin", lambda: J("results/stage4_experiment.json", "shapes", "Geslin", "lognormal", "sd_e"), "f", 4),
    "n_gap_modules": ("results/stage8_paper_numbers.json registered_constants/n_gap_modules", lambda: J(S8P, "registered_constants", "n_gap_modules"), "int", None),
    "offsets_sd_min": ("results/stage8_results.json t/<registered>/partC/v_T_K2, square root, smallest", lambda: min(offsets_sd(l) for l in REGISTERED_P11), "f", 3),
    "offsets_sd_max": ("the same, largest", lambda: max(offsets_sd(l) for l in REGISTERED_P11), "f", 3),
    "p11_share_min": ("results/stage8_summary.json registered/partC_p11/*/share_pct, smallest", lambda: p11("share_pct", min), "f", 3),
    "p11_share_max": ("the same, largest", lambda: p11("share_pct", max), "f", 2),
    "p11_rise_min": ("results/stage8_summary.json registered/partC_p11/*/median_rise_points, smallest", lambda: p11("median_rise_points", min), "f", 3),
    "p11_rise_max": ("the same, largest", lambda: p11("median_rise_points", max), "f", 2),
    "p11_pairs_min": ("results/stage8_summary.json registered/partC_p11/*/pairs, smallest", lambda: p11("pairs", min), "sci", None),
    "p11_pairs_max": ("the same, largest", lambda: p11("pairs", max), "sci", None),
    "gap_without": ("results/stage8_summary.json stage7_at_0471/median_without_pct", lambda: J(S8S, "stage7_at_0471", "median_without_pct"), "f", 1),
    "share_all_max": ("results/stage8_summary.json registered/partC_all/share_pct/max", lambda: J(S8S, "registered", "partC_all", "share_pct", "max"), "f", 1),
    "share_warm_max": ("results/stage8_summary.json registered/partC_p11 warm modules, largest share", lambda: max(v["share_pct"] for v in J(S8S, "registered", "partC_p11").values() if v["band"] == "warm"), "f", 2),
    "c10_big_R0": ("results/stage8_summary.json registered/partC_p11/M1_NMC_Unaged_R0_T10/largest_cold_lever/share_pct", lambda: J(S8S, "registered", "partC_p11", "M1_NMC_Unaged_R0_T10", "largest_cold_lever", "share_pct"), "f", 2),
    "c10_big_R1": ("... M2_NMC_Unaged_R1_T10 ...", lambda: J(S8S, "registered", "partC_p11", "M2_NMC_Unaged_R1_T10", "largest_cold_lever", "share_pct"), "f", 2),
    "c10_big_R3": ("... M1_NMC_Unaged_R3_T10 ...", lambda: J(S8S, "registered", "partC_p11", "M1_NMC_Unaged_R3_T10", "largest_cold_lever", "share_pct"), "f", 2),
    "c10_big_rise_R3": ("... M1_NMC_Unaged_R3_T10 largest_cold_lever/median_rise_points", lambda: J(S8S, "registered", "partC_p11", "M1_NMC_Unaged_R3_T10", "largest_cold_lever", "median_rise_points"), "f", 2),
    "c10_big_pairs_R3": ("... M1_NMC_Unaged_R3_T10 largest_cold_lever/pairs", lambda: J(S8S, "registered", "partC_p11", "M1_NMC_Unaged_R3_T10", "largest_cold_lever", "pairs"), "int", None),
    "s7_warm_share": ("results/stage8_summary.json stage7_at_0471/warm_share_pct", lambda: J(S8S, "stage7_at_0471", "warm_share_pct"), "f", 2),
    "s7_cold_share": ("results/stage8_summary.json stage7_at_0471/cold_share_pct", lambda: J(S8S, "stage7_at_0471", "cold_share_pct"), "f", 2),
    # experiment
    "exp_cold_5K": ("results/stage4_paper_numbers.json experiment/cold_central/5 K Geslin/n", lambda: exp4("cold", 5, "Geslin"), "int", None),
    "exp_cold_2K": ("... cold_central/2 K Geslin/n", lambda: exp4("cold", 2, "Geslin"), "int", None),
    "exp_warm_5K": ("... warm_central/5 K Geslin/n", lambda: exp4("warm", 5, "Geslin"), "int", None),
    "exp_warm_2K": ("... warm_central/2 K Geslin/n", lambda: exp4("warm", 2, "Geslin"), "int", None),
    "exp_cold_5K_kit": ("... cold_central/5 K KIT/n", lambda: exp4("cold", 5, "KIT"), "int", None),
    "exp_cold_2K_kit": ("... cold_central/2 K KIT/n", lambda: exp4("cold", 2, "KIT"), "int", None),
    "exp_warm_5K_kit": ("... warm_central/5 K KIT/n", lambda: exp4("warm", 5, "KIT"), "int", None),
    "exp_warm_2K_kit": ("... warm_central/2 K KIT/n", lambda: exp4("warm", 2, "KIT"), "int", None),
    "exp_warm_band_min": ("results/stage4_experiment.csv C2 warm 2 K Geslin, fewest", lambda: exp4_band("warm", 2.0, "Geslin", min), "int", None),
    "exp_warm_band_max": ("the same, most", lambda: exp4_band("warm", 2.0, "Geslin", max), "int", None),
    # calibration (verification made for this paper)
    "cal4_min": ("manuscript/calibration_check.json stage4 rejection_rate, smallest", lambda: cal("stage4", "rejection_rate", min), "pct", 1),
    "cal4_max": ("the same, largest", lambda: cal("stage4", "rejection_rate", max), "pct", 1),
    "cal4_nexp": ("manuscript/calibration_check.json stage4 experiments", lambda: cal("stage4", "experiments", min), "int", None),
    "cal4_nmin": ("manuscript/calibration_check.json stage4 pairs, smallest", lambda: cal("stage4", "pairs", min), "int", None),
    "cal4_nmax": ("the same, largest", lambda: cal("stage4", "pairs", max), "int", None),
    "cal7_nmin": ("manuscript/calibration_check.json stage7_8 pairs, smallest", lambda: cal("stage7_8", "pairs", min), "int", None),
    "cal7_nmax": ("the same, largest", lambda: cal("stage7_8", "pairs", max), "int", None),
    "cal7_min": ("manuscript/calibration_check.json stage7_8 rejection_rate, smallest", lambda: cal("stage7_8", "rejection_rate", min), "pct", 1),
    "cal7_max": ("the same, largest", lambda: cal("stage7_8", "rejection_rate", max), "pct", 1),
    # cross references to the supplement (fixed in supplement.tex)
    "tabS_levers": ("supplement.tex, table of the forty levers", lambda: "1", "text", None),
    "tabS_pred": ("supplement.tex, table of the predictions", lambda: "2", "text", None),
    "f6_tests": ("results/stage8_results.json, tests with t/<label>/partB/ratio1 and every cell's inside_dT_K and "
                 "mean_less_tc_K", f6_tests, "int", None),
    "warm_median_abs": ("results/stage8_paper_numbers.json registered_constants/warm_median_pct_per_K, magnitude",
                        lambda: J(S8P, "registered_constants", "warm_median_pct_per_K"), "abs", 2),
    "cold_median_abs": ("results/stage8_paper_numbers.json registered_constants/cold_median_pct_per_K, magnitude",
                        lambda: J(S8P, "registered_constants", "cold_median_pct_per_K"), "abs", 2),
    "s_w_abs": ("results/stage7_paper_numbers.json, the lever inside packs s_w, magnitude", lambda: N["s_w"][1](), "abs", 2),
    "warm_signed_median": ("results/stage7_partC_levers.csv, the warm band's levers (D57), signed median",
                           lambda: band_signed_median("warm"), "sgn", 2),
    "pack_share_min": ("results/stage8_results.json t/<registered>/partC/3/share_analytic (the lever inside packs), smallest",
                       lambda: p11_lever(3, "share_analytic", min), "pct", 2),
    "pack_share_max": ("the same, largest", lambda: p11_lever(3, "share_analytic", max), "pct", 2),
    "p11_resolved": ("results/stage8_tests.csv, registered modules with S_mean_over_F above 3",
                     lambda: p11_tests(lambda r: float(r["S_mean_over_F"]) > 3), "int", None),
    "p11_settled": ("results/stage8_tests.csv, registered modules with settled_rises True",
                    lambda: p11_tests(lambda r: r["settled_rises"] == "True"), "int", None),
    "s8_Smax_T25_R0": ("results/stage8_tests.csv M1_NMC_Unaged_R0_T25 S_max_K",
                       lambda: float([r for r in CSV("results/stage8_tests.csv") if r["label"] == "M1_NMC_Unaged_R0_T25"][0]["S_max_K"]), "f", 2),
    "floorG_mean_lo": ("inputs/floor.json mean_bootstrap_95/0", lambda: J("inputs/floor.json", "mean_bootstrap_95", "0"), "pct", 1),
    "floorG_mean_hi": ("inputs/floor.json mean_bootstrap_95/1", lambda: J("inputs/floor.json", "mean_bootstrap_95", "1"), "pct", 1),
    # Part 0 (post hoc, D135): results/part0_test32.json, written by src/part0/p0_verdict.py from the laptop part
    "p0_y1_Q": ("results/part0_test32.json cells/Y1/Q_end_Ah", lambda: J(P0, "cells", "Y1", "Q_end_Ah"), "f", 2),
    "p0_fresh_Q_min": ("results/part0_test32.json cells/fresh_Q_end_Ah/min", lambda: J(P0, "cells", "fresh_Q_end_Ah", "min"), "f", 2),
    "p0_fresh_Q_max": ("results/part0_test32.json cells/fresh_Q_end_Ah/max", lambda: J(P0, "cells", "fresh_Q_end_Ah", "max"), "f", 2),
    "p0_n_fresh": ("results/part0_test32.json cells/fresh_Q_end_Ah/n", lambda: J(P0, "cells", "fresh_Q_end_Ah", "n"), "int", None),
    "p0_y1_R10": ("results/part0_test32.json cells/Y1/R10_dis_ohm, in mOhm", lambda: 1000 * J(P0, "cells", "Y1", "R10_dis_ohm"), "f", 1),
    "p0_fresh_R10_min": ("results/part0_test32.json cells/fresh_R10_dis_ohm/min, in mOhm", lambda: 1000 * J(P0, "cells", "fresh_R10_dis_ohm", "min"), "f", 1),
    "p0_fresh_R10_max": ("results/part0_test32.json cells/fresh_R10_dis_ohm/max, in mOhm", lambda: 1000 * J(P0, "cells", "fresh_R10_dis_ohm", "max"), "f", 1),
    "p0_rec": ("results/part0_test32.json test32/recorded_share4", lambda: J(P0, "test32", "recorded_share4"), "f", 4),
    "p0_sim_y1": ("results/part0_test32.json test32/simulated_share4_Y1", lambda: J(P0, "test32", "simulated_share4_Y1"), "f", 4),
    "p0_sim_fresh": ("results/part0_test32.json test32/simulated_share4_fresh_median", lambda: J(P0, "test32", "simulated_share4_fresh_median"), "f", 4),
    "p0_delta": ("results/part0_test32.json test32/delta", lambda: J(P0, "test32", "delta"), "f", 4),
    "p0_bar": ("results/part0_test32.json test32/bar", lambda: J(P0, "test32", "bar"), "f", 4),
    "p0_w": ("results/part0_test32.json yardstick/w_range", lambda: J(P0, "yardstick", "w_range"), "f", 4),
    "p0_e": ("results/part0_test32.json model_error/e_max_abs_pos4", lambda: J(P0, "model_error", "e_max_abs_pos4"), "f", 4),
    "p0_d_y1": ("results/part0_test32.json test32/d_Y1", lambda: J(P0, "test32", "d_Y1"), "f", 4),
    "p0_d_fresh": ("results/part0_test32.json test32/d_fresh", lambda: J(P0, "test32", "d_fresh"), "f", 4),
    "p0_verdict": ("results/part0_test32.json test32/verdict", lambda: J(P0, "test32", "verdict"), "text", None),
    "tabS_product": ("supplement.tex, table of the product in the nine registered modules", lambda: "3", "text", None),
    "tabS_windows": ("supplement.tex, table of the windows in the nine registered modules", lambda: "5", "text", None),
    "figS_windows": ("supplement.tex, figure of the windows", lambda: "1", "text", None),
    "secS_test32": ("supplement.tex, section on test 32", lambda: "6", "text", None),
}



# --------------------------------------------------------------------------------------------- the pass of 22 December 2026
# Counts and readings asked for after the referee reads (D137). Each is read or counted from a results file or an
# input of the repository; none is a new statistic.
def _tests():
    return CSV("results/stage8_tests.csv")


def _table5():
    return CSV("inputs/piombo2024/table5_test_matrix.csv")


def reuse(what):
    """Cell reuse over the 54 module tests, from results/stage8_tests.csv, checked against the data article's Table 5."""
    T, M = _tests(), _table5()
    if len(T) != 54 or len(M) != 54:
        raise SystemExit("expected 54 tests in both tables")
    for t, m in zip(sorted(T, key=lambda r: int(r["test"])), sorted(M, key=lambda r: int(r["test_no"]))):
        if [t["cell_%d" % i] for i in (1, 2, 3, 4)] != [m["pos%d" % i] for i in (1, 2, 3, 4)]:
            raise SystemExit("test %s: cells differ from Table 5" % t["test"])
    use = {}
    for t in T:
        for i in (1, 2, 3, 4):
            use[t["cell_%d" % i]] = use.get(t["cell_%d" % i], 0) + 1
    ranked = sorted(use.items(), key=lambda kv: -kv[1])
    reg = [t for t in T if t["label"] in REGISTERED_P11]
    if len(reg) != 9:
        raise SystemExit("registered modules not found")
    regcells = [t["cell_%d" % i] for t in reg for i in (1, 2, 3, 4)]
    aged_cells = {"Y1", "GS3"}
    n_aged = [sum(t["cell_%d" % i] in aged_cells for i in (1, 2, 3, 4)) for t in T]
    return {"positions": sum(use.values()), "cells": len(use), "top1": ranked[0][1], "top1_cell": ranked[0][0],
            "top2": ranked[1][1], "top2_cell": ranked[1][0],
            "used_once": sum(1 for v in use.values() if v == 1),
            "tests_all_once": sum(1 for t in T if all(use[t["cell_%d" % i]] == 1 for i in (1, 2, 3, 4))),
            "reg_positions": len(regcells), "reg_cells": len(set(regcells)),
            "one_aged": sum(1 for n in n_aged if n == 1), "two_aged": sum(1 for n in n_aged if n == 2),
            "labelled_aged": sum(1 for t in T if t["ageing_label"] == "Aged"),
            "nmc_tests": sum(1 for t in T if t["chemistry"] == "NMC")}[what]


def steps(i, *path):
    return J("results/stage8_a0_columns_check.json", "steps", str(i), *path)


def kit_lever(band, protocol):
    for x in J("results/stage2_lever.json", band):
        if x["protocol"] == protocol:
            return x["s_per_K"]
    raise SystemExit("no KIT lever %s %s" % (band, protocol))


def warm_band_excl(sign):
    """The warm band's levers whose 95 % interval excludes zero (results/stage7_partC_levers.csv)."""
    ids = lambda i: (i.startswith("KIT ") and i.endswith("25 to 40 C")) or i == "Sandia NMC 25 to 35 C"
    L = [l for l in levers() if ids(l["id"])]
    if len(L) != 13:
        raise SystemExit("warm band is not 13 levers")
    lo = lambda l: float(l["ci95_lo"])
    hi = lambda l: float(l["ci95_hi"])
    if sign > 0:
        return sum(1 for l in L if lo(l) > 0)
    if sign < 0:
        return sum(1 for l in L if hi(l) < 0)
    return sum(1 for l in L if lo(l) > 0 or hi(l) < 0)


EXPECTED_FAILURES = [(1, "P1"), (1, "P4"), (1, "P5")]


def expected(group=None):
    v = verdicts()
    for k in EXPECTED_FAILURES:
        if v[k[0]][k[1]] != "failed":
            raise SystemExit("expected failure %s is not a failure" % (k,))
    if group is None:
        return len(EXPECTED_FAILURES)
    return sum(1 for k in EXPECTED_FAILURES if k in FAIL_GROUPS[group])


def stage1_offer():
    return J("results/prediction_scorecard.json", "P2", "computed_K")


def stage2_max_abs():
    v = [abs(x["s_per_K"]) for b in ("lever_25_40", "lever_10_25") for x in J("results/stage2_lever.json", b)]
    return max(v)


def kit_missing_pairs():
    cells = CSV("results/stage2_cells.csv")
    sets = {}
    for c in cells:
        sets.setdefault(c["parameter_id"], []).append(c)
    possible = sum(len(v) * (len(v) - 1) // 2 for v in sets.values())
    return possible


def kit_censored():
    return sum(1 for c in CSV("results/stage2_cells.csv") if c["censored90"] in ("True", "true", "1"))


def p11_without_test32(agg):
    d = J(S8S, "registered", "partC_p11")
    return agg(v["share_pct"] for k, v in d.items() if k != "M2_NMC_Unaged_R1_T25")


def p11_band_lever(j_by_band, field, agg, band):
    d = J(S8S, "registered", "partC_p11")
    return agg(R8("t/%s/partC/%d/%s" % (lab, j_by_band, field)) for lab in REGISTERED_P11 if d[lab]["band"] == band)


def normal_gap():
    v = [l["gap"]["normal_Geslin"]["without"]["median"] for l in J("results/stage7_partC.json", "levers")]
    if max(v) - min(v) > 0.001:
        raise SystemExit("normal gap varies by lever")
    return sorted(v)[len(v) // 2]


N.update({
    "s6_sb_lo": ("results/stage6_paper_numbers.json registered/pooled/s_b_pct_per_K/ci95/0", lambda: J("results/stage6_paper_numbers.json", "registered", "pooled", "s_b_pct_per_K", "ci95", "0"), "sgn", 2),
    "s6_sb_hi": ("the same, ci95/1", lambda: J("results/stage6_paper_numbers.json", "registered", "pooled", "s_b_pct_per_K", "ci95", "1"), "sgn", 2),
    "kit_pairs_missing": ("results/stage2_cells.csv pairs within sets less results/stage2_lever.json floor/all_pairs/pairs", lambda: kit_missing_pairs() - J("results/stage2_lever.json", "floor", "all_pairs", "pairs"), "int", None),
    "kit_sets": ("results/stage2_lever.json sets_entering", lambda: J("results/stage2_lever.json", "sets_entering"), "int", None),
    "secS_defs": ("supplement section number of the definitions", lambda: "1", "text", None),
    "secS_recomp": ("supplement section number of the independent recomputations", lambda: "5", "text", None),
    "e_mail": ("the author's research page, https://siddharth161204-wq.github.io, first link under the name (read 22 December 2026)", lambda: "siddharth161204@gmail.com", "text", None),
    "reuse_positions": ("results/stage8_tests.csv cell_1..4, count; checked against inputs/piombo2024/table5_test_matrix.csv", lambda: reuse("positions"), "int", None),
    "reuse_cells": ("the same, distinct cells", lambda: reuse("cells"), "int", None),
    "reuse_top1": ("the same, tests of the most used cell", lambda: reuse("top1"), "int", None),
    "reuse_top1_cell": ("the same, the most used cell", lambda: reuse("top1_cell"), "text", None),
    "reuse_top2": ("the same, tests of the second most used cell", lambda: reuse("top2"), "int", None),
    "reuse_top2_cell": ("the same, the second most used cell", lambda: reuse("top2_cell"), "text", None),
    "reuse_once": ("the same, cells in one test only", lambda: reuse("used_once"), "int", None),
    "reuse_reg_positions": ("the same, positions of the nine registered modules", lambda: reuse("reg_positions"), "int", None),
    "reuse_reg_cells": ("the same, distinct cells of the nine registered modules", lambda: reuse("reg_cells"), "int", None),
    "tests_one_aged": ("results/stage8_tests.csv, tests holding exactly one of the aged cells Y1 and GS3", lambda: reuse("one_aged"), "int", None),
    "tests_two_aged": ("the same, tests holding both", lambda: reuse("two_aged"), "int", None),
    "tests_labelled_aged": ("results/stage8_tests.csv ageing_label Aged, count", lambda: reuse("labelled_aged"), "int", None),
    "nmc_tests": ("results/stage8_tests.csv chemistry NMC, count", lambda: reuse("nmc_tests"), "int", None),
    "proto_chg_A": ("results/stage8_a0_columns_check.json steps/2/current_mean_A, smallest", lambda: steps(2, "current_mean_A", "smallest"), "f", 2),
    "proto_cv_end_A": ("results/stage8_a0_columns_check.json steps/3/current_last_A, smallest", lambda: steps(3, "current_last_A", "smallest"), "f", 1),
    "proto_rest1_min": ("results/stage8_a0_columns_check.json steps/4/duration_s, median, in minutes", lambda: steps(4, "duration_s", "median") / 60, "int", None),
    "proto_dis_A": ("results/stage8_a0_columns_check.json steps/5/current_mean_A, largest, magnitude", lambda: steps(5, "current_mean_A", "largest"), "abs", 2),
    "proto_dis_A_max": ("results/stage8_a0_columns_check.json steps/5/current_mean_A, smallest, magnitude", lambda: steps(5, "current_mean_A", "smallest"), "abs", 2),
    "proto_chg_A_max": ("results/stage8_a0_columns_check.json steps/2/current_mean_A, largest", lambda: steps(2, "current_mean_A", "largest"), "f", 2),
    "proto_dis_min": ("results/stage8_a0_columns_check.json steps/5/duration_s, median, in minutes", lambda: steps(5, "duration_s", "median") / 60, "int", None),
    "proto_rest2_min": ("results/stage8_a0_columns_check.json steps/6/duration_s, median, in minutes", lambda: steps(6, "duration_s", "median") / 60, "int", None),
    "proto_first_rest_min": ("results/stage8_a0_columns_check.json steps/1/duration_s, median, in minutes", lambda: steps(1, "duration_s", "median") / 60, "int", None),
    "kit_near_warm_a": ("results/stage2_lever.json lever_25_40 0-100 0.33/0.33C", lambda: 100 * kit_lever("lever_25_40", "0-100 0.33/0.33C"), "sgn", 2),
    "kit_near_warm_b": ("results/stage2_lever.json lever_25_40 0-100 0.33/1.00C", lambda: 100 * kit_lever("lever_25_40", "0-100 0.33/1.00C"), "sgn", 2),
    "kit_near_cold_a": ("results/stage2_lever.json lever_10_25 0-100 0.33/0.33C", lambda: 100 * kit_lever("lever_10_25", "0-100 0.33/0.33C"), "sgn", 2),
    "kit_near_cold_b": ("results/stage2_lever.json lever_10_25 0-100 0.33/1.00C", lambda: 100 * kit_lever("lever_10_25", "0-100 0.33/1.00C"), "sgn", 2),
    "warm_excl": ("results/stage7_partC_levers.csv, warm band, 95 % interval excluding zero, count", lambda: warm_band_excl(0), "int", None),
    "warm_excl_pos": ("the same, above zero", lambda: warm_band_excl(1), "int", None),
    "warm_excl_neg": ("the same, below zero", lambda: warm_band_excl(-1), "int", None),
    "fail_expected": ("the first stage's failed predictions, expected by its own central values (results/prediction_scorecard.json)", lambda: expected(), "int", None),
    "fail_unexpected": ("failed less expected", lambda: count("failed") - expected(), "int", None),
    "fail_lever_unexp": ("lever group less its expected failures", lambda: fail_group("lever") - expected("lever"), "int", None),
    "fail_module_unexp": ("module group less its expected failures", lambda: fail_group("module") - expected("module"), "int", None),
    "fail_lever_exp": ("lever group's expected failures", lambda: expected("lever"), "int", None),
    "fail_module_exp": ("module group's expected failures", lambda: expected("module"), "int", None),
    "s2p6_offer": ("results/prediction_scorecard.json P2/computed_K (Stage 1's largest module offer)", lambda: stage1_offer(), "f", 3),
    "s2p6_signed_max": ("results/stage2_scorecard.json P6/max", lambda: 100 * J("results/stage2_scorecard.json", "P6", "max"), "f", 2),
    "s2p6_abs_max": ("results/stage2_lever.json, largest |s| over both windows", lambda: 100 * stage2_max_abs(), "f", 2),
    "s2p6_abs_div": ("the same times P2/computed_K, in per cent", lambda: 100 * stage2_max_abs() * stage1_offer(), "f", 1),
    "eff_mixed_lo": ("results/stage8_results.json A/effect/S_mean/.../Mixed_NMC lo", lambda: eff("Mixed_NMC", "lo"), "f", 3),
    "eff_mixed_hi": ("the same, hi", lambda: eff("Mixed_NMC", "hi"), "f", 3),
    "cal3_geslin": ("manuscript/calibration_check.json stage4, Geslin, 3 pairs", lambda: 100 * [x for x in J("manuscript/calibration_check.json", "stage4") if x["floor"] == "Geslin" and x["pairs"] == 3][0]["rejection_rate"], "f", 2),
    "cal3_kit": ("manuscript/calibration_check.json stage4, KIT, 3 pairs", lambda: 100 * [x for x in J("manuscript/calibration_check.json", "stage4") if x["floor"] == "KIT" and x["pairs"] == 3][0]["rejection_rate"], "f", 2),
    "h_cells_none": ("results/stage8_results.json B/h_P9_none", lambda: R8("B/h_P9_none"), "int", None),
    "h_cells_all": ("results/stage8_results.json B/h_P9_cells plus B/h_P9_none", lambda: R8("B/h_P9_cells") + R8("B/h_P9_none"), "int", None),
    "s7B_dT": ("results/stage7_partB.json registered/dT_cell_K", lambda: J("results/stage7_partB.json", "registered", "dT_cell_K"), "f", 3),
    "s7B_over": ("results/stage7_partB.json registered/over_0.471", lambda: J("results/stage7_partB.json", "registered", "over_0.471"), "f", 2),
    "s8p6_d0": ("results/stage8_results.json P/6/a/value", lambda: R8("P/6/a/value"), "f", 3),
    "s8p6_d3": ("results/stage8_results.json P/6/b/value", lambda: R8("P/6/b/value"), "sgn", 3),
    "kit_pairs_possible": ("results/stage2_cells.csv, pairs within the 48 sets", lambda: kit_missing_pairs(), "int", None),
    "kit_censored": ("results/stage2_cells.csv censored90, count", lambda: kit_censored(), "int", None),
    "p11_share_min_no32": ("results/stage8_summary.json registered/partC_p11 without test 32, smallest", lambda: p11_without_test32(min), "f", 3),
    "pack_share_warm_max": ("results/stage8_results.json t/<warm registered>/partC/3/share_analytic, largest", lambda: p11_band_lever(3, "share_analytic", max, "warm"), "pct", 2),
    "pack_share_warm_min": ("the same, smallest", lambda: p11_band_lever(3, "share_analytic", min, "warm"), "pct", 2),
    "pack_share_cold_max": ("the same at 10 C, largest", lambda: p11_band_lever(3, "share_analytic", max, "cold"), "pct", 2),
    "floor_sigma": ("results/stage4_experiment.json shapes/Geslin/lognormal/sigma", lambda: J("results/stage4_experiment.json", "shapes", "Geslin", "lognormal", "sigma"), "f", 3),
    "floor_mu": ("results/stage4_experiment.json shapes/Geslin/lognormal/mu", lambda: J("results/stage4_experiment.json", "shapes", "Geslin", "lognormal", "mu"), "sgn", 3),
    "floor_shape_median": ("results/stage4_experiment.json shapes/Geslin/lognormal/median", lambda: J("results/stage4_experiment.json", "shapes", "Geslin", "lognormal", "median"), "pct", 1),
    "sd_e_normal_geslin": ("results/stage4_experiment.json shapes/Geslin/normal/sd_e", lambda: J("results/stage4_experiment.json", "shapes", "Geslin", "normal", "sd_e"), "f", 3),
    "gap_normal": ("results/stage7_partC.json levers/*/gap/normal_Geslin/without/median", lambda: 100 * normal_gap(), "f", 1),
})

def v4_stage2():
    """Stage 2's V4: the planted levers inside their 95 % intervals over its six seeds (verification/stage2/v4_seed*.json)."""
    import glob
    fs = sorted(glob.glob(os.path.join(ROOT, "verification", "stage2", "v4_seed*.json")))
    ds = [json.load(open(f)) for f in fs]
    return sum(d["levers_inside"] for d in ds), sum(d["levers"] for d in ds)


S9P = "results/stage9_paper_numbers.json"


def S9(*path):
    return J(S9P, *path)


S9W = ("cycle", "charge_after", "charges", "loaded", "repeated", "throughput_own", "discharge")


def S9M():
    return [k for k in S9("m") if not k.startswith("_")]


N.update({
    "s9_n_windows": ("results/stage9_paper_numbers.json w, windows other than the module-weighted one", lambda: len([k for k in S9("w") if not k.startswith("_") and k != "throughput_module"]), "int", None),
    "s9_u_min": ("results/stage9_paper_numbers.json over/u_min", lambda: S9("over", "u_min"), "f", 2),
    "s9_u_max": ("results/stage9_paper_numbers.json over/u_max", lambda: S9("over", "u_max"), "f", 2),
    "s9_const": ("results/stage9_paper_numbers.json const_1_3977", lambda: S9("const_1_3977"), "f", 4),
    "s9_rep_share_max": ("results/stage9_paper_numbers.json w/repeated/share_max", lambda: S9("w", "repeated", "share_max"), "pct", 2),
    "s9_rep_share_min": ("results/stage9_paper_numbers.json w/repeated/share_min", lambda: S9("w", "repeated", "share_min"), "pct", 3),
    "s9_dis_share_max": ("results/stage9_paper_numbers.json w/discharge/share_max", lambda: S9("w", "discharge", "share_max"), "pct", 2),
    "s9_dis_share_min": ("results/stage9_paper_numbers.json w/discharge/share_min", lambda: S9("w", "discharge", "share_min"), "pct", 2),
    "s9_chg_share_max": ("results/stage9_paper_numbers.json w/charges/share_max", lambda: S9("w", "charges", "share_max"), "pct", 2),
    "s9_cyc_share_max": ("results/stage9_paper_numbers.json w/cycle/share_max", lambda: S9("w", "cycle", "share_max"), "pct", 2),
    "s9_load_share_max": ("results/stage9_paper_numbers.json w/loaded/share_max", lambda: S9("w", "loaded", "share_max"), "pct", 2),
    "s9_own_share_max": ("results/stage9_paper_numbers.json w/throughput_own/share_max", lambda: S9("w", "throughput_own", "share_max"), "pct", 2),
    "s9_mod_share_max": ("results/stage9_paper_numbers.json w/throughput_module/share_max", lambda: S9("w", "throughput_module", "share_max"), "pct", 2),
    "s9_mod_v": ("results/stage9_paper_numbers.json w/throughput_module/v_over_cycle", lambda: S9("w", "throughput_module", "v_over_cycle"), "f", 2),
    "s9_res_cyc": ("results/stage9_paper_numbers.json w/cycle/resolved_nine", lambda: S9("w", "cycle", "resolved_nine"), "int", None),
    "s9_res_rep": ("results/stage9_paper_numbers.json w/repeated/resolved_nine", lambda: S9("w", "repeated", "resolved_nine"), "int", None),
    "s9_res_dis": ("results/stage9_paper_numbers.json w/discharge/resolved_nine", lambda: S9("w", "discharge", "resolved_nine"), "int", None),
    "s9_res_load": ("results/stage9_paper_numbers.json w/loaded/resolved_nine", lambda: S9("w", "loaded", "resolved_nine"), "int", None),
    "s9_res_own": ("results/stage9_paper_numbers.json w/throughput_own/resolved_nine", lambda: S9("w", "throughput_own", "resolved_nine"), "int", None),
    "s9_v_rep": ("results/stage9_paper_numbers.json w/repeated/v_over_cycle", lambda: S9("w", "repeated", "v_over_cycle"), "f", 2),
    "s9_v_own": ("results/stage9_paper_numbers.json w/throughput_own/v_over_cycle", lambda: S9("w", "throughput_own", "v_over_cycle"), "f", 2),
    "s9_v_dis": ("results/stage9_paper_numbers.json w/discharge/v_over_cycle", lambda: S9("w", "discharge", "v_over_cycle"), "f", 2),
    "s9_v_ca_dis": ("results/stage9_paper_numbers.json P/2.a.value", lambda: S9("P", "2.a.value"), "f", 3),
    "s9_same_warm": ("results/stage9_paper_numbers.json P/2.b.count", lambda: S9("P", "2.b.count"), "int", None),
    "s9_tc_lo": ("results/stage9_paper_numbers.json m/T10R3/repeated/tc_lo", lambda: S9("m", "T10R3", "repeated", "tc_lo"), "pct", 2),
    "s9_tc_hi": ("results/stage9_paper_numbers.json m/T10R3/repeated/tc_hi", lambda: S9("m", "T10R3", "repeated", "tc_hi"), "pct", 2),
    "s9_tc_dis_lo": ("results/stage9_paper_numbers.json m/T10R3/discharge/tc_lo", lambda: S9("m", "T10R3", "discharge", "tc_lo"), "pct", 2),
    "s9_tc_dis_hi": ("results/stage9_paper_numbers.json m/T10R3/discharge/tc_hi", lambda: S9("m", "T10R3", "discharge", "tc_hi"), "pct", 2),
    "s9_rep_lo": ("results/stage9_paper_numbers.json w/repeated/lo_max", lambda: S9("w", "repeated", "lo_max"), "pct", 2),
    "s9_rep_hi": ("results/stage9_paper_numbers.json w/repeated/hi_max", lambda: S9("w", "repeated", "hi_max"), "pct", 2),
    "s9_rep_kit": ("results/stage9_paper_numbers.json w/repeated/KIT_max", lambda: S9("w", "repeated", "KIT_max"), "pct", 2),
    "s9_rep_small": ("results/stage9_paper_numbers.json w/repeated/small_max", lambda: S9("w", "repeated", "small_max"), "pct", 2),
    "s9_rep_large": ("results/stage9_paper_numbers.json w/repeated/large_max", lambda: S9("w", "repeated", "large_max"), "pct", 2),
    "s9_rep_pack": ("results/stage9_paper_numbers.json w/repeated/pack_max", lambda: S9("w", "repeated", "pack_max"), "pct", 2),
    "s9_dis_pack": ("results/stage9_paper_numbers.json w/discharge/pack_max", lambda: S9("w", "discharge", "pack_max"), "pct", 2),
    "s9_load_lo": ("results/stage9_paper_numbers.json w/loaded/lo_max", lambda: S9("w", "loaded", "lo_max"), "pct", 2),
    "s9_rep_N_min": ("results/stage9_paper_numbers.json w/repeated/median_/N_min", lambda: S9("w", "repeated", "median_", "N_min"), "int", None),
    "s9_rep_N_max": ("results/stage9_paper_numbers.json w/repeated/median_/N_max", lambda: S9("w", "repeated", "median_", "N_max"), "int", None),
    "s9_dis_N_min": ("results/stage9_paper_numbers.json w/discharge/median_/N_min", lambda: S9("w", "discharge", "median_", "N_min"), "int", None),
    "s9_dis_N_max": ("results/stage9_paper_numbers.json w/discharge/median_/N_max", lambda: S9("w", "discharge", "median_", "N_max"), "int", None),
    "s9_rep_pm_min": ("results/stage9_paper_numbers.json w/repeated/median_/pair_modules_min", lambda: S9("w", "repeated", "median_", "pair_modules_min"), "int", None),
    "s9_rep_pm_max": ("results/stage9_paper_numbers.json w/repeated/median_/pair_modules_max", lambda: S9("w", "repeated", "median_", "pair_modules_max"), "int", None),
    "s9_ratio_min": ("results/stage9_paper_numbers.json over/ratio_min_repeated", lambda: S9("over", "ratio_min_repeated"), "int", None),
    "s9_atl5_rep": ("results/stage9_paper_numbers.json w/repeated/atleast5_54", lambda: S9("w", "repeated", "atleast5_54"), "int", None),
    "s9_atl5_dis": ("results/stage9_paper_numbers.json w/discharge/atleast5_54", lambda: S9("w", "discharge", "atleast5_54"), "int", None),
    "s9_atl5_cyc": ("results/stage9_paper_numbers.json w/cycle/atleast5_54", lambda: S9("w", "cycle", "atleast5_54"), "int", None),
    "s9_atl5_own": ("results/stage9_paper_numbers.json w/throughput_own/atleast5_54", lambda: S9("w", "throughput_own", "atleast5_54"), "int", None),
    "s9_floor_rms": ("results/stage9_paper_numbers.json floor/point/rms", lambda: S9("floor", "point", "rms"), "pct", 2),
    "s9_floor_rms_lo": ("results/stage9_paper_numbers.json floor/bootstrap/ci95/rms/0", lambda: S9("floor", "bootstrap", "ci95", "rms", "0"), "pct", 2),
    "s9_floor_rms_hi": ("results/stage9_paper_numbers.json floor/bootstrap/ci95/rms/1", lambda: S9("floor", "bootstrap", "ci95", "rms", "1"), "pct", 2),
    "s9_floor_ratio": ("results/stage9_paper_numbers.json floor/shape_D61/sd_e_over_measured_rms", lambda: S9("floor", "shape_D61", "sd_e_over_measured_rms"), "f", 2),
    "s9_compared": ("results/stage9_paper_numbers.json compare/total", lambda: S9("compare", "total"), "int", None),
    "s9_cmp_failed": ("results/stage9_paper_numbers.json compare/failed", lambda: S9("compare", "failed"), "int", None),
    "s9_p8_pow_6": ("results/stage9_paper_numbers.json P/8.a.M1_NMC_Unaged_R3_T10.discharge.value", lambda: S9("P", "8.a.M1_NMC_Unaged_R3_T10.discharge.value"), "f", 4),
    "s9_pow_min": ("results/stage9_paper_numbers.json over/power_min", lambda: S9("over", "power_min"), "f", 3),
    "s9_pow_max": ("results/stage9_paper_numbers.json over/power_max", lambda: S9("over", "power_max"), "f", 3),
    "s9_pow_n": ("results/stage9_paper_numbers.json over/power_n", lambda: S9("over", "power_n"), "int", None),
    "s9_tc5_rep": ("results/stage9_paper_numbers.json w/repeated/tc_reaches5_nine", lambda: S9("w", "repeated", "tc_reaches5_nine"), "int", None),
    "s9_res_rep54": ("results/stage9_paper_numbers.json w/repeated/resolved_54", lambda: S9("w", "repeated", "resolved_54"), "int", None),
    "s9_res_cyc54": ("results/stage9_paper_numbers.json w/cycle/resolved_54", lambda: S9("w", "cycle", "resolved_54"), "int", None),
    "s9_res_dis54": ("results/stage9_paper_numbers.json w/discharge/resolved_54", lambda: S9("w", "discharge", "resolved_54"), "int", None),
    "s9_uncorr_fail": ("results/stage9_scorecard.json beside/uncorrected, verdicts fails", lambda: sum(1 for v in J("results/stage9_scorecard.json", "beside", "uncorrected").values() if isinstance(v, dict) and v.get("verdict") == "fails"), "int", None),
    "s9_rep_l54": ("results/stage9_paper_numbers.json w/repeated/largest54", lambda: S9("w", "repeated", "largest54"), "pct", 2),
    "s9_dis_l54": ("results/stage9_paper_numbers.json w/discharge/largest54", lambda: S9("w", "discharge", "largest54"), "pct", 2),
    "s9_not10": ("results/stage9_paper_numbers.json w/*/atleast5_54_not10C, summed over the windows", lambda: sum(v["atleast5_54_not10C"] for k, v in S9("w").items() if not k.startswith("_")), "int", None),
    "s9_unres5": ("results/stage9_paper_numbers.json w/*/atleast5_54_unresolved, summed over the windows", lambda: sum(v["atleast5_54_unresolved"] for k, v in S9("w").items() if not k.startswith("_")), "int", None),
    "s9_other8_max": ("stage9_paper_numbers m, the eight registered modules other than T10R3, largest share over the seven windows", lambda: max(S9("m", k, w, "share") for k in S9M() if k != "T10R3" for w in S9W), "pct", 2),
    "s9_other8_tchi": ("the same, largest upper end of the thermocouples' range", lambda: max(S9("m", k, w, "tc_hi") for k in S9M() if k != "T10R3" for w in S9W), "pct", 2),
    "s9_r3_min": ("stage9_paper_numbers m/T10R3, smallest share over the seven windows", lambda: min(S9("m", "T10R3", w, "share") for w in S9W), "pct", 2),
    "s9_r3_min_1": ("the same, to one decimal", lambda: min(S9("m", "T10R3", w, "share") for w in S9W), "pct", 1),
    "s9_r3_max_1": ("stage9_paper_numbers m/T10R3/discharge/share, to one decimal", lambda: S9("m", "T10R3", "discharge", "share"), "pct", 1),
    "s9_r3_pack": ("stage9_paper_numbers m/T10R3/repeated/pack", lambda: S9("m", "T10R3", "repeated", "pack"), "pct", 2),
    "s9_r3_dis_pm": ("stage9_paper_numbers m/T10R3/discharge/median_/pair_modules", lambda: S9("m", "T10R3", "discharge", "median_", "pair_modules"), "int", None),
    "s9_warm_rep_N_min": ("stage9_paper_numbers m, modules at 25 and 40 C, repeated cycle, smallest N", lambda: min(S9("m", k, "repeated", "median_", "N") for k in S9M() if k[1:3] in ("25", "40")), "int", None),
    "s9_warm_rep_N_max": ("the same, largest N", lambda: max(S9("m", k, "repeated", "median_", "N") for k in S9M() if k[1:3] in ("25", "40")), "int", None),
    "s9_t25r3_dis_N": ("stage9_paper_numbers m/T25R3/discharge/median_/N", lambda: S9("m", "T25R3", "discharge", "median_", "N"), "int", None),
    "s9_n_pred": ("results/stage9_scorecard.json registered, count", lambda: len(verdicts()[9]), "int", None),
    "s9_n_held": ("the same, held", lambda: sum(1 for x in verdicts()[9].values() if x == "held"), "int", None),
    "s9_n_failed": ("the same, failed", lambda: sum(1 for x in verdicts()[9].values() if x == "failed"), "int", None),
    "n_stages": ("the stages of verdicts()", lambda: len(verdicts()), "int", None),
})

def build():
    out, tex = {}, []
    for k, (src, fn, kind, d) in N.items():
        v = fn()
        s = fmt(v, kind, d)
        out[k] = {"source": src, "raw": v if isinstance(v, (int, float, str)) else str(v), "printed": s}
        tex.append("\\expandafter\\def\\csname v@%s\\endcsname{%s}" % (k, s))
    head = ["% written by manuscript/trace_numbers.py; do not edit",
            "\\makeatletter",
            "\\newcommand{\\val}[1]{\\@ifundefined{v@#1}{\\textbf{??#1??}\\PackageWarning{numbers}{undefined value #1}}{\\csname v@#1\\endcsname}}",
            "\\makeatother",
            "\\newcommand{\\gapmark}[1]{[GAP: #1]}"]
    with open(os.path.join(HERE, "numbers.tex"), "w", encoding="utf-8") as f:
        f.write("\n".join(head + ["\\makeatletter"] + tex + ["\\makeatother"]) + "\n")
    with open(os.path.join(HERE, "numbers.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    return out


if __name__ == "__main__":
    o = build()
    print(len(o), "numbers written")
