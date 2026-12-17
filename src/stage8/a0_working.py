#!/usr/bin/env python3
"""Stage 8, Part A0: the working values behind the predictions' central values and pass rules.

Opens no file of the dataset. It reads this study's own records and code and the table of the steps' times that
Part A0 was allowed to make (results/stage8_a0_columns/processed/steps.csv: times and the module's current, no cell
temperature and no branch current), and it writes results/stage8_a0_working.json. Nothing here is a result of the
stage: these are the numbers the predictions file quotes as working values, each from a named record.

  (a) the forecast (D119) as archived, and the lengths of the discharge and of the whole cycle by ambient;
  (b) how far a discharge of that length gets towards the steady state for a cell alone, C / (h A) as its time
      constant (Stage 1's heat capacity and outer area), h = 5, 10 and 25 W/(m2 K);
  (c) the resistive heat of the whole cycle over that of the discharge, from the module's mean current in each step
      (the square of a step's mean current times its length; in a step whose current falls, the mean of the square
      is larger, so this reads low), and from it the forecast's spread of the cells' mean rises over the cycle;
  (d) Stage 1's network for the four-cell row, how much each cell's steady rise answers to one cell's heat (K per W),
      and from it the mean rise over the cycle per kilojoule of heat;
  (e) the range of four values over their standard deviation, for the three patterns of D107, to set the analysis
      paper's between-cell measure beside this stage's spread;
  (f) the counts that chance alone would reach with a probability below 5 %;
  (g) Part C at the two band medians under the Geslin floor (D107's noise and gap, Stage 7's code imported
      unchanged): the thermal share, the spread at which it reaches 5 %, and, over a grid of spreads, the gap with
      and without the thermal term and the modules a paired comparison would need. A pair is one module whose cells
      sit at the offsets and one whose cells sit at one temperature, sharing no cell;
  (h) Part B before the outcome: the resolved cell alone (Stage 1's solver, its operators imported unchanged, the
      Newton iteration restated here only to keep the field) with the heat I^2 R at the dataset's current: per watt,
      the hottest less the coolest point, the volume mean less the surface mean, and the volume mean less the surface
      at mid-height, where the sources put the thermocouple.

Usage: python3 src/stage8/a0_working.py [--quick]      (--quick: small simulations, no resolved cell, for a look)
"""
import csv, json, math, os, statistics, sys
from fractions import Fraction

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
for _p in (SRC, os.path.join(SRC, "stage4"), os.path.join(SRC, "stage5"), os.path.join(SRC, "stage7")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import thermal_lever as TL                # noqa: E402  (Stage 1, unchanged)

H_LIST = (5.0, 10.0, 25.0)
AMBIENTS = (10, 25, 40)
ROW_PAIRS = [(0, 1), (1, 2), (2, 3)]
SEED = 20261217
GRID_K = (0.1, 0.2, 0.3, 0.471, 0.5, 0.75, 1.0, 1.5, 2.0)
LEVELS = (0.05,)
STEPS_CSV = os.path.join(ROOT, "results", "stage8_a0_columns", "processed", "steps.csv")
FORECAST = os.path.join(ROOT, "results", "stage8_a0_forecast.json")
POSTHOC = os.path.join(ROOT, "results", "posthoc.json")
OUT = os.path.join(ROOT, "results", "stage8_a0_working.json")


# ---------------------------------------------------------------------------------------------------- arithmetic
def transient_factor(T, tau):
    """The mean over 0..T of 1 - exp(-t / tau)."""
    x = T / tau
    return 1.0 - (1.0 - math.exp(-x)) / x


def binom_tail(n, p, k):
    """P(X >= k) for X binomial (n, p), exactly."""
    p = Fraction(p).limit_denominator(1000)
    return float(sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1)))


def chance_count(n, p, alpha=0.05):
    """The smallest count that chance alone reaches with a probability below alpha; None if not even n does."""
    for k in range(0, n + 1):
        if binom_tail(n, p, k) < alpha:
            return k
    return None


PATTERNS = {"evenly_spaced": (-0.5, -1.0 / 6.0, 1.0 / 6.0, 0.5),
            "two_and_two": (-0.5, -0.5, 0.5, 0.5),
            "ends_and_two_at_the_mean": (-0.5, 0.0, 0.0, 0.5)}


def range_over_sd():
    """The range of four values over their standard deviation (divisor 3), for each pattern."""
    return {k: 1.0 / statistics.stdev(v) for k, v in PATTERNS.items()}


def population_sd_over_range():
    return {k: statistics.pstdev(v) for k, v in PATTERNS.items()}


def offsets_even(spread):
    return [spread * x for x in PATTERNS["evenly_spaced"]]


def share(s_pct, v_T, sd_e):
    a = (s_pct / 100.0) ** 2 * v_T
    return a / (a + sd_e ** 2 / 2.0)


def sd_T_at_share(s_pct, sd_e, level):
    """The population standard deviation of the four offsets at which the thermal share is `level`."""
    return math.sqrt(level / (1.0 - level) * sd_e ** 2 / 2.0) / abs(s_pct / 100.0)


# ------------------------------------------------------------------------------------------------- study records
def row_response(T_C, h, q, dq=1e-4):
    """Stage 1's network, four cells in one row at its own 2 mm: d(rise of cell i) / d(heat of cell j), K per W,
    by central differences about equal heat q."""
    T_amb = T_C + 273.15
    G = [[0.0] * 4 for _ in range(4)]
    for j in range(4):
        up, dn = np.full(4, float(q)), np.full(4, float(q))
        up[j] += dq
        dn[j] -= dq
        Tu = TL.module_steady(up, h, T_amb=T_amb, pairs=ROW_PAIRS)[0]
        Td = TL.module_steady(dn, h, T_amb=T_amb, pairs=ROW_PAIRS)[0]
        for i in range(4):
            G[i][j] = float(Tu[i] - Td[i]) / (2.0 * dq)
    return G


def cycle_times():
    """By ambient, over its 18 tests: the discharge's length, the cycle's length (the first charge's first sample to
    the second charge's last) and the resistive heat of the cycle over that of the discharge (see (c) above)."""
    by = {}
    with open(STEPS_CSV, newline="") as f:
        for r in csv.DictReader(f):
            by.setdefault(r["label"], {})[int(r["step_index"])] = r
    out = {}
    for T in AMBIENTS:
        labs = sorted(l for l in by if l.endswith(f"_T{T}"))
        dis, cyc, ratio = [], [], []
        for l in labs:
            s = by[l]
            if sorted(s) != list(range(1, 9)):
                raise SystemExit(f"{l}: not the eight steps")
            d = lambda k: float(s[k]["t_end_s"]) - float(s[k]["t_start_s"])
            i2 = lambda k: float(s[k]["current_mean_A"]) ** 2 * d(k)
            dis.append(d(5))
            cyc.append(float(s[8]["t_end_s"]) - float(s[2]["t_start_s"]))
            ratio.append(sum(i2(k) for k in (2, 3, 5, 7, 8)) / i2(5))
        out[str(T)] = {"tests": len(labs),
                       "discharge_s": {"smallest": min(dis), "median": statistics.median(dis), "largest": max(dis)},
                       "cycle_s": {"smallest": min(cyc), "median": statistics.median(cyc), "largest": max(cyc)},
                       "resistive_heat_cycle_over_discharge": {"smallest": min(ratio), "median": statistics.median(ratio),
                                                               "largest": max(ratio)}}
    return out


# ------------------------------------------------------------------------------------------------------- Part C
def module_grid(n_mod, quick=False):
    import s5_inputs as S5                # Stage 5, unchanged: the floors and the band medians
    import experiment as EX4              # Stage 4, unchanged: n_required
    import s7_partC as PC                 # Stage 7, unchanged: the draws, the noise and the gap
    floors, med = S5.noise(), S5.medians()
    sd_e = floors["Geslin"]["sd_e"]
    sd_ratio = population_sd_over_range()
    out = {"floor": "Geslin", "sd_e": sd_e, "modules_simulated": n_mod, "seed": [SEED, "800 + 100 b + 10 p + k"],
           "pair": "one module at the offsets and one at one temperature, no cell shared; delta = E[G with] - E[G "
                   "without], sd = sqrt(Var G with + Var G without), n = Stage 4's n_required (paired t, two-sided "
                   "5 %, power 0.80)",
           "bands": {}}
    for b, band in enumerate(("warm", "cold")):
        s = 100.0 * med[band]["s_per_K"]
        rec = {"lever": med[band]["label"], "secant": med[band]["secant"], "s_pct_per_K": s,
               "share_at_stage7_v_T": share(s, 0.030811, sd_e), "share_reaches": {}, "grid": []}
        for lv in LEVELS:
            sdT = sd_T_at_share(s, sd_e, lv)
            rec["share_reaches"][str(lv)] = {"population_sd_K": sdT,
                                             "spread_K": {p: sdT / sd_ratio[p] for p in PATTERNS}}
        for p, pat in enumerate(("evenly_spaced", "two_and_two")):
            for k, spread in enumerate(GRID_K):
                t = np.array(PATTERNS[pat]) * spread
                Z, S = PC.draws([SEED, 800 + 100 * b + 10 * p + k], n_mod)
                e = PC.noise_from(Z, S, "Geslin", floors)
                G0, G1 = PC.gap(e), PC.gap(-(s / 100.0) * t + e)
                delta = float((G1 - G0).mean())
                sd = math.sqrt(float(G1.var(ddof=1)) + float(G0.var(ddof=1)))
                n = EX4.n_required(delta, sd)
                rec["grid"].append({"pattern": pat, "spread_K": spread, "v_T_K2": float(np.var(t)),
                                    "share": share(s, float(np.var(t)), sd_e),
                                    "median_gap_without": float(np.median(G0)), "median_gap_with": float(np.median(G1)),
                                    "median_gap_diff_points": 100.0 * float(np.median(G1) - np.median(G0)),
                                    "mean_gap_diff_points": 100.0 * delta, "pairs_needed": n,
                                    "modules_needed": None if n is None else 2 * n})
        out["bands"][band] = rec
    return out


# ------------------------------------------------------------------------------------------------------- Part B
def resolved_field(cell, q_W, h, T_amb, tol=1e-11, maxit=60):
    """Stage 1's steady solve (SteadyCell.solve), restated to keep the field; the operators are Stage 1's own."""
    import pyamg
    import scipy.sparse as sp
    import scipy.sparse.linalg as spla
    m = cell.m
    d_conv, w_rad, d_base = cell.operators(h, None)
    src = 0.5 * q_W * m.w_vol / m.w_vol.sum()
    K = m.K.tocsr()
    J0 = (K + sp.diags(d_conv + d_base + 4.0 * w_rad * T_amb ** 3)).tocsr()
    M = pyamg.smoothed_aggregation_solver(J0, symmetry="symmetric").aspreconditioner(cycle="V")
    u = np.zeros(cell.n)
    for _ in range(maxit):
        T = T_amb + u
        F = K @ u + (d_conv + d_base) * u + w_rad * (T ** 4 - T_amb ** 4) - src
        J = (K + sp.diags(d_conv + d_base + 4.0 * w_rad * T ** 3)).tocsr()
        du, info = spla.cg(J, -F, rtol=1e-13, atol=0.0, maxiter=5000, M=M)
        if info != 0:
            raise SystemExit("the resolved cell's solve did not converge")
        u = u + du
        if np.abs(du).max() < tol:
            break
    return T_amb + u


def part_b(R):
    import resolved_cell_steady as RC     # Stage 1, unchanged
    cell = RC.SteadyCell(1.0)
    m = cell.m
    r, z = np.asarray(m.r_node), np.asarray(m.z_node)
    lateral = np.where(r >= r.max() - 1e-9)[0]
    z_mid = 0.5 * (z.min() + z.max())
    dz = np.abs(z[lateral] - z_mid)
    at_mid = lateral[dz <= dz.min() + 1e-9]
    rows = []
    for T_C in AMBIENTS:
        q = (0.75 * 4.85) ** 2 * R[str(T_C)]
        for h in H_LIST:
            T_amb = T_C + 273.15
            T = resolved_field(cell, q, h, T_amb)
            ref = cell.solve(q, h, T_amb=T_amb)
            dT = float(T.max() - T.min())
            if abs(dT - ref["dT_cell_K"]) > 1e-9:
                raise SystemExit(f"the restated solve differs from Stage 1's: {dT} against {ref['dT_cell_K']}")
            vol = float(m.w_vol @ T / m.w_vol.sum())
            w_out = m.w["outer"]
            surf = float(w_out @ T / w_out.sum())
            tc = float(T[at_mid].mean())
            rows.append({"ambient_C": T_C, "h": h, "q_W": q, "hottest_less_coolest_K": dT,
                         "volume_mean_less_surface_mean_K": vol - surf,
                         "volume_mean_less_surface_at_mid_height_K": vol - tc,
                         "surface_at_mid_height_rise_K": tc - T_amb, "volume_mean_rise_K": vol - T_amb,
                         "per_W": {"hottest_less_coolest": dT / q, "volume_mean_less_surface_mean": (vol - surf) / q,
                                   "volume_mean_less_surface_at_mid_height": (vol - tc) / q},
                         "mid_height_nodes": int(at_mid.size), "mid_height_z_mm": 1e3 * float(z[at_mid].mean())})
    return {"heat": "I^2 R at 0.75 x 4.85 A a cell, R Stage 4's registered resistance at the ambient (D119)",
            "thermocouple": "the surface at mid-height (the sources: at the centre of each cell's surface)", "rows": rows}


# ---------------------------------------------------------------------------------------------------------- main
def main():
    quick = "--quick" in sys.argv
    fc = json.load(open(FORECAST))
    C = json.load(open(POSTHOC))["time_constants"]["C_cell_J_per_K"]
    A = TL.A_OUTER
    R = {k: v["value"] for k, v in fc["R_ohm"].items()}
    times = cycle_times()
    out = {"what": "working values behind predictions_stage8.md; no file of the dataset is opened; see the file's head",
           "forecast": {"central_spread_K": fc["central_spread_K_h10_gap2mm_dataset_current"],
                        "bracket_spread_K": fc["bracket_spread_K_dataset_current"], "file": "results/stage8_a0_forecast.json"},
           "cell": {"C_J_per_K": C, "A_outer_m2": A, "R_ohm": R, "current_A": 0.75 * 4.85},
           "cycle_times": times}
    # (b) and (c)
    trans = {}
    for T in AMBIENTS:
        t = times[str(T)]
        Td, Tc, hr = t["discharge_s"]["median"], t["cycle_s"]["median"], t["resistive_heat_cycle_over_discharge"]["median"]
        q = (0.75 * 4.85) ** 2 * R[str(T)]
        rec = {"q_W": q, "discharge_heat_kJ": q * Td / 1e3, "mean_heat_over_cycle_over_discharge_heat_rate": hr * Td / Tc,
               "by_h": {}}
        central = fc["central_spread_K_h10_gap2mm_dataset_current"][str(T)]
        rec["forecast_spread_of_cycle_mean_rises_K"] = central * hr * Td / Tc
        for h in H_LIST:
            tau = C / (h * A)
            rec["by_h"][str(h)] = {"tau_s": tau, "mean_over_discharge_of_approach": transient_factor(Td, tau),
                                   "steady_rise_alone_convection_only_K": q / (h * A)}
        rec["forecast_spread_times_approach_h10_K"] = central * rec["by_h"]["10.0"]["mean_over_discharge_of_approach"]
        trans[str(T)] = rec
    out["discharge_and_cycle"] = trans
    # (d)
    resp = {}
    for T in AMBIENTS:
        t = times[str(T)]
        q = (0.75 * 4.85) ** 2 * R[str(T)]
        for h in H_LIST:
            G = row_response(float(T), h, q)
            own_outer, own_inner = G[0][0], G[1][1]
            others = lambda i: sum(G[i][j] for j in range(4) if j != i) / 3.0
            within = 0.5 * ((own_outer - others(0)) + (own_inner - others(1)))
            per_kJ = 1e3 / t["cycle_s"]["median"]
            resp[f"{T}|{h:g}"] = {"K_per_W": G, "own_outer": own_outer, "own_inner": own_inner,
                                   "neighbour_of_outer": G[1][0], "neighbour_of_inner": G[2][1],
                                   "own_less_mean_of_the_others": within,
                                   "cycle_mean_rise_K_per_kJ_of_cycle_heat": {"own_outer": own_outer * per_kJ,
                                                                             "own_inner": own_inner * per_kJ,
                                                                             "own_less_mean_of_the_others": within * per_kJ,
                                                                             "neighbour_of_inner": G[2][1] * per_kJ},
                                   "discharge_mean_rise_K_per_kJ_steady": {"own_inner": own_inner * 1e3 / t["discharge_s"]["median"]}}
    out["row_response"] = resp
    # (e) and (f)
    out["range_over_sd_of_four"] = range_over_sd()
    out["population_sd_over_range_of_four"] = population_sd_over_range()
    out["chance_counts_below_5pct"] = {f"{n}|{p}": {"count": chance_count(n, pr), "tail": None if chance_count(n, pr) is None
                                                    else binom_tail(n, pr, chance_count(n, pr)), "chance_mean": n * pr}
                                       for n, p, pr in [(54, "1/4", 0.25), (36, "1/4", 0.25), (19, "1/4", 0.25),
                                                        (18, "1/4", 0.25), (17, "1/4", 0.25), (9, "1/2", 0.5),
                                                        (18, "1/2", 0.5), (54, "1/2", 0.5)]}
    # (g)
    out["part_C"] = module_grid(20_000 if quick else 1_000_000, quick)
    # (h)
    if not quick:
        out["part_B"] = part_b(R)
    if quick:
        json.dump(out, sys.stdout, indent=1)
        return
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
