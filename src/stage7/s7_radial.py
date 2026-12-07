#!/usr/bin/env python3
"""Stage 7, Part B, beside: the end-corrected radial field of m50-radial-vs-resolved-field v1.4.0 (DECISIONS.md D106 (4)).

Run in its own process by s7_partB.py, because that study's `common` module would clash with this one's. Its code is
imported unchanged from the checkout given as the first argument (`external/m50-radial-vs-resolved-field`, tag v1.4.0,
commit ca94d26ccae5b65e83101b6bdd374d9599c00937), with its registered roll properties at 25 C and the R and H of its
CELLS["21700"]. For each h: the steady field of Corrected("21700", h=h, ends=True) under the cell's heat q spread over
its volume, at 25 C; its axially averaged core-minus-surface difference T(0) - T(R); and, by its D18 parabola in z,
the hottest minus the coldest point, T(0) + Delta(0)/3 - (T(R) - 2 Delta(R)/3), Delta(r) = beta (T(r) - T_amb) L^2 / (8 k_z).
V6 (D108): the steady solution against that study's analytic_steady, within 1e-3 K.

Usage: python3 -I src/stage7/s7_radial.py <checkout> <q_W> <T_amb_C> <h> [<h> ...]   (prints one JSON object)
"""
import json
import math
import os
import sys


def main(argv):
    root, q_W, Ta = argv[0], float(argv[1]), float(argv[2])
    hs = [float(x) for x in argv[3:]]
    sys.path.insert(0, os.path.join(root, "src"))
    import numpy as np
    import common as RC                                        # the radial study's constants, unchanged
    from stage2_correction import Corrected, analytic_steady, end_beta
    out = {"checkout": os.path.abspath(root), "q_W": q_W, "T_amb_C": Ta, "props": RC.roll_properties()["registered"],
           "cell": RC.CELLS["21700"], "rows": []}
    for h in hs:
        m = Corrected("21700", h=h, ends=True)
        R, H = m.cc["R"], m.cc["H"]
        q_vol = q_W / (math.pi * R ** 2 * H)
        T = m.steady(q_vol, Ta)
        L, k_z, beta = m.L, m.k_z, m.beta
        delta = beta * (T - Ta) * L ** 2 / (8.0 * k_z)
        hot = float(T[0] + delta[0] / 3.0)
        cold = float(T[-1] - 2.0 * delta[-1] / 3.0)
        ana = analytic_steady(m.r, q_vol, beta, m.cc["k_across"], h, R)
        err = float(np.max(np.abs((T - Ta) - ana)))
        side = float(m.d_conv @ (T - Ta)) * H
        ends = float(m.d_sink @ (T - Ta)) * H
        out["rows"].append({
            "h": h, "R_m": R, "H_m": H, "k_across": m.cc["k_across"], "k_z": k_z, "beta": beta,
            "h_e": end_beta(h, L, k_z)[1], "q_vol_W_m3": q_vol, "nodes": int(m.N + 1),
            "T_core_C": float(T[0]), "T_surface_C": float(T[-1]),
            "core_minus_surface_K": float(T[0] - T[-1]),
            "delta_axis_K": float(delta[0]), "delta_surface_K": float(delta[-1]),
            "hottest_C": hot, "coldest_C": cold, "hottest_minus_coldest_K": hot - cold,
            "T_mean_C": float(m.w_vol @ T / m.w_vol.sum()),
            "heat_balance_rel": (side + ends - q_W) / q_W, "ends_share": ends / (side + ends),
            "V6_max_abs_diff_from_analytic_K": err, "V6_pass": err <= 1e-3,
        })
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1:])
