#!/usr/bin/env python3
"""Stage 7, Part A0.6: the smallest lever and recovery coefficient this dataset can tell from zero (DECISIONS.md D105).

Evaluated before any outcome is opened under the floors of Stages 1 and 2 (Stage 4's registered shapes, read through
Stage 5's src/stage5/s5_inputs.noise); the same functions are evaluated after the lifetimes are read with the noise of
the uniform packs' pairs (src/stage7/s7_analysis.py calls power_table with that sd(e)).

Designs (D105):
  between-pack lever: two packs of two cells, dT = 12.5 or 25 K; the test uses the uniform pairs' variance (df 3):
      noncentral t, df 3, noncentrality |s| dT / sigma_cell, sigma_cell = sd(e) / sqrt(2)
  within-pack lever s_w: the three held-apart packs, dT = 25, 25, 12.5 K:
      (a) Stage 5's calculation, src/stage4/experiment.power_t(3, |s| dT_rms, sd(e)): noncentrality
          |s| sqrt(sum dT^2) / sd(e), df 2 (the test's own residual variance)
      (b) the test with the uniform pairs' variance: the same noncentrality, df 3
      (c) beside, the variance known: the normal test
      and, for (a), Stage 5's simulation with the registered log-normal shape (10,000 synthetic datasets)
  recovery coefficient: beta = s_w / s_b, so the smallest beta told from zero is the detectable |s_w| over |s_b|.

Writes results/stage7_a0_power.json.

Usage: python3 src/stage7/a0_power.py
"""
import json, math, os, sys

import numpy as np
from scipy import optimize, stats

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
for p in (os.path.join(SRC, "stage5"), os.path.join(SRC, "stage4")):
    if p not in sys.path:
        sys.path.insert(0, p)
import s5_inputs as A5                  # noqa: E402  src/stage5/s5_inputs.py, unchanged
import s5_power as P5                   # noqa: E402  src/stage5/s5_power.py, unchanged
import experiment as EX4                # noqa: E402  src/stage4/experiment.py, unchanged

ALPHA, POWER = 0.05, 0.80
DT_HELD = np.array([25.0, 25.0, 12.5])          # the +25, -25 and -12.5 packs (Table 1)
DT_BETWEEN = (12.5, 25.0)                        # 20 to 32.5 or 32.5 to 45 C, and 20 to 45 C
SEED_SIM = 20261207


def power_nct(nc, df):
    """Two-sided power of the t test with df degrees of freedom at noncentrality nc (df = inf: the normal test)."""
    if math.isinf(df):
        zc = stats.norm.ppf(1.0 - ALPHA / 2.0)
        return float(stats.norm.sf(zc - nc) + stats.norm.cdf(-zc - nc))
    tc = stats.t.ppf(1.0 - ALPHA / 2.0, df)
    up = float(stats.nct.sf(tc, df, nc))
    lo = float(stats.nct.cdf(-tc, df, nc))
    if not math.isfinite(lo):
        if stats.norm.cdf(-nc) > 1e-12:
            raise SystemExit("noncentral t lower tail undefined")
        lo = 0.0
    return up + lo


def nc_needed(df):
    f = lambda nc: power_nct(nc, df) - POWER
    return optimize.brentq(f, 0.0, 200.0, xtol=1e-14, rtol=1e-13, maxiter=500)


def power_table(sd_e, name, simulate_shape=None):
    """Detectable |s| (per K, as a fraction) for the designs of D105 at pair-difference noise sd(e)."""
    sigma_cell = sd_e / math.sqrt(2.0)
    S = float(DT_HELD @ DT_HELD)
    out = {"noise": name, "sd_e": sd_e, "sigma_cell": sigma_cell, "between": {}, "within": {}}
    for dT in DT_BETWEEN:
        out["between"]["dT_%g" % dT] = {
            "t_df3": nc_needed(3) * sigma_cell / dT,
            "normal": nc_needed(math.inf) * sigma_cell / dT,
        }
    dT_rms = math.sqrt(S / len(DT_HELD))
    out["within"] = {
        "sum_dT2": S,
        "stage5_calc_df2": P5.detectable_calc(len(DT_HELD), dT_rms, sd_e),
        "t_df3": nc_needed(3) * sd_e / math.sqrt(S),
        "normal": nc_needed(math.inf) * sd_e / math.sqrt(S),
    }
    if simulate_shape is not None:
        fd = P5.FixedDesign(DT_HELD, simulate_shape, SEED_SIM)
        f = lambda s: fd.power(s) - POWER
        hi = out["within"]["stage5_calc_df2"] * 4.0
        while f(hi) < 0:
            hi *= 2.0
        lo = 0.0
        while hi - lo > 1e-6 * hi:
            mid = 0.5 * (lo + hi)
            if f(mid) >= 0:
                hi = mid
            else:
                lo = mid
        out["within"]["stage5_sim_df2_lognormal"] = hi
        out["within"]["sim"] = {"datasets": P5.N_EXP, "seed": SEED_SIM, "shape": simulate_shape["kind"]}
    return out


def main():
    floors = A5.noise()
    res = {"designs": {"between_dT_K": list(DT_BETWEEN), "within_dT_K": DT_HELD.tolist(),
                       "nc_needed": {"t_df2": nc_needed(2), "t_df3": nc_needed(3), "normal": nc_needed(math.inf)}},
           "floors": {}}
    for name in ("Geslin", "KIT"):
        f = floors[name]
        shape = {"kind": "lognormal", "mu": f["mu"], "sigma": f["sigma"], "sd_e": f["sd_e"]}
        t = power_table(f["sd_e"], name, simulate_shape=shape)
        t["floor"] = {k: f[k] for k in ("mean", "p95", "median", "pairs", "file")}
        res["floors"][name] = t
    res["beta_note"] = ("the smallest beta told from zero is the detectable |s_w| divided by |s_b|; it is evaluated at "
                        "the predicted s_b in predictions_stage7.md and at the measured s_b after the lifetimes are read")
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "stage7_a0_power.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    for name, t in res["floors"].items():
        b, w = t["between"], t["within"]
        print(f"{name}: sd(e) {t['sd_e']:.5f}; between dT 12.5: {100*b['dT_12.5']['t_df3']:.3f} (t3) "
              f"{100*b['dT_12.5']['normal']:.3f} (z); dT 25: {100*b['dT_25']['t_df3']:.3f} {100*b['dT_25']['normal']:.3f}; "
              f"within: Stage 5 calc {100*w['stage5_calc_df2']:.3f}, sim {100*w['stage5_sim_df2_lognormal']:.3f}, "
              f"t3 {100*w['t_df3']:.3f}, z {100*w['normal']:.3f} % per K")


if __name__ == "__main__":
    main()
