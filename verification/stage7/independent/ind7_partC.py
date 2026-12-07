"""Independent checker of Stage 7, Part C: what half a kelvin can do (DECISIONS.md D107), with V7 (D108).

The band of levers is not pooled. A four-cell parallel module carries the registered offsets from the module mean,
equally spaced over the spread, with Stage 1's duplicate floor as noise in Stage 4's log-normal shape at the cell
scale; the gap G = (max L - min L) / mean L is simulated with and without the thermal term from the same draws.
This checker's own code and seeds.
"""
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import ind7_common as CM
import ind7_stats as ST

SPREAD_REF = 0.471            # K, the model paper's largest difference between its four cells
SPREAD_ALT = 0.227            # K, after the rearrangement
N_MOD_C2 = 100_000            # D107 (2): modules per lever and arrangement
N_MOD_C3 = 1_000_000          # D107 (3): modules with common draws
N_V7 = 10_000                 # D107 (3) and V7: experiments at the calculated n
PAPER_PCT = 5.2               # the model paper's energy loss change, from -7.83 to -7.42 % over 500 cycles

ARRANGEMENTS = {
    "registered_equally_spaced": np.array([-0.5, -1.0 / 6.0, 1.0 / 6.0, 0.5]),
    "bracket_two_at_each_end": np.array([-0.5, -0.5, 0.5, 0.5]),
    "bracket_one_at_each_end_two_at_the_mean": np.array([-0.5, 0.0, 0.0, 0.5]),
}


def offsets(name, spread):
    return ARRANGEMENTS[name] * spread


def v_T(off):
    """The population variance of the four offsets."""
    off = np.asarray(off, dtype=float)
    return float(np.mean((off - off.mean()) ** 2))


def noise_models(floors):
    """D107 (2): each cell's deviation in ln L is S X / sqrt(2), X log-normal with the floor's mu and sigma (D61)
    and S = +-1 with equal chance, so its mean square is sd(e)^2 / 2; the KIT floor and normal deviations of the
    same mean square beside."""
    out = {}
    for name in ("Geslin", "KIT"):
        f = floors[name]
        out[name] = {"kind": "lognormal_signed", "mu": f["mu"], "sigma": f["sigma"], "sd_e": f["sd_e"],
                     "sd_cell": f["sd_e"] / math.sqrt(2.0), "registered": name == "Geslin",
                     "label": f"{name} floor, Stage 4's log-normal shape at the cell scale"}
    out["normal_Geslin"] = {"kind": "normal", "sd_e": floors["Geslin"]["sd_e"],
                            "sd_cell": floors["Geslin"]["sd_e"] / math.sqrt(2.0), "registered": False,
                            "label": "normal cell deviations of the Geslin floor's mean square (beside)"}
    out["normal_KIT"] = {"kind": "normal", "sd_e": floors["KIT"]["sd_e"],
                         "sd_cell": floors["KIT"]["sd_e"] / math.sqrt(2.0), "registered": False,
                         "label": "normal cell deviations of the KIT floor's mean square (beside)"}
    return out


def draw_e(nm, n, gen, ncell=4):
    """(ncell, n) cell deviations in ln L of the noise model nm."""
    if nm["kind"] == "normal":
        return nm["sd_cell"] * gen.standard_normal((ncell, n))
    mag = np.exp(nm["mu"] + nm["sigma"] * gen.standard_normal((ncell, n)))
    sign = np.where(gen.random((ncell, n)) < 0.5, -1.0, 1.0)
    return sign * mag / math.sqrt(2.0)


def gap(lnL):
    """G = (max L - min L) / mean L over the four cells of each module; lnL is (4, n)."""
    L = np.exp(lnL)
    mx = np.maximum(np.maximum(L[0], L[1]), np.maximum(L[2], L[3]))
    mn = np.minimum(np.minimum(L[0], L[1]), np.minimum(L[2], L[3]))
    mean = (L[0] + L[1] + L[2] + L[3]) * 0.25
    return (mx - mn) / mean


def gap_stats(g):
    """The median, mean and 95th percentile of G (numpy's linear interpolation), and its standard deviation."""
    q = np.percentile(g, [50.0, 95.0])
    return {"median": float(q[0]), "mean": float(g.mean()), "p95": float(q[1]), "sd": float(g.std(ddof=1))}


def within_module_var(lnL):
    """The mean over modules of the population variance of ln L across the four cells."""
    m = (lnL[0] + lnL[1] + lnL[2] + lnL[3]) * 0.25
    v = sum((lnL[i] - m) ** 2 for i in range(4)) * 0.25
    return float(v.mean())


def pooled_var(lnL):
    """The population variance of ln L over every cell of every module (about the overall mean)."""
    return float(np.var(lnL))


def _sig3(v):
    return float(f"{v:.3g}")


def gap_mc_sd(g_th, g_no, nb=20):
    """Monte Carlo standard deviations of the median, mean and 95th percentile of G with and without the thermal
    term, and of their increases (common draws), from nb equal batches (the batch values' standard deviation over
    sqrt(nb)), to three significant digits; the increases in percentage points."""
    bs = len(g_th) // nb
    W, N = [], []
    for b in range(nb):
        a, c = g_th[b * bs:(b + 1) * bs], g_no[b * bs:(b + 1) * bs]
        qa, qc = np.percentile(a, [50.0, 95.0]), np.percentile(c, [50.0, 95.0])
        W.append([qa[0], a.mean(), qa[1]])
        N.append([qc[0], c.mean(), qc[1]])
    W, N = np.array(W), np.array(N)
    sd = lambda M: [_sig3(v) for v in np.std(M, axis=0, ddof=1) / math.sqrt(nb)]
    return {"order": "median, mean, p95", "with": sd(W), "without": sd(N), "increase_pct_points": sd(100.0 * (W - N))}


def band(partA_point, stage2, stage3, stage6):
    """D107 (1): the band, not pooled, each lever with its interval, chemistry and conditions."""
    out = []
    kokam = ("Kokam SLPB11543140H5 pouch, 5 Ah, NMC/LCO blend against graphite")
    cond = "2C cycling between plates at set points, 20 to 45 C, 1S2P packs (Naylor Marlow, Chen and Wu 2024)"
    if partA_point is not None:
        names = {"s1": "Part A s1 (20 to 32.5 C, between uniform packs)",
                 "s2": "Part A s2 (32.5 to 45 C, between uniform packs)",
                 "sb": "Part A s_b (20 to 45 C, between uniform packs)",
                 "sw": "Part A s_w (within the three held-apart packs)",
                 "spf": "Part A s_pf (position-free, the two 25 K packs)"}
        for k, label in names.items():
            out.append({"source": "Stage 7 Part A", "label": label, "cell": kokam, "conditions": cond,
                        "s": partA_point["levers"][k], "ci95": partA_point["ci95"][k], "key": k})
    for l in stage2 + stage3 + stage6:
        out.append({"source": l["source"], "label": l["label"], "cell": l["cell"], "conditions": l["conditions"],
                    "s": l["s"], "ci95": l["ci95"], "key": l["label"]})
    for i, l in enumerate(out):
        l["index"] = i
        l["abs_s"] = abs(l["s"])
        l["s_pct_per_K"] = 100.0 * l["s"]
        l["ci95_pct_per_K"] = [100.0 * l["ci95"][0], 100.0 * l["ci95"][1]] if l["ci95"] is not None else None
    return out


def divergence(levers):
    """D107 (2): the implied divergence |s| x 0.471, as D60, with the interval's least and greatest |s|
    (zero at the low end where the interval holds zero)."""
    out = {}
    for l in levers:
        rec = {"divergence_pct": 100.0 * l["abs_s"] * SPREAD_REF}
        if l["ci95"] is not None:
            lo, hi = l["ci95"]
            if lo <= 0.0 <= hi:
                a, b = 0.0, max(abs(lo), abs(hi))
            else:
                a, b = min(abs(lo), abs(hi)), max(abs(lo), abs(hi))
            rec["divergence_ci95_pct"] = [100.0 * a * SPREAD_REF, 100.0 * b * SPREAD_REF]
        for arr in ARRANGEMENTS:
            o = offsets(arr, SPREAD_REF)
            rec[f"divergence_hot_minus_cold_pct_{arr}"] = 100.0 * l["abs_s"] * float(o.max() - o.min())
        out[l["label"]] = rec
    return out


def gaps(levers, nms, n_mod=N_MOD_C2):
    """D107 (2): per lever, arrangement and noise model, the distribution of G with and without the thermal term
    from the same draws; the analytic thermal share and the simulated one.

    The simulated share (registered reading, FLAGS.md): the analytic ratio s^2 v_T / (s^2 v_T + sd(e)^2 / 2) with
    the cells' noise variance taken from the draws, mean(e^2), which is unbiased for sd(e)^2 / 2. Beside it, two
    other simulated forms: (i) s^2 v_T over the population variance of ln L pooled over every cell of every module,
    which has the same expectation to first order; (ii) s^2 v_T over the mean within-module population variance of
    ln L across the four cells, which carries only three quarters of the cell noise variance in expectation and so
    exceeds the analytic share by up to a third where the share is small."""
    out = {}
    for ni, (nname, nm) in enumerate(nms.items()):
        per_noise = {}
        for ai, arr in enumerate(ARRANGEMENTS):
            off = offsets(arr, SPREAD_REF)
            vT = v_T(off)
            per_arr = {"offsets_K": off.tolist(), "v_T_K2": vT, "modules": n_mod, "levers": {}}
            for l in levers:
                gen = CM.rng("c2_noise", ni, l["index"], ai)
                e = draw_e(nm, n_mod, gen)
                g_no = gap(e)
                lnL = -l["s"] * off[:, None] + e
                g_th = gap(lnL)
                a = l["s"] ** 2 * vT
                s_an = a / (a + nm["sd_e"] ** 2 / 2.0)
                e2 = e * e
                m2 = float(e2.mean())
                sd_m2 = float(e2.std(ddof=1) / math.sqrt(e2.size))
                s_sim = a / (a + m2)
                mc_share = a / (a + m2) ** 2 * sd_m2
                pv, wm = pooled_var(lnL), within_module_var(lnL)
                r = {"with_thermal": gap_stats(g_th), "without_thermal": gap_stats(g_no)}
                for stat in ("median", "mean", "p95"):
                    r[f"increase_{stat}_pct_points"] = 100.0 * (r["with_thermal"][stat] - r["without_thermal"][stat])
                r["mc_sd"] = gap_mc_sd(g_th, g_no)
                r.update({"thermal_share_analytic": s_an, "thermal_share_simulated": s_sim,
                          "thermal_share_simulated_mc_sd": mc_share,
                          "thermal_share_sim_pooled_var_form": (a / pv if pv > 0 else float("nan")),
                          "thermal_share_sim_within_module_var_form": (a / wm if wm > 0 else float("nan")),
                          "V7_share_rel_diff": (s_sim - s_an) / s_an if s_an > 0 else float("nan"),
                          "V7_share_pass": (bool(abs(s_sim - s_an) <= 0.02 * s_an) if s_an > 0.01 else None),
                          "seed": CM.seed_record("c2_noise", ni, l["index"], ai)})
                per_arr["levers"][l["label"]] = r
            per_noise[arr] = per_arr
        out[nname] = {"noise": nname, "arrangements": per_noise}
    return out


def pairs_needed(levers, nms, n_mod=N_MOD_C3, arr="registered_equally_spaced"):
    """D107 (3): the two arrangements are the registered offsets over 0.471 K and over 0.227 K; a pair is one module
    of each, sharing no cell. delta = E[G(0.471)] - E[G(0.227)] from n_mod modules with the same draws in both;
    the pair standard deviation sqrt(Var G(0.471) + Var G(0.227)); n = n_required(delta, sd), the paired t-test
    two-sided at 5 % with power 0.80 (none if delta <= 0), and the modules 2n."""
    o1, o2 = offsets(arr, SPREAD_REF), offsets(arr, SPREAD_ALT)
    out = {}
    for ni, (nname, nm) in enumerate(nms.items()):
        per = {"noise": nname, "arrangement": arr, "offsets_0.471_K": o1.tolist(), "offsets_0.227_K": o2.tolist(),
               "modules": n_mod, "levers": {}}
        for l in levers:
            gen = CM.rng("c3_noise", ni, l["index"])
            e = draw_e(nm, n_mod, gen)
            g1 = gap(-l["s"] * o1[:, None] + e)
            g2 = gap(-l["s"] * o2[:, None] + e)
            delta = float(g1.mean() - g2.mean())
            sd = math.sqrt(float(g1.var(ddof=1) + g2.var(ddof=1)))
            mc_delta = float(np.std(g1 - g2, ddof=1) / math.sqrt(n_mod))
            n = ST.n_required(delta, sd) if delta > 0 else None
            per["levers"][l["label"]] = {
                "mean_G_0.471": float(g1.mean()), "mean_G_0.227": float(g2.mean()),
                "delta": delta, "delta_mc_sd": mc_delta, "sd_pair_difference": sd,
                "pairs_needed": n, "modules_needed": (2 * n) if n else None,
                "power_at_n": ST.power_n(n, delta, sd) if n else None,
                "seed": CM.seed_record("c3_noise", ni, l["index"])}
        out[nname] = per
    return out


def _v7_worker(args):
    """Rejections over n_exp experiments of n pairs each, with fresh draws. A pair is one module at 0.471 K and one
    at 0.227 K, sharing no cell; the paired t-test of their G differences against zero, two-sided at 5 %."""
    s, nm, n, n_exp, extra = args
    o1, o2 = offsets("registered_equally_spaced", SPREAD_REF), offsets("registered_equally_spaced", SPREAD_ALT)
    tc = float(ST.stats.t.isf(ST.ALPHA / 2.0, n - 1))
    gen = CM.rng(*extra)
    per = max(1, int(2 * 10 ** 6 // max(n, 1)))
    rej, done = 0, 0
    while done < n_exp:
        k = min(per, n_exp - done)
        e1, e2 = draw_e(nm, k * n, gen), draw_e(nm, k * n, gen)
        d = (gap(-s * o1[:, None] + e1) - gap(-s * o2[:, None] + e2)).reshape(k, n)
        m, sd = d.mean(axis=1), d.std(axis=1, ddof=1)
        rej += int(np.sum(np.abs(m / (sd / math.sqrt(n))) > tc))
        done += k
    return rej


def v7_power(s, nm, n, med_index, n_exp=N_V7, workers=None):
    """V7: the simulated power of the paired t-test at n pairs, over n_exp experiments, with fresh draws
    throughout, spread over at most four processes. (Resampling a pool of pair differences was tried and left out:
    the pool's own mean carries a Monte Carlo error of several per cent of delta at the warm median, which moves
    the simulated power by more than the check's own band.)"""
    if workers is None:
        workers = min(4, os.cpu_count() or 1)
    total = n_exp * n
    jobs = []
    if total > 2 * 10 ** 7 and workers > 1:
        base = n_exp // workers
        counts = [base + (1 if i < n_exp - base * workers else 0) for i in range(workers)]
    else:
        counts = [n_exp]
    for i, cnt in enumerate(counts):
        if cnt:
            jobs.append((s, nm, n, cnt, ("v7", med_index, i)))
    t0 = time.time()
    if len(jobs) == 1:
        rej = _v7_worker(jobs[0])
    else:
        with ProcessPoolExecutor(max_workers=len(jobs)) as ex:
            rej = int(sum(ex.map(_v7_worker, jobs)))
    p = rej / n_exp
    return {"pairs": n, "experiments": n_exp, "simulated_power": p,
            "mc_sd_of_power": math.sqrt(max(p * (1 - p), 0.0) / n_exp),
            "method": "fresh draws", "workers": len(jobs), "pair_draws": total,
            "seconds": round(time.time() - t0, 1),
            "pass_0.75_to_0.85": 0.75 <= p <= 0.85,
            "seeds": [CM.seed_record(*j[4]) for j in jobs]}


def measures_52(levers):
    """D107 (4): for each lever, (i) the change in the hottest-to-coolest ln-lifetime difference, |s| x 0.244 K, and
    (ii) the relative change in the module's mean cell ageing rate, mean of exp(s (T_i - T_mean)) at 0.471 over the
    same at 0.227, minus one."""
    out = {"paper_pct": PAPER_PCT,
           "paper_note": "the paper's 5.2 % is the relative change in a simulated module's energy loss over 500 cycles "
                         "after its cells were rearranged, which also changed their currents (E_lost from -7.83 to "
                         "-7.42 %); this study's measures are what temperature alone implies through a measured lever",
           "dT_change_K": SPREAD_REF - SPREAD_ALT, "levers": {}}
    for l in levers:
        rec = {"measure_i_change_in_hot_cold_lnL_difference_pct": 100.0 * l["abs_s"] * (SPREAD_REF - SPREAD_ALT)}
        for arr in ARRANGEMENTS:
            o1, o2 = offsets(arr, SPREAD_REF), offsets(arr, SPREAD_ALT)
            # mean exp(s t) at 0.471 over the same at 0.227, minus one, written with expm1 so that the small
            # values (down to about 1e-8) keep their relative precision: (E1 - E2) / (1 + E2), Ek = mean expm1(s t)
            e1, e2 = float(np.mean(np.expm1(l["s"] * o1))), float(np.mean(np.expm1(l["s"] * o2)))
            r = (e1 - e2) / (1.0 + e2)
            key = "measure_ii_relative_change_in_mean_ageing_rate_pct"
            rec[key if arr == "registered_equally_spaced" else key + "_" + arr] = 100.0 * r
        out["levers"][l["label"]] = rec
    out["largest_measure_ii_pct"] = max(v["measure_ii_relative_change_in_mean_ageing_rate_pct"] for v in out["levers"].values())
    out["largest_measure_i_pct"] = max(v["measure_i_change_in_hot_cold_lnL_difference_pct"] for v in out["levers"].values())
    return out


def run(partA_point, stage2, stage3, stage6, floors, medians, n_mod_c2=N_MOD_C2, n_mod_c3=N_MOD_C3,
        n_v7=N_V7, do_v7=True):
    lev = band(partA_point, stage2, stage3, stage6)
    nms = noise_models(floors)
    out = {"band": lev, "band_levers": len(lev), "noise_models": nms,
           "arrangements": {k: {"offsets_0.471_K": offsets(k, SPREAD_REF).tolist(),
                                "offsets_0.227_K": offsets(k, SPREAD_ALT).tolist(),
                                "v_T_K2_at_0.471": v_T(offsets(k, SPREAD_REF)),
                                "v_T_K2_at_0.227": v_T(offsets(k, SPREAD_ALT))} for k in ARRANGEMENTS},
           "divergence": divergence(lev),
           "gaps": gaps(lev, nms, n_mod_c2),
           "pairs_needed": pairs_needed(lev, nms, n_mod_c3),
           "measures_52": measures_52(lev)}
    def v7_summary(noise, arr):
        recs = {lab: v for lab, v in out["gaps"][noise]["arrangements"][arr]["levers"].items()
                if v["V7_share_pass"] is not None}
        return {"levers_scored": len(recs),
                "pass_all": all(v["V7_share_pass"] for v in recs.values()),
                "max_abs_rel_diff": max((abs(v["V7_share_rel_diff"]) for v in recs.values()), default=None),
                "max_abs_rel_diff_in_mc_sd": max((abs(v["thermal_share_simulated"] - v["thermal_share_analytic"]) /
                                                  v["thermal_share_simulated_mc_sd"] for v in recs.values()),
                                                 default=None),
                "failures": [lab for lab, v in recs.items() if not v["V7_share_pass"]]}

    out["V7_share"] = v7_summary("Geslin", "registered_equally_spaced")
    out["V7_share"]["note"] = ("registered: the Geslin floor at the registered offsets, every lever whose analytic share "
                               "exceeds 1 %; the simulated share rests on the cells' noise variance taken from "
                               "400,000 draws, whose Monte Carlo relative standard deviation is about 0.8 %, so the "
                               "2 % rule is about a two and a half standard deviation test for each lever")
    out["V7_share_beside"] = {f"{nm}.{arr}": v7_summary(nm, arr) for nm in out["gaps"] for arr in ARRANGEMENTS
                              if not (nm == "Geslin" and arr == "registered_equally_spaced")}
    if do_v7:
        out["V7_power"] = {}
        for mi, (bandname, med) in enumerate(medians.items()):
            lab = f"band median {bandname} ({med['label']})"
            rec = out["pairs_needed"]["Geslin"]["levers"].get(med["label"])
            if rec is None or rec["pairs_needed"] is None:
                out["V7_power"][bandname] = {"label": lab, "note": "no n calculated (delta not above zero)"}
                continue
            r = v7_power(med["s"], nms["Geslin"], rec["pairs_needed"], mi, n_v7)
            r["label"] = lab
            r["s_pct_per_K"] = 100.0 * med["s"]
            out["V7_power"][bandname] = r
        out["V7_power"]["pass_all"] = all(v.get("pass_0.75_to_0.85", False) for k, v in out["V7_power"].items()
                                          if k in medians)
    return out
