"""Independent checker of Stage 7, Part B: what one temperature per cell hides at the model paper's conditions
(DECISIONS.md D106), with V6 (D108).

The physical models are called unchanged, as the decisions say:
  src/resolved_cell_steady.py          SteadyCell(1.0).solve(q, h, T_amb)
  external/m50-radial-vs-resolved-field/src/stage2_correction.py   Corrected("21700", h = h, ends = True).steady(...)
Nothing of Stage 7's own code is imported. The conditions, the heat and the readings are this checker's own.
"""
import math
import os
import sys

import numpy as np

import ind7_common as CM

T_AMB_C = 25.0                 # D106 (1): the simulated cycle at 25 C ambient
H_LIST = (5.0, 10.0, 25.0)     # D106 (2): h = 10 registered, with 5 and 25
REF = (0.471, 0.227)           # the model paper's largest temperature differences between cells (K)
CAP_AH = 5.0                   # D106 (1): the 5.0 Ah rated capacity of Stages 1 and 4
CAP_PAPER_AH = 4.85            # the model paper's capacity; q x (4.85/5)^2 = q x 0.9409
CRATE_CHARGE = 1.0 / 3.0       # the paper's C/3 CCCV charge: (5/3 A)^2 R(25 C)


def _import_models():
    src = CM.path("src")
    rad = CM.path(os.path.join("external", "m50-radial-vs-resolved-field", "src"))
    for p in (os.path.join(src, "twocell"), src, rad):
        if p not in sys.path:
            sys.path.insert(0, p)
    import resolved_cell_steady as RCS            # noqa: E402  (unchanged, src/resolved_cell_steady.py)
    import stage2_correction as SC                # noqa: E402  (unchanged, v1.4.0 at ca94d26)
    return RCS, SC


def heats(R25):
    """D106 (1): q = (1 x 5 A)^2 R(25 C), and beside it the paper's 4.85 Ah and its C/3 charge."""
    i1 = 1.0 * CAP_AH
    return {"registered_1C_5Ah": {"current_A": i1, "q_W": i1 ** 2 * R25,
                                  "definition": "(1 x 5 A)^2 x R(25 C), the 5.0 Ah rated capacity of Stages 1 and 4 (D58, D106 (1))"},
            "beside_1C_4.85Ah": {"current_A": 1.0 * CAP_PAPER_AH, "q_W": (1.0 * CAP_PAPER_AH) ** 2 * R25,
                                 "factor_on_registered": (CAP_PAPER_AH / CAP_AH) ** 2,
                                 "definition": "the model paper's 4.85 Ah: q x 0.9409"},
            "beside_C3_charge_5Ah": {"current_A": CRATE_CHARGE * CAP_AH, "q_W": (CRATE_CHARGE * CAP_AH) ** 2 * R25,
                                     "definition": "the paper's C/3 charge: (5/3 A)^2 x R(25 C)"}}


def radial_case(SC, h, q_W):
    """D106 (4): Corrected('21700', h = h, ends = True).steady(q / (pi R^2 H), 25.0) with the module's registered
    25 C properties and the R and H of its CELLS['21700']; the axially averaged core-minus-surface difference and,
    by its D18 parabola, hottest minus coldest, T(0) + Delta(0)/3 - (T(R) - 2 Delta(R)/3),
    Delta(r) = beta (T(r) - T_amb) L^2 / (8 k_z). V6: the steady solution against analytic_steady within 1e-3 K."""
    m = SC.Corrected("21700", h=h, ends=True)
    R, H = m.R, m.L
    q3 = q_W / (math.pi * R ** 2 * H)
    T = m.steady(q3, T_AMB_C)
    T0, TR = float(T[0]), float(T[-1])
    fac = m.beta * H ** 2 / (8.0 * m.k_z)
    D0, DR = fac * (T0 - T_AMB_C), fac * (TR - T_AMB_C)
    hot_cold = (T0 + D0 / 3.0) - (TR - 2.0 * DR / 3.0)
    ana = SC.analytic_steady(m.r, q3, m.beta, m.cc["k_across"], m.h, R)   # rise above ambient
    err = float(np.max(np.abs((T - T_AMB_C) - ana)))
    return {"h": h, "q_W": q_W, "q_W_per_m3": q3, "R_m": R, "H_m": H, "beta_W_per_m3K": m.beta,
            "k_z_W_per_mK": m.k_z, "k_across_W_per_mK": m.cc["k_across"], "nodes": int(len(T)),
            "T_core_C": T0, "T_surface_C": TR,
            "dT_core_minus_surface_K": T0 - TR,
            "Delta_core_K": D0, "Delta_surface_K": DR,
            "dT_hot_minus_cold_K": hot_cold,
            "ratio_core_surface_over_0.471": (T0 - TR) / REF[0], "ratio_core_surface_over_0.227": (T0 - TR) / REF[1],
            "ratio_hot_cold_over_0.471": hot_cold / REF[0], "ratio_hot_cold_over_0.227": hot_cold / REF[1],
            "V6_max_abs_diff_from_analytic_steady_K": err, "V6_pass_within_1e-3_K": err < 1e-3}


def run(R25, stage4_row, do_radial=True):
    RCS, SC = _import_models()
    out = {"conditions": {"T_amb_C": T_AMB_C, "h_W_per_m2K": list(H_LIST), "h_registered": 10.0,
                          "R_25C_ohm": R25, "reference_differences_K": list(REF),
                          "note": "the compared quantities differ: the model paper's is the largest difference between "
                                  "four cells' lumped surface temperatures during a discharge, reached at low state of "
                                  "charge; this is a steady difference inside one cell at the discharge's mean heat "
                                  "(D106 (5))"},
           "heats": heats(R25)}
    cell = RCS.SteadyCell(1.0)
    out["mesh_nodes_half_model"] = int(cell.n)

    # V6 first (D106 (3)): Stage 4's 35 C, 1C, h = 10 case reproduced to 1e-9 K
    r35 = cell.solve(stage4_row["q_W"], 10.0, T_amb=35.0 + 273.15)
    diff = r35["dT_cell_K"] - stage4_row["dT_cell_K"]
    out["V6_stage4_rerun"] = {"q_W": stage4_row["q_W"], "h": 10.0, "T_amb_C": 35.0,
                              "dT_cell_K": r35["dT_cell_K"], "archived_dT_cell_K": stage4_row["dT_cell_K"],
                              "difference_K": diff, "pass_within_1e-9_K": abs(diff) < 1e-9,
                              "T_max_C": r35["T_max_C"], "archived_T_max_C": stage4_row["T_max_C"],
                              "T_max_difference_K": r35["T_max_C"] - stage4_row["T_max_C"],
                              "energy_residual_rel": r35["energy_residual_rel"],
                              "cg_all_converged": bool(r35["cg_all_converged"])}
    if not out["V6_stage4_rerun"]["pass_within_1e-9_K"]:
        raise SystemExit("V6: the resolved cell does not reproduce Stage 4's 35 C, 1C, h = 10 within-cell difference")

    out["resolved"] = {}
    for key, hq in out["heats"].items():
        rows = {}
        for h in H_LIST:
            r = cell.solve(hq["q_W"], h, T_amb=T_AMB_C + 273.15)
            rows[f"h_{h:g}"] = {
                "h": h, "q_W": hq["q_W"], "T_max_C": r["T_max_C"], "T_min_C": r["T_min_C"],
                "T_vol_mean_C": r["T_vol_mean_C"], "T_surface_mean_C": r["T_surface_mean_C"],
                "dT_cell_K": r["dT_cell_K"], "dT_hot_minus_mean_K": r["dT_hot_minus_mean_K"],
                "hot_node": r["hot"], "cold_node": r["cold"],
                "ratio_over_0.471": r["dT_cell_K"] / REF[0], "ratio_over_0.227": r["dT_cell_K"] / REF[1],
                "energy_residual_rel": r["energy_residual_rel"], "newton_iterations": int(r["newton_iterations"]),
                "cg_all_converged": bool(r["cg_all_converged"])}
        out["resolved"][key] = rows
    if do_radial:
        out["radial_beside"] = {}
        for key, hq in out["heats"].items():
            out["radial_beside"][key] = {f"h_{h:g}": radial_case(SC, h, hq["q_W"]) for h in H_LIST}
        out["V6_radial_pass_all"] = all(v["V6_pass_within_1e-3_K"] for g in out["radial_beside"].values() for v in g.values())
    reg = out["resolved"]["registered_1C_5Ah"]["h_10"]
    out["reading"] = {"registered_within_cell_difference_K": reg["dT_cell_K"],
                      "over_0.471": reg["ratio_over_0.471"], "over_0.227": reg["ratio_over_0.227"]}
    return out
