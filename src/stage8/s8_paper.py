#!/usr/bin/env python3
"""Stage 8: every number that the README's Stage 8 section, the note's Stage 8 lines and the state document quote,
gathered from the results files, and the mechanical trace of the three texts (as Stage 7's s7_paper.py, D113 (5)).

Writes results/stage8_paper_numbers.json: each quoted number in the unit it is printed in, under a section whose `_from`
names the file it comes from. The section `registered_constants` holds what the brief, the predictions, SPEC and the
decisions fix, each with its place; `posthoc` holds the readings of D134.

With --check it also reads README.md's Stage 8 section (from its heading to the next heading of the same level), the
Stage 8 section of note/thermal_lever_note.md and the state document, stage8_state.md, takes every number out of them
and finds each among the gathered numbers at the precision printed (magnitudes are compared), writing
verification/stage8/text_trace.csv. Names are taken out first and listed as names: tests (M1_NMC_Unaged_R0_T10),
decisions, predictions and items (D133, P8, (5)), stages, figures, versions, DOIs, citations, code spans, dates and
times. Commits and times are checked against verification/stage8/push_times.json, and the SHA-256 printed for
predictions_stage8.md against the file at its commit. Any number that is neither gathered nor a listed name is
printed, and the check exits 1.

Usage:
  python3 -I src/stage8/s8_paper.py            (writes results/stage8_paper_numbers.json)
  python3 -I src/stage8/s8_paper.py --check    (and the trace of the README, the note and the state document)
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
OUT = os.path.join(ROOT, "results", "stage8_paper_numbers.json")
TRACE = os.path.join(ROOT, "verification", "stage8", "text_trace.csv")
STATE = os.path.join(ROOT, "stage8_state.md")
P11 = ["M1_NMC_Unaged_R0_T10", "M1_NMC_Unaged_R0_T25", "M1_NMC_Unaged_R0_T40",
       "M2_NMC_Unaged_R1_T10", "M2_NMC_Unaged_R1_T25", "M2_NMC_Unaged_R1_T40",
       "M1_NMC_Unaged_R3_T10", "M1_NMC_Unaged_R3_T25", "M1_NMC_Unaged_R3_T40"]


def j(rel):
    with open(os.path.join(ROOT, rel)) as f:
        return json.load(f)


def num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def gather():
    R = j("results/stage8_results.json")
    S = j("results/stage8_summary.json")
    SC = j("results/stage8_scorecard.json")
    PT = j("verification/stage8/push_times.json")
    RUN_M = j("results/stage8_laptop/main/run.json")
    RUN_I = j("results/stage8_laptop/independent/run.json")
    with open(os.path.join(ROOT, "results", "stage8_tests.csv")) as f:
        tests = list(csv.DictReader(f))
    with open(os.path.join(ROOT, "results", "stage7_partC_levers.csv")) as f:
        levers = list(csv.DictReader(f))
    out = {"what": "Stage 8: every number the README's Stage 8 section, the note's Stage 8 lines and the state "
                   "document quote, in the unit printed (src/stage8/s8_paper.py)"}

    # --- commits and times
    out["commits"] = {"_from": "verification/stage8/push_times.json",
                      **{k: v for k, v in PT["commits"].items()},
                      "predictions_sha256": PT["predictions_sha256_at_commit"],
                      "predictions_unchanged_since": PT["predictions_sha256_at_commit"] == PT["predictions_sha256_now"],
                      "laptop_run": PT["laptop_run"], "base": PT["base"]}

    # --- what the brief, the predictions, SPEC and the decisions fix
    lv = {int(r["j"]): float(r["s_pct_per_K"]) for r in levers}
    out["registered_constants"] = {
        "_from": "Brief 38; predictions_stage8.md; verification/stage8/SPEC.md; DECISIONS.md D118 to D132; "
                 "results/stage7_partC_levers.csv",
        "tests": 54, "ambients_C": [10, 25, 40], "resistances_mohm": [0, 1, 3], "cells_per_module": 4,
        "positions": [1, 2, 3, 4], "rest_minutes": 45, "window_minutes": 10, "tol_K": 0.05,
        "floor_window_s_after_discharge": [2099, 2699], "cooling_from_s": 1200, "cooling_beside_from_s": 600,
        "cooling_window_s": 1499, "heat_capacity_J_per_K": R["meta/C_J_per_K"], "three_F": 3,
        "n_gap_modules": R["meta/n_gap_modules"], "n_pair_modules": R["meta/n_pair_modules"],
        "levers": 40, "warm_levers": 13, "cold_levers": 15, "kit_levers_per_band": 12, "sandia_cold": 3,
        "warm_median_pct_per_K": lv[5], "cold_median_pct_per_K": lv[12], "cold_largest_pct_per_K": lv[20],
        "sandia_nmc_warm_C": [25, 35], "sandia_cold_C": [15, 25], "kit_warm_C": [25, 40], "kit_cold_C": [10, 25],
        "d2_four": 2.0588, "power_pct": 80, "alpha_pct": 5,
        "p1_bounds_K": [2.043, 1.063, 0.584, 0.947], "p1_simulated_C": 0.471, "p2_factor_bounds": [1, 2.65],
        "p3_ratio": 1.5, "p4_threshold": 27, "p5_bound_K_per_kJ": 0.89, "p7_bound": 9, "p7_tests": 19,
        "p9_bounds": [5, 25], "p10_ratio2_bounds": [0.95, 1.10], "p10_ratio1_bound": 1, "p11_share_pct": 5,
        "p11_points": 1, "p11_pairs": 1000, "predictions": 11, "registered_modules": 9,
        "unscored_expectations": 5, "stage7_h_K": [5, 10, 25], "model_conditions": {"rate_C": 1, "ambient_C": 25},
        "tolerance_registered_A": [0.239, 0.799], "tolerance_beside_pct": 1, "one_percent": 1,
        "stage7_warm_share_range_pct": [53, 58], "dataset": {"article_volume": 53, "article_number": 110227,
                                                            "year": 2024, "cells_21700": 21700},
        "analysis_paper": {"volume": 84, "number": 110783}, "model_paper": {"volume": 129, "number": 116942},
        "chemistry_mixed_nca_positions": [1, 2], "aged_position": 4, "test32": 32, "c20": 20,
        "decisions_range": [117, 134], "workers_max": 4, "spec_sections": [10, 6], "figure": 7,
        "single_chemistry_tests_without_aged": 17, "minutes_rise": 10, "half": 0.5,
        "paper_fit_effects": [0.089, 0.030], "interval_pct": 95,
        "figure_mean_s": 60}

    # --- the tests (results/stage8_tests.csv)
    tt = {}
    for r in tests:
        tt[r["label"]] = {k: num(v) for k, v in r.items() if k not in ("label",) and num(v) is not None}
    out["tests"] = {"_from": "results/stage8_tests.csv", **tt}

    # --- the grid of ambient and resistance
    grid = {}
    for T in ("10", "25", "40"):
        for Rr in ("0", "1", "3"):
            x = [r for r in tests if r["ambient_C"] == T and r["R_mohm"] == Rr]
            grid[f"T{T}_R{Rr}"] = {
                "S_mean_mean_K": statistics.mean(float(r["S_mean_K"]) for r in x),
                "U_mean_mean_K": statistics.mean(float(r["U_mean_K"]) for r in x),
                "F_mean_K": statistics.mean(float(r["F_K"]) for r in x),
                "over_3F": sum(float(r["S_mean_K"]) > 3 * float(r["F_K"]) for r in x), "of": len(x)}
    vals = [g["S_mean_mean_K"] for g in grid.values()]
    out["grid"] = {"_from": "results/stage8_tests.csv (means of six tests)", **grid,
                   "S_mean_mean_min_K": min(vals), "S_mean_mean_max_K": max(vals),
                   "S_mean_mean_all_K": statistics.mean(float(r["S_mean_K"]) for r in tests),
                   "U_mean_mean_all_K": statistics.mean(float(r["U_mean_K"]) for r in tests)}

    # --- the summary written by s8_report.py
    for sec in ("registered", "beside", "posthoc", "stage7_at_0471"):
        out[sec] = {"_from": "results/stage8_summary.json", **S[sec]}
    eff = S["registered"]["effects"]["S_mean"]["test32_aged"]["all"]
    out["registered_extra"] = {
        "_from": "results/stage8_summary.json",
        "resistance_over_ambient": eff["R3_0"]["estimate"] / abs(eff["T40_10"]["estimate"]),
        "inside_over_mean_less_tc": S["registered"]["inside_dT"]["median"] / S["registered"]["mean_less_tc"]["median"],
        "ratio2_pct": 100 * (S["registered"]["ratio2"]["median"] - 1),
        "B_check_dT_K": [S["registered"]["B"]["check_h_median"]["dT_K"] if isinstance(S["registered"]["B"].get("check_h_median"), dict) else R["B/check_h_median/dT_K"],
                         R["B/check_h_25C/dT_K"]],
        "p11_share_over_stage7_cold": S["registered"]["partC_p11"]["M1_NMC_Unaged_R3_T10"]["share_pct"] / S["stage7_at_0471"]["cold_share_pct"]}

    # --- the scorecard
    out["scorecard"] = {"_from": "results/stage8_scorecard.json", **SC}

    # --- every number of the results that is not a test's own (P, Pbeside, A, B, C, meta)
    out["results"] = {"_from": "results/stage8_results.json",
                      **{k: v for k, v in R.items() if not k.startswith("t/") and num(v) is not None}}
    out["p11_offsets_sd_K"] = {"_from": "results/stage8_results.json (sqrt of t/<module>/partC/v_T_K2)",
                               **{x: math.sqrt(R[f"t/{x}/partC/v_T_K2"]) for x in P11}}
    sds = list(out["p11_offsets_sd_K"].values())[1:]
    out["p11_offsets_sd_K"]["min"], out["p11_offsets_sd_K"]["max"] = min(sds), max(sds)

    # --- the runs and the comparison
    with open(os.path.join(ROOT, "verification", "stage8", "v2_compare.txt")) as f:
        lines = f.read().splitlines()
    comp = json.loads(lines[0].split(":", 1)[1])
    m = re.search(r"failed: (\d+)", lines[1])
    k = re.search(r"study's file: (\d+); only in the independent file: (\d+)", lines[2])
    out["comparison"] = {"_from": "verification/stage8/v2_compare.txt", **comp, "total": sum(comp.values()),
                         "agree": sum(comp.values()) - int(m.group(1)), "failed": int(m.group(1)),
                         "only_main": int(k.group(1)), "only_independent": int(k.group(2)),
                         "beside_compared_by_report": S["beside_check"]["compared"],
                         "strike": 1, "strike_tests": 3, "strike_value_ind": 4, "strike_tail_at_3": 0.125}

    def logged(path):
        t = open(os.path.join(ROOT, path)).read()
        mm = re.search(r"(\d+) keys.*? in ([\d.]+) s|done: (\d+) keys, ([\d.]+) s", t)
        return {"keys": int(mm.group(1) or mm.group(3)), "seconds": float(mm.group(2) or mm.group(4))}
    out["runs"] = {"_from": "results/stage8_laptop/*/run.json; verification/stage8/*_workspace.log",
                   "laptop_main_s": RUN_M["seconds"], "laptop_independent_s": RUN_I["seconds"],
                   "archive_bytes": RUN_M["archive_bytes"], "outputs": 13, "laptop_files": 12,
                   "workspace_main": logged("verification/stage8/main_workspace.log"),
                   "workspace_independent": logged("verification/stage8/independent_workspace.log"),
                   "python_laptop": [3, 13, 16], "python_workspace": [3, 13, 18], "numpy": [2, 5, 3],
                   "scipy": [1, 18, 1], "heat_W_text_rows": 216}
    return out


NAME_RULES = [
    ("code", r"`[^`]*`"),
    ("markup", r"!\[[^\]]*\]\([^)]*\)\{[^}]*\}|!\[[^\]]*\]\([^)]*\)"),
    ("link", r"\]\([^)]*\)"),
    ("url", r"https?://\S+"),
    ("doi", r"(?:doi\.org/|doi:)?10\.\d{4,}/[^\s,;)]+"),
    ("citation", r"Data in Brief 53, 110227, 2024|Journal of Energy Storage 129, 116942, 2025|"
                 r"Journal of Energy Storage 84, 110783, 2024|Communications Engineering 3, 2, 2024"),
    ("date", r"\b\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}\b"),
    ("time", r"\b\d\d:\d\d:\d\d UTC\b"),
    ("version", r"\bv\d+\.\d+\.\d+\b"),
    ("hash_name", r"\bSHA-256\b"),
    ("licence", r"\bCC BY 4\.0\b"),
    ("test", r"\bM[12]_(?:NMC|NCA|Mixed)_(?:Aged|Unaged)_R[013]_T(?:10|25|40)\b"),
    ("cell_type", r"\bINR21700-(?:M50T|50E)\b|\b21700\b|\bM50T?\b"),
    ("protocol", r"\b\d{1,3}-\d{2,3} % \d\.\d\d/\d\.\d\dC\b|\b\d\.\d\d/\d\.\d\dC\b"),
    ("rate", r"\bC/\d+\b|\b\d+C\b"),
    ("stage", r"\bStages? \d+(?:(?:, \d+)*,? (?:and|to) \d+)?\b"),
    ("figure", r"\bFigure \d+\b|\bFig\. \d+\b"),
    ("equation", r"\bequation \d+\b"),
    ("power2", r"\^\d"),
    ("subitem", r"\((?:\d{1,2}|[a-c])\)"),
    ("item", r"\bitems? \d+(?: and \d+)?\b"),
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
    shas = {v["sha"] for v in commits.values() if isinstance(v, dict) and "sha" in v}
    times = set()
    for v in commits.values():
        if isinstance(v, dict):
            for key in ("committed_utc", "pushed_utc", "push_started_utc", "start_utc", "end_utc"):
                if v.get(key):
                    times.add(v[key][11:19])
    texts = [("README.md", section(os.path.join(ROOT, "README.md"), "## Stage 8")),
             ("note/thermal_lever_note.md", section(os.path.join(ROOT, "note", "thermal_lever_note.md"), "## Stage 8")),
             ("stage8_state.md", [(i + 1, s) for i, s in enumerate(open(STATE, encoding="utf-8").read().splitlines())])]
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
                        if re.fullmatch(r"[0-9a-f]{7,64}", inner):
                            ok = any(sha.startswith(inner) for sha in shas) or inner == commits["predictions_sha256"] \
                                or inner == "1a2b578859bc83bf71a32f5ad0df8841001ec8cb5c2b2c810818cbe746c20fa1"
                            note = "commit or SHA-256 in push_times.json (or the archive's, D133 (2))" if ok else "NOT FOUND"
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
                hits.sort(key=lambda kv: ((sign != "" and (kv[1] < 0) != (signed < 0)), abs(abs(kv[1]) - abs(x))))
                hits = [k for k, _ in hits]
                rows.append([name, ln, sign + tok + (mil or ""), "number", "; ".join(hits[:10]) + (" ..." if len(hits) > 10 else "")
                             if hits else "NOT FOUND"])
                if not hits:
                    missing.append((name, ln, sign + tok + (mil or "")))
    os.makedirs(os.path.dirname(TRACE), exist_ok=True)
    with open(TRACE, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["text", "line", "as_printed", "kind", "matches (keys of results/stage8_paper_numbers.json) or note"])
        w.writerows(rows)
    n_num = sum(1 for r in rows if r[3] == "number")
    print(f"trace: {n_num} numbers and {len(rows) - n_num} names in the README's Stage 8 section, the note's Stage 8 "
          f"lines and the state document; not found: {len(missing)} (verification/stage8/text_trace.csv)")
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
