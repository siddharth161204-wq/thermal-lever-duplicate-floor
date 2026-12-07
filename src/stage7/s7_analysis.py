#!/usr/bin/env python3
"""Stage 7, Part A: the lever inside the packs (DECISIONS.md D102 to D105, scored by D109 in s7_score.py).

From the checked capacities (closs01C) and each cell's own throughput (throughput_tot_cumsum, throughput_dch_cumsum):
the common level c, each cell's lifetime L in cycles and L_Ah in Ah of its own throughput, the loss at the last common
check; the levers between the uniform packs (s1, s2, s_b), each held-apart pack's difference d_p and lever s_p, the
within-pack lever s_w, the recovery coefficient beta (and beside it with the interpolated p_p), the position terms
tau, pi, s_pf and pi_u, the uniform pair differences, the warmer cell's throughput shares, the lifetime differences in
cycles and Ah; the rate form of the first interval, the record without it and the loss form (D104, D102 (5)); every
interval of D103; and the power of D105 (5) with the uniform pairs' noise.

Usage: python3 -I src/stage7/s7_analysis.py DATA_DIR [--out results/stage7_partA.json] [--cells-csv PATH]
       [--boot 100000] [--expected EXPECTED.json] [--no-power-sim]
"""
import argparse, csv, json, math, os, sys, time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import s7_common as C                     # noqa: E402

LEVERS = ("s1", "s2", "s_b")
GROUPS = {"registered": 1, "floor_Geslin": 2, "floor_KIT": 3, "rate_form": 4, "without_first": 5, "lambda_form": 6}


# ---------------------------------------------------------------------------------------------------- definitions
def losses(Q, base=0):
    """l(i, k) = 1 - Q(i, k) / Q(i, base) (D102 (2); base 1 for the record without the first interval, D104 (2))."""
    return 1.0 - Q / Q[:, base:base + 1]


def common_level(final_losses):
    """c = floor(100 m + 1e-9) / 100, m the smallest final loss (D102 (3))."""
    m = float(np.min(final_losses))
    return math.floor(100.0 * m + 1e-9) / 100.0, m


def crossing(lrow, c, base=0):
    """First check k > base with l(k) >= c, the fraction f between checks k - 1 and k, and the cycles counted from
    the base check: 125 (k - 1 - base + f) (D102 (4); D104 (2) with base 1)."""
    for k in range(base + 1, C.N_CHECKS):
        if lrow[k] >= c:
            f = (c - lrow[k - 1]) / (lrow[k] - lrow[k - 1])
            return k, f, C.CYC_PER_CHECK * (k - 1 - base + f)
    raise SystemExit(f"a cell does not reach the level {c} (final loss {lrow[-1]})")


class Ctx:
    """Indices of the cells in the uniform and held-apart packs, with the temperatures the definitions use."""

    def __init__(self, cl):
        self.cl = cl
        self.uni, self.held = C.pack_roles(cl)
        self.T = np.array([c["T"] for c in cl])
        self.dT = np.array([h["dT"] for h in self.held])
        self.names = [c["cell"] for c in cl]


def derive(lnL, ctx):
    """Every quantity of D102 (8) to (12) from a vector (12,) or a stack (n, 12) of ln-lifetimes (any form)."""
    x = np.asarray(lnL, dtype=float)
    u = ctx.uni
    m = {T: 0.5 * (x[..., u[T]["B1"]] + x[..., u[T]["B2"]]) for T in u}
    out = {}
    out["s1"] = -100.0 * (m[32.5] - m[20.0]) / (32.5 - 20.0)
    out["s2"] = -100.0 * (m[45.0] - m[32.5]) / (45.0 - 32.5)
    out["s_b"] = -100.0 * (m[45.0] - m[20.0]) / (45.0 - 20.0)
    d = np.stack([x[..., h["warm"]] - x[..., h["cool"]] for h in ctx.held], axis=-1)
    dT = ctx.dT
    for j, h in enumerate(ctx.held):
        out[f"d|{h['pack']}"] = d[..., j]
        out[f"s_p|{h['pack']}"] = -100.0 * d[..., j] / dT[j]
    out["s_w"] = -100.0 * (d * dT).sum(axis=-1) / float(dT @ dT)
    p = -(out["s_b"] / 100.0)[..., None] * dT                       # D102 (10): p_p = -s_b dT_p
    den = (p * p).sum(axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        out["beta"] = np.where(den > 0, (p * d).sum(axis=-1) / np.where(den > 0, den, 1.0), np.nan)
    Tg = np.array([20.0, 32.5, 45.0])
    mg = np.stack([m[20.0], m[32.5], m[45.0]], axis=-1)

    def interp(T):
        """Mean ln L of the uniform packs, linear in T between 20, 32.5 and 45 C."""
        j = 0 if T <= 32.5 else 1
        w = (T - Tg[j]) / (Tg[j + 1] - Tg[j])
        return (1.0 - w) * mg[..., j] + w * mg[..., j + 1]

    pp = np.stack([interp(ctx.T[h["warm"]]) - interp(ctx.T[h["cool"]]) for h in ctx.held], axis=-1)
    den2 = (pp * pp).sum(axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        out["beta_piecewise"] = np.where(den2 > 0, (pp * d).sum(axis=-1) / np.where(den2 > 0, den2, 1.0), np.nan)
    for j, h in enumerate(ctx.held):
        out[f"p_piecewise|{h['pack']}"] = pp[..., j]
    names = [h["pack"] for h in ctx.held]
    dp, dm = d[..., names.index("P32.5/+25.0")], d[..., names.index("P32.5/-25.0")]
    out["tau"] = 0.5 * (dp + dm)
    out["pi"] = 0.5 * (dm - dp)
    out["s_pf"] = -100.0 * out["tau"] / ctx.dT[names.index("P32.5/+25.0")]
    L = np.exp(x)
    for T in (20.0, 32.5, 45.0):
        a, b = u[T]["B1"], u[T]["B2"]
        out[f"pi_u|{u[T]['pack']}"] = x[..., a] - x[..., b]
        out[f"pair_diff|{u[T]['pack']}"] = np.abs(L[..., a] - L[..., b]) / (0.5 * (L[..., a] + L[..., b]))
    for h in ctx.held:
        out[f"dL_cycles|{h['pack']}"] = L[..., h["warm"]] - L[..., h["cool"]]
    return out


def noise_sigma(lnL, ctx):
    """D103 (1): sigma^2 = sum over the uniform packs of (ln L_B1 - ln L_B2)^2 / 6; sd(e)_u = sqrt(2) sigma."""
    s2 = sum((lnL[ctx.uni[T]["B1"]] - lnL[ctx.uni[T]["B2"]]) ** 2 for T in ctx.uni) / 6.0
    return math.sqrt(s2)


# ------------------------------------------------------------------------------------------------------ intervals
def bootstrap(lnL, sigma, ctx, A, seed_k, n, chi=True, with_ah=True):
    """D103 (2): n draws; sigma*^2 = 3 sigma^2 / X (X chi-square, 3 df) unless chi is False (a floor's fixed scale);
    each cell's ln L* = ln L + sigma* z. Every derived number is recomputed; intervals are the 2.5th and 97.5th
    percentiles, with a Monte Carlo standard deviation of each end from 20 batches."""
    rng = np.random.default_rng([C.SEED, seed_k])
    if chi:
        X = rng.chisquare(3, size=n)
        sig = np.sqrt(3.0 * sigma * sigma / X)
    else:
        sig = np.full(n, sigma)
    z = rng.standard_normal((n, 12))
    lnLs = lnL[None, :] + sig[:, None] * z
    D = derive(lnLs, ctx)
    if with_ah:
        Ls = np.exp(lnLs)
        for h in ctx.held:
            w, c = h["warm"], h["cool"]
            D[f"dL_Ah|{h['pack']}"] = C.A_at(A[w], Ls[:, w]) - C.A_at(A[c], Ls[:, c])
            D[f"dL_Ah_extended|{h['pack']}"] = C.A_at_extended(A[w], Ls[:, w]) - C.A_at_extended(A[c], Ls[:, c])
            D[f"beyond_2000_share|{h['pack']}"] = np.mean((Ls[:, w] > C.N_CYC) | (Ls[:, c] > C.N_CYC)) * np.ones(n)
    out = {"draws": n, "seed": [C.SEED, seed_k], "chi_square_sigma": chi, "sigma": sigma, "q": {}}
    nb = 20
    for k, v in D.items():
        v = np.asarray(v, dtype=float)
        if k.startswith("beyond_2000_share"):
            out["q"][k] = {"value": float(v[0])}
            continue
        ok = np.isfinite(v)
        lo, hi = np.percentile(v[ok], [2.5, 97.5])
        bl, bh = [], []
        for b in range(nb):
            vb = v[b::nb]
            vb = vb[np.isfinite(vb)]
            l2, h2 = np.percentile(vb, [2.5, 97.5])
            bl.append(l2)
            bh.append(h2)
        out["q"][k] = {"ci95": [float(lo), float(hi)],
                       "mc_sd": [float(np.std(bl, ddof=1) / math.sqrt(nb)), float(np.std(bh, ddof=1) / math.sqrt(nb))],
                       "left_out": int((~ok).sum())}
    return out


T3 = 3.182                 # D103 (3) and (5): t(3) = 3.182 as registered (D112; the exact 3.18245 was used before)


def stage2_form(point, sigma, dT):
    """D103 (3): s +- 1.96 se and +- 3.182 se, se = sigma sqrt(1/2 + 1/2) / dT (two cells a pack), in % per K."""
    se = 100.0 * sigma * math.sqrt(0.5 + 0.5) / dT
    t3 = T3
    return {"se": se, "z": [point - 1.96 * se, point + 1.96 * se], "t3": [point - t3 * se, point + t3 * se], "t3_value": t3}


# -------------------------------------------------------------------------------------------------------- the run
def form_block(lnL, ctx, A, n_boot, seed_k, label, with_ah=False):
    sig = noise_sigma(lnL, ctx)
    pt = {k: float(v) for k, v in derive(lnL, ctx).items()}
    return {"label": label, "sigma": sig, "sd_e_u": math.sqrt(2.0) * sig, "point": pt,
            "bootstrap": bootstrap(lnL, sig, ctx, A, seed_k, n_boot, chi=True, with_ah=with_ah)}


def run(data_dir, n_boot=C.N_BOOT, expected=None, power_sim=True):
    t0 = time.time()
    R = C.read(data_dir, expected)
    cl, Q, A, Adch = R["cells"], R["Q"], R["A"], R["Adch"]
    ctx = Ctx(cl)
    l = losses(Q)
    J = max(k for k in range(C.N_CHECKS) if np.all(np.isfinite(l[:, k])))
    c, m = common_level(l[:, C.N_CHECKS - 1])
    cells = []
    for i, cc in enumerate(cl):
        k, f, L = crossing(l[i], c)
        a0, a1 = C.A_at(A[i], C.CYC_PER_CHECK * (k - 1)), C.A_at(A[i], C.CYC_PER_CHECK * k)
        cells.append({**{x: cc[x] for x in ("pair", "pack", "folder", "position", "cell", "T", "role")},
                      "Q0_Ah": float(Q[i, 0]), "Q_final_Ah": float(Q[i, -1]), "Q_Ah": Q[i].tolist(), "loss": l[i].tolist(),
                      "loss_1": float(l[i, 1]), "loss_final": float(l[i, -1]), "lambda": float(l[i, J]),
                      "neg_ln_lambda": float(-math.log(l[i, J])) if l[i, J] > 0 else None,
                      "kstar": k, "f": float(f), "L_cycles": float(L), "ln_L": math.log(L),
                      "L_Ah": float(a0 + f * (a1 - a0)), "A_at_L_whole_cycles": float(C.A_at(A[i], L)),
                      "A_2000_Ah": float(A[i, -1]), "A_dch_Ah": float(Adch[i])})
    lnL = np.array([x["ln_L"] for x in cells])
    fallback = c < 0.02
    out = {"stage": 7, "part": "A", "data_dir_files": R["v1"]["files"], "v1": R["v1"], "J": J, "c": c, "m": m,
           "m_cell": cl[int(np.argmin(l[:, -1]))]["cell"], "fallback_used": bool(fallback),
           "n_boot": n_boot, "seeds": {k: [C.SEED, v] for k, v in GROUPS.items()}}
    # the registered form: ln L, or -ln lambda under the fallback (D102 (5))
    neg_ln_lam = np.array([x["neg_ln_lambda"] if x["neg_ln_lambda"] is not None else np.nan for x in cells])
    reg_lnL = neg_ln_lam if fallback else lnL
    sigma = noise_sigma(reg_lnL, ctx)
    point = {k: float(v) for k, v in derive(reg_lnL, ctx).items()}
    for h in ctx.held:
        w, cc_ = h["warm"], h["cool"]
        point[f"dL_Ah|{h['pack']}"] = cells[w]["L_Ah"] - cells[cc_]["L_Ah"]
    out["registered"] = {"form": "-ln lambda (fallback)" if fallback else "ln L", "sigma": sigma,
                         "sd_e_u": math.sqrt(2.0) * sigma, "point": point}
    out["registered"]["bootstrap"] = bootstrap(reg_lnL, sigma, ctx, A, GROUPS["registered"], n_boot, chi=True, with_ah=not fallback)
    sys.path.insert(0, os.path.join(C.SRC, "stage5"))
    sys.path.insert(0, os.path.join(C.SRC, "stage4"))
    import s5_inputs as A5                                    # noqa: E402  unchanged
    floors = A5.noise()
    out["registered"]["bootstrap_floors"] = {}
    for name, key in (("Geslin", "floor_Geslin"), ("KIT", "floor_KIT")):
        sc = floors[name]["sd_e"] / math.sqrt(2.0)
        b = bootstrap(reg_lnL, sc, ctx, A, GROUPS[key], n_boot, chi=False, with_ah=not fallback)
        out["registered"]["bootstrap_floors"][name] = b
    out["registered"]["stage2_form"] = {
        "s1": stage2_form(point["s1"], sigma, 12.5), "s2": stage2_form(point["s2"], sigma, 12.5),
        "s_b": stage2_form(point["s_b"], sigma, 25.0)}
    # each cell's own lifetime range (D103 (4))
    for i, x in enumerate(cells):
        x["L_range_uniform_pairs"] = [x["L_cycles"] * math.exp(-1.96 * sigma), x["L_cycles"] * math.exp(1.96 * sigma)]
        for name in ("Geslin", "KIT"):
            sc = floors[name]["sd_e"] / math.sqrt(2.0)
            x[f"L_range_{name}"] = [x["L_cycles"] * math.exp(-1.96 * sc), x["L_cycles"] * math.exp(1.96 * sc)]
    # throughput shares (D102 (7), D103 (5))
    sh = {"total": {}, "discharge": {}, "to_first_crossing": {}}
    def shares(a, b):
        La, Lb = cells[a]["L_cycles"], cells[b]["L_cycles"]
        Lm = min(La, Lb)
        Aa, Ab = float(C.A_at(A[a], Lm)), float(C.A_at(A[b], Lm))
        return {"total": A[a, -1] / (A[a, -1] + A[b, -1]), "discharge": Adch[a] / (Adch[a] + Adch[b]),
                "to_first_crossing": Aa / (Aa + Ab), "first_crossing_cycles": Lm}
    uni_sh = {T: shares(ctx.uni[T]["B1"], ctx.uni[T]["B2"]) for T in ctx.uni}
    t3 = T3
    for kind in ("total", "discharge", "to_first_crossing"):
        sd_sh = math.sqrt(sum((uni_sh[T][kind] - 0.5) ** 2 for T in uni_sh) / 3.0)
        sh[kind]["sd_sh"] = sd_sh
        sh[kind]["uniform_B1_shares"] = {ctx.uni[T]["pack"]: uni_sh[T][kind] for T in uni_sh}
        for h in ctx.held:
            s = shares(h["warm"], h["cool"])[kind]
            sh[kind][h["pack"]] = {"warm_share": s, "z": [s - 1.96 * sd_sh, s + 1.96 * sd_sh],
                                   "t3": [s - t3 * sd_sh, s + t3 * sd_sh]}
    held = []
    for h in ctx.held:
        w, cc_ = h["warm"], h["cool"]
        s = shares(w, cc_)
        larger = w if s["total"] > 0.5 else cc_
        first = w if cells[w]["L_cycles"] < cells[cc_]["L_cycles"] else cc_
        held.append({"pack": h["pack"], "warm": cl[w]["cell"], "cool": cl[cc_]["cell"], "warm_position": cl[w]["position"],
                     "T_warm": cl[w]["T"], "T_cool": cl[cc_]["T"], "dT": h["dT"],
                     "L_warm": cells[w]["L_cycles"], "L_cool": cells[cc_]["L_cycles"],
                     "L_Ah_warm": cells[w]["L_Ah"], "L_Ah_cool": cells[cc_]["L_Ah"],
                     "d": point[f"d|{h['pack']}"], "s_p": point[f"s_p|{h['pack']}"],
                     "dL_cycles": cells[w]["L_cycles"] - cells[cc_]["L_cycles"], "dL_Ah": cells[w]["L_Ah"] - cells[cc_]["L_Ah"],
                     "share_total": s["total"], "share_discharge": s["discharge"], "share_to_first_crossing": s["to_first_crossing"],
                     "first_to_reach_c": cl[first]["cell"], "warm_first": first == w,
                     "warm_L_Ah_shorter": cells[w]["L_Ah"] < cells[cc_]["L_Ah"],
                     "ageing_goes_with_throughput": larger == first})
    out["held"] = held
    out["shares"] = sh
    out["cells"] = cells
    # D104 (1): the first interval in its rate form, -ln l(i, 1)
    l1 = l[:, 1]
    if np.all(l1 > 0):
        out["rate_form"] = form_block(-np.log(l1), ctx, A, n_boot, GROUPS["rate_form"], "-ln l(i, 1)")
    else:
        out["rate_form"] = {"label": "-ln l(i, 1)", "not_computed": "a loss at the check at 125 cycles is not positive",
                            "loss_1": l1.tolist()}
    # D104 (2): the record without the first interval
    lp = losses(Q, base=1)
    cp, mp = common_level(lp[:, -1])
    Lp = []
    for i in range(12):
        k, f, L = crossing(lp[i], cp, base=1)
        Lp.append({"cell": cl[i]["cell"], "kstar": k, "f": f, "L_prime_cycles_from_125": L})
        cells[i]["L_prime_cycles_from_125"] = L
    wf = form_block(np.log([x["L_prime_cycles_from_125"] for x in Lp]), ctx, A, n_boot, GROUPS["without_first"],
                    "ln L' (capacities referred to the check at 125 cycles)")
    wf.update({"c_prime": cp, "m_prime": mp, "cells": Lp})
    out["without_first"] = wf
    # D102 (5): the loss at the last common check, beside every lifetime result
    if np.all(np.isfinite(neg_ln_lam)):
        out["lambda_form"] = form_block(neg_ln_lam, ctx, A, n_boot, GROUPS["lambda_form"], "-ln lambda(i), check J")
    # D105 (5): power with the uniform pairs' noise; V5
    import a0_power as P0                                     # noqa: E402  src/stage7/a0_power.py (Part A0)
    sd_u = math.sqrt(2.0) * sigma
    shape = {"kind": "normal", "sd_e": sd_u} if power_sim else None
    pw = P0.power_table(sd_u, "uniform pairs", simulate_shape=shape)
    a0 = json.load(open(os.path.join(C.RESULTS, "stage7_a0_power.json")))
    sb = abs(point["s_b"]) / 100.0
    pw["beta_detectable"] = {"stage5_calc_df2": pw["within"]["stage5_calc_df2"] / sb if sb else None,
                             "t_df3": pw["within"]["t_df3"] / sb if sb else None,
                             "normal": pw["within"]["normal"] / sb if sb else None}
    for name in ("Geslin", "KIT"):
        w = a0["floors"][name]["within"]
        pw[f"beta_detectable_{name}"] = w["stage5_calc_df2"] / sb if sb else None
    v5 = {}
    for name in ("Geslin", "KIT"):
        w = a0["floors"][name]["within"]
        v5[name] = (w["stage5_sim_df2_lognormal"] - w["stage5_calc_df2"]) / w["stage5_calc_df2"]
    if shape is not None:
        v5["uniform_pairs_normal_shape"] = (pw["within"]["stage5_sim_df2_lognormal"] - pw["within"]["stage5_calc_df2"]) / pw["within"]["stage5_calc_df2"]
    out["power_uniform_pairs"] = pw
    out["v5"] = {"relative_differences": v5, "rule": "within 15 % (D108)",
                 "pass": all(abs(v) <= 0.15 for v in v5.values()),
                 "note": "the uniform-pair row simulates normal deviations (no shape is registered for them); the key "
                         "'stage5_sim_df2_lognormal' is the A0 function's name for the simulated value"}
    out["runtime_s"] = time.time() - t0
    return out


def write_cells_csv(res, p):
    keys = ["pair", "pack", "position", "cell", "T", "role", "Q0_Ah", "Q_final_Ah", "loss_1", "loss_final", "lambda",
            "neg_ln_lambda", "kstar", "f", "L_cycles", "ln_L", "L_Ah", "A_at_L_whole_cycles", "A_2000_Ah", "A_dch_Ah",
            "L_prime_cycles_from_125"]
    with open(p, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(keys + ["L_lo_uniform_pairs", "L_hi_uniform_pairs"])
        for x in res["cells"]:
            w.writerow([x[k] for k in keys] + x["L_range_uniform_pairs"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("--out", default=os.path.join(C.RESULTS, "stage7_partA.json"))
    ap.add_argument("--cells-csv", default=os.path.join(C.RESULTS, "stage7_cells.csv"))
    ap.add_argument("--boot", type=int, default=C.N_BOOT)
    ap.add_argument("--expected", default=None, help="JSON {file: {bytes, sha256}} in place of Part A0's record")
    ap.add_argument("--no-power-sim", action="store_true")
    a = ap.parse_args()
    exp = json.load(open(a.expected)) if a.expected else None
    res = run(a.data_dir, a.boot, exp, power_sim=not a.no_power_sim)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        json.dump(res, fh, indent=1, default=C._default)
    write_cells_csv(res, a.cells_csv)
    r = res["registered"]["point"]
    print(f"c = {res['c']:.2f} (m {res['m']:.5f}, {res['m_cell']}), fallback {res['fallback_used']}; "
          f"s1 {r['s1']:+.3f}, s2 {r['s2']:+.3f}, s_b {r['s_b']:+.3f}, s_w {r['s_w']:+.3f} % per K, beta {r['beta']:.4f}; "
          f"{res['runtime_s']:.1f} s")


if __name__ == "__main__":
    main()
