#!/usr/bin/env python3
"""Stage 7, Part B: what one temperature per cell hides at the model paper's conditions (DECISIONS.md D106; V6 of D108).

The model paper (Fasolato et al. 2025) gives each of four LG M50T cells one lumped temperature and simulates a 1C
discharge at 25 C ambient. Here the study's resolved LG M50 cell (src/resolved_cell_steady.py, Stage 1, imported
unchanged) is solved at steady state at 25 C ambient under the discharge's heat as Stage 4 computed it,
q = (1 x 5 A)^2 x R(25 C), R(25 C) = 0.02664699559562891 ohm from results/stage4_resistance.json; convection at
h = 5, 10 (registered) and 25 W/(m2 K) and grey radiation from the whole outer surface, as Stages 1 and 4 ran it.
The within-cell difference is the hottest minus the coldest node (D59). Beside: the model paper's 4.85 Ah
(q x 0.9409) and its C/3 charge ((5/3 A)^2 R(25 C)), and the end-corrected radial field of m50-radial-vs-resolved-field
v1.4.0 (s7_radial.py, run in its own process). No thermal value is taken from the model paper.

The reading: the within-cell difference over 0.471 and over 0.227 C. The compared quantities differ: the model
paper's is the largest difference between four cells' lumped surface temperatures during a discharge, reached at low
state of charge; this is a steady difference inside one cell at the discharge's mean heat.

V6 first: SteadyCell(1.0) reproduces Stage 4's 35 C, 1C, h = 10 within-cell difference to 1e-9 K, and the radial
field's steady solution agrees with its analytic_steady within 1e-3 K. Two strikes on V6 stop the run.

Usage:
  python3 -I src/stage7/s7_partB.py                 (the run: results/stage7_partB.json, verification/stage7/v6.json)
  python3 -I src/stage7/s7_partB.py --test          (code test before outcomes: V6 of the resolved cell and the radial
                                                     check at a test heat; prints pass or fail only, writes nothing)
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
sys.path.insert(0, SRC)
import thermal_lever as TL                      # noqa: E402  (Stage 1, unchanged)

SPREAD_HI, SPREAD_LO = 0.471, 0.227             # K, the model paper's module spreads before and after rearrangement
T_AMB_C = 25.0
H_REG = 10.0
H_LIST = (5.0, 10.0, 25.0)
RADIAL = os.path.join(ROOT, "external", "m50-radial-vs-resolved-field")
RADIAL_TAG, RADIAL_COMMIT = "v1.4.0", "ca94d26ccae5b65e83101b6bdd374d9599c00937"
V6_TOL_RESOLVED_K, V6_TOL_RADIAL_K = 1e-9, 1e-3


def stage4_inputs():
    res = json.load(open(os.path.join(ROOT, "results", "stage4_resistance.json")))
    rows = json.load(open(os.path.join(ROOT, "results", "stage4_resolved_cell.json")))["rows"]
    ref = [r for r in rows if r["ambient_C"] == 35.0 and r["crate"] == 1.0 and r["h"] == 10.0]
    if len(ref) != 1:
        raise SystemExit("Stage 4's 35 C, 1C, h = 10 row not found once in results/stage4_resolved_cell.json")
    return res["R_used_ohm"]["25"], res["R_used_ohm"]["35"], ref[0]


def heats(R25):
    q = (1.0 * TL.CAP_AH) ** 2 * R25
    return [("registered: 1C discharge of 5.0 Ah", "registered", q),
            ("beside: 1C discharge of the model paper's 4.85 Ah (q x 0.9409)", "paper_capacity", q * 0.9409),
            ("beside: the model paper's C/3 charge ((5/3 A)^2 R)", "c3_charge", (TL.CAP_AH / 3.0) ** 2 * R25)]


def radial_checkout():
    """The fetched checkout is the tagged commit with no tracked file changed."""
    head = subprocess.run(["git", "-C", RADIAL, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    tag = subprocess.run(["git", "-C", RADIAL, "describe", "--tags", "--exact-match"], capture_output=True,
                         text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", RADIAL, "status", "--porcelain", "--untracked-files=no"], capture_output=True,
                           text=True).stdout.strip()
    rec = {"path": "external/m50-radial-vs-resolved-field", "head": head, "tag": tag, "tracked_files_changed": dirty}
    rec["unchanged_at_tag"] = head == RADIAL_COMMIT and tag == RADIAL_TAG and dirty == ""
    if not rec["unchanged_at_tag"]:
        raise SystemExit(f"the radial study's checkout is not {RADIAL_TAG} ({RADIAL_COMMIT}) unchanged: {rec}")
    return rec


def radial(q_W, Ta_C, hs):
    cmd = [sys.executable, "-I", os.path.join(HERE, "s7_radial.py"), RADIAL, repr(q_W), repr(Ta_C)] + [repr(h) for h in hs]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"the radial field failed:\n{p.stderr}")
    return json.loads(p.stdout)


def resolved_row(cell, label, key, q, h):
    import resolved_cell_steady as RC
    t0 = time.time()
    r = cell.solve(q, h, T_amb=T_AMB_C + 273.15)
    r["wall_s"] = time.time() - t0
    r["heat"], r["heat_key"] = label, key
    r["T_lumped_C"] = RC.lumped_cell(q, h, T_amb=T_AMB_C + 273.15) - 273.15
    r["over_0.471"] = r["dT_cell_K"] / SPREAD_HI
    r["over_0.227"] = r["dT_cell_K"] / SPREAD_LO
    return r


def v6_resolved(cell, ref):
    r = cell.solve(TL.heat_per_cell(1.0), 10.0)                  # Stage 1's and Stage 4's case at 35 C, rerun
    diff = r["dT_cell_K"] - ref["dT_cell_K"]
    return {"case": "35 C ambient, 1C, h = 10 W/(m2 K)", "q_W": r["q_W"], "stage4_q_W": ref["q_W"],
            "dT_cell_K": r["dT_cell_K"], "stage4_dT_cell_K": ref["dT_cell_K"], "diff_K": diff,
            "tolerance_K": V6_TOL_RESOLVED_K, "pass": abs(diff) <= V6_TOL_RESOLVED_K and r["q_W"] == ref["q_W"]}


def run(test=False, out=None, v6_out=None):
    import resolved_cell_steady as RC                            # Stage 1, unchanged (scikit-fem and pyamg)
    R25, R35, ref = stage4_inputs()
    chk = radial_checkout()
    cell = RC.SteadyCell(1.0)
    v6r = v6_resolved(cell, ref)
    if test:
        q_test = 1.5e5 * math.pi * (21.1e-3 / 2) ** 2 * 70.1e-3      # the radial study's own V3 heat, 1.5e5 W/m3
        rad = radial(q_test, 0.0, list(H_LIST))
        ok = v6r["pass"] and all(r["V6_pass"] for r in rad["rows"])
        print("V6 resolved cell:", "PASS" if v6r["pass"] else "FAIL", f"(diff {v6r['diff_K']:.3e} K)")
        for r in rad["rows"]:
            print(f"V6 radial at h = {r['h']:g}:", "PASS" if r["V6_pass"] else "FAIL",
                  f"(max diff {r['V6_max_abs_diff_from_analytic_K']:.3e} K)")
        print("code test of Part B:", "PASS" if ok else "FAIL")
        return ok
    if not v6r["pass"]:
        raise SystemExit(f"V6 failed on the resolved cell: {v6r}")
    hs = heats(R25)
    q_reg = hs[0][2]
    rad = radial(q_reg, T_AMB_C, list(H_LIST))
    if not all(r["V6_pass"] for r in rad["rows"]):
        raise SystemExit(f"V6 failed on the radial field: {[r['V6_max_abs_diff_from_analytic_K'] for r in rad['rows']]}")
    for r in rad["rows"]:
        r["over_0.471"] = r["hottest_minus_coldest_K"] / SPREAD_HI
        r["over_0.227"] = r["hottest_minus_coldest_K"] / SPREAD_LO
        r["core_minus_surface_over_0.471"] = r["core_minus_surface_K"] / SPREAD_HI
        r["core_minus_surface_over_0.227"] = r["core_minus_surface_K"] / SPREAD_LO
    rows = []
    for label, key, q in hs:
        for h in H_LIST:
            rows.append(resolved_row(cell, label, key, q, h))
    reg = [r for r in rows if r["heat_key"] == "registered" and r["h"] == H_REG][0]
    res = {
        "decision": "D106",
        "conditions": {"T_amb_C": T_AMB_C, "R_25C_ohm": R25, "capacity_Ah": TL.CAP_AH, "q_registered_W": q_reg,
                       "h_registered": H_REG, "h_list": list(H_LIST), "emissivity": TL.EPS,
                       "spreads_C": [SPREAD_HI, SPREAD_LO],
                       "cooling": "convection and grey radiation from the whole outer surface, as Stages 1 and 4"},
        "mesh_nodes_half_model": cell.n,
        "V6": {"resolved": v6r, "radial": [{"h": r["h"], "max_abs_diff_K": r["V6_max_abs_diff_from_analytic_K"],
                                            "tolerance_K": V6_TOL_RADIAL_K, "pass": r["V6_pass"]} for r in rad["rows"]],
               "radial_checkout": chk},
        "resolved": rows,
        "radial": rad,
        "registered": {"dT_cell_K": reg["dT_cell_K"], "over_0.471": reg["over_0.471"], "over_0.227": reg["over_0.227"],
                       "hot": reg["hot"], "cold": reg["cold"], "T_max_C": reg["T_max_C"], "T_min_C": reg["T_min_C"]},
        "compared_quantities_differ": ("the model paper's 0.471 and 0.227 C are the largest differences between four "
                                       "cells' lumped surface temperatures during a discharge, reached at low state of "
                                       "charge; the resolved value is a steady difference inside one cell at the "
                                       "discharge's mean heat"),
    }
    res["V6"]["pass"] = v6r["pass"] and all(r["V6_pass"] for r in rad["rows"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(res, f, indent=1)
    os.makedirs(os.path.dirname(v6_out), exist_ok=True)
    with open(v6_out, "w") as f:
        json.dump(res["V6"], f, indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "stage7_partB.json"))
    ap.add_argument("--v6-out", default=os.path.join(ROOT, "verification", "stage7", "v6.json"))
    a = ap.parse_args()
    if a.test:
        sys.exit(0 if run(test=True) else 1)
    res = run(out=a.out, v6_out=a.v6_out)
    r = res["registered"]
    print(f"Part B written: within-cell difference {r['dT_cell_K']:.6f} K at h = 10; "
          f"over 0.471 {r['over_0.471']:.4f}, over 0.227 {r['over_0.227']:.4f}; V6 {'PASS' if res['V6']['pass'] else 'FAIL'}")


if __name__ == "__main__":
    main()
