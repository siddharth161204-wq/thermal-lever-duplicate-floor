#!/usr/bin/env python3
"""Independent recomputation of Stage 7 (check V2 of DECISIONS.md D108), written from the brief, D99 to D110 and
predictions_stage7.md alone, frozen before any outcome of the real dataset was opened.

What it computes
  Part A (D102 to D105, V1 of D108): the capacities Q, the losses l(i, k), the common level c and m, each cell's
    k*, f, L in cycles and L_Ah in Ah of its own throughput, lambda(i) and -ln lambda(i) at the last common check
    J, l(i, 1); the uniform pairs' sigma and sd(e)_u, the pair differences and pi_u; the levers s1, s2, s_b, the
    within-pack s_p, s_w, s_pf, tau, pi and beta (registered and with the interpolated p_p); the lifetime
    differences in cycles and in Ah; the throughput shares (total, discharge, up to the earlier crossing); the rate
    form of the first interval and the record without it; the -ln lambda form and whether the fallback applies;
    every interval of D103 (the registered parametric bootstrap, Stage 2's form with 1.96 and t(3) = 3.182, the
    bootstrap at each floor's fixed cell scale, each cell's L times exp(+-1.96 sigma), each share +- 1.96 sd_sh and
    t(3) sd_sh); and the power of D105 with sd(e)_u, with V5.
  Part B (D106, V6 of D108): SteadyCell(1.0).solve at q = (1 x 5 A)^2 R(25 C), 25 C ambient, h = 5, 10, 25; the
    ratios to 0.471 and 0.227 C; the two beside heats; Stage 4's 35 C, 1C, h = 10 row reproduced; the end-corrected
    radial field beside, with its check against analytic_steady.
  Part C (D107, V7 of D108): the band of levers with their intervals, chemistries and conditions; each lever's
    divergence |s| x 0.471; the gap G with and without the thermal term over 100,000 modules per lever and
    arrangement under the Geslin floor (KIT and normal beside); the analytic and simulated thermal shares; the
    paired comparison of the two arrangements from 1,000,000 modules with common draws; the two measures of
    D107 (4) beside the paper's 5.2 %.
  Scoring (D109): the verdict of each of P1 to P7 with each sub-clause, from point values.

Usage
  python3 -I verification/stage7/independent/ind7.py --data DIR --out OUT.json [--partB] [--partC]
  (--parts all runs Part A, Part B and Part C; with none of --partA/--partB/--partC given, all three run.)

DIR holds Cell_Capacity_Loss_Data.mat, Ah_Throughput.mat and Ah_Break.mat, either directly or under Data/ or
Cycling_Characterisation/Data/. Each file's size and SHA-256 are checked against inputs/naylor2024/MANIFEST.md
before it is read (V1); --synthetic-files records a mismatch instead of stopping, for the synthetic test only.
"""
import argparse
import json
import math
import os
import platform
import sys
import time

import numpy as np
import scipy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import ind7_common as CM          # noqa: E402
import ind7_stats as ST           # noqa: E402
import ind7_partA as PA           # noqa: E402
import ind7_partC as PC           # noqa: E402
import ind7_score as SC           # noqa: E402


def floors_with_shape():
    """The two floors with Stage 4's registered log-normal shape of D61, computed by this checker's own code."""
    fl = CM.read_floors()
    for name, f in fl.items():
        f.update(ST.lognormal_shape(f["mean"], f["p95"]))
    if fl["Geslin"]["sd_e"] != 0.04454298465298393 or fl["KIT"]["sd_e"] != 0.10412996462328801:
        raise SystemExit("sd(e) of the registered shape differs from D99 (3)")
    return fl


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 7, independent recomputation (V2)")
    ap.add_argument("--data", help="the folder holding the three .mat files (required for Part A)")
    ap.add_argument("--out", required=True, help="the JSON file written")
    ap.add_argument("--partA", action="store_true")
    ap.add_argument("--partB", action="store_true")
    ap.add_argument("--partC", action="store_true")
    ap.add_argument("--parts", default=None, choices=["all"])
    ap.add_argument("--synthetic-files", action="store_true",
                    help="record a manifest mismatch instead of stopping (the synthetic test only)")
    ap.add_argument("--no-radial", action="store_true", help="skip Part B's radial field beside")
    ap.add_argument("--no-v7", action="store_true", help="skip Part C's simulated power (V7)")
    ap.add_argument("--boot", type=int, default=PA.N_BOOT, help="bootstrap draws (default 100000)")
    ap.add_argument("--modules-c2", type=int, default=PC.N_MOD_C2)
    ap.add_argument("--modules-c3", type=int, default=PC.N_MOD_C3)
    ap.add_argument("--v7-experiments", type=int, default=PC.N_V7)
    ap.add_argument("--v5-replicates", type=int, default=20)
    a = ap.parse_args(argv)
    want = {"A": a.partA, "B": a.partB, "C": a.partC}
    if a.parts == "all" or not any(want.values()):
        want = {"A": True, "B": True, "C": True}
    if want["A"] and not a.data:
        ap.error("--data is required for Part A")

    t0 = time.time()
    floors = floors_with_shape()
    stage2 = CM.read_stage2_levers()
    stage3 = CM.read_stage3_levers()
    stage6 = CM.read_stage6_levers()
    medians = CM.band_medians(stage2)
    warm_band = CM.stage4_warm_band(stage2)
    res = {
        "what": "Stage 7, independent recomputation by separate code frozen before any outcome was opened (D108 V2)",
        "decisions": "DECISIONS.md D99 to D110; predictions_stage7.md; brief 36",
        "parts_run": {k: bool(v) for k, v in want.items()},
        "settings": {"bootstrap_draws": a.boot, "modules_c2": a.modules_c2, "modules_c3": a.modules_c3,
                     "v7_experiments": a.v7_experiments, "v5_replicates": a.v5_replicates,
                     "radial_beside": not a.no_radial, "v7_run": not a.no_v7,
                     "synthetic_files_flag": bool(a.synthetic_files), "data_dir": a.data},
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                        "platform": platform.platform()},
        "seeds": {"base": CM.SEED_BASE, "groups": CM.GROUPS, "generator": CM.GENERATOR,
                  "entropy": "[base, group, *extra]; each result records its entropy list as `seed` or `seeds`"},
        "inputs": {"floors": {k: {kk: v[kk] for kk in ("mean", "median", "p95", "pairs", "mu", "sigma", "sd_e", "file")}
                              for k, v in floors.items()},
                   "band_medians": {k: {"label": v["label"], "s_pct_per_K": 100 * v["s"],
                                        "ci95_pct_per_K": [100 * v["ci95"][0], 100 * v["ci95"][1]]}
                                    for k, v in medians.items()},
                   "stage4_warm_band": {"min_pct_per_K": 100 * warm_band["min"], "max_pct_per_K": 100 * warm_band["max"],
                                        "levers": warm_band["levers"]},
                   "levers_read": {"stage2": len(stage2), "stage3": len(stage3), "stage6": len(stage6)},
                   "R_25C_ohm": CM.r25()},
    }

    A = B = C = None
    if want["A"]:
        tA = time.time()
        try:
            A, _D = PA.run(a.data, a.synthetic_files, floors, n_boot=a.boot, v5_reps=a.v5_replicates)
            A["seconds"] = round(time.time() - tA, 1)
        except PA.V1Stop as e:
            res["V1_stop"] = str(e)
            res["stopped"] = True
            res["seconds"] = round(time.time() - t0, 1)
            with open(a.out, "w") as f:
                json.dump(CM.jsonable(res), f, indent=1, sort_keys=False)
            print("V1 STOP: " + str(e), file=sys.stderr)
            return 3
        res["partA"] = A
    if want["B"]:
        import ind7_partB as PB
        tB = time.time()
        B = PB.run(CM.r25(), CM.stage4_resolved_row(), do_radial=not a.no_radial)
        B["seconds"] = round(time.time() - tB, 1)
        res["partB"] = B
    if want["C"]:
        tC = time.time()
        pt = None
        if A is not None and A["forms"][A["scored_form"]].get("defined"):
            form = A["forms"][A["scored_form"]]
            boot = form.get("bootstrap_chi2", {})
            pt = {"levers": {k: form["point"][k + "_pct_per_K"] / 100.0 for k in PA.LEVERS},
                  "ci95": {k: ([v / 100.0 for v in boot[k + "_pct_per_K"]["ci95"]] if k + "_pct_per_K" in boot else None)
                           for k in PA.LEVERS}}
        C = PC.run(pt, stage2, stage3, stage6, floors, medians, n_mod_c2=a.modules_c2, n_mod_c3=a.modules_c3,
                   n_v7=a.v7_experiments, do_v7=not a.no_v7)
        C["band_median_labels"] = {k: v["label"] for k, v in medians.items()}
        C["part_A_levers_in_band"] = pt is not None
        C["seconds"] = round(time.time() - tC, 1)
        res["partC"] = C
    res["scorecard"] = SC.score(A, B, C, warm_band, floors)
    res["seconds"] = round(time.time() - t0, 1)
    res["key_count"] = len(CM.flatten(CM.jsonable(res)))
    with open(a.out, "w") as f:
        json.dump(CM.jsonable(res), f, separators=(",", ":"), sort_keys=False)     # compact: one line
        f.write("\n")
    print(json.dumps({"out": a.out, "seconds": res["seconds"], "verdicts": res["scorecard"]["verdicts"],
                      "fallback": res["scorecard"]["fallback_applies"], "keys": res["key_count"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
