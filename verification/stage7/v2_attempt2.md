# V2, attempt 2: the main analysis against the independent recomputation

Rule (D108): every deterministic number to 1e-9 relative, every interval end within three Monte Carlo standard deviations of the difference, every verdict. Spread of the interval ends: each code's replicate runs with new seeds (100 each; D112).

Deterministic numbers compared: 1884; outside 1e-9 relative: 0. Largest relative difference: 0.13 (B.c3_charge.h25.energy_residual_rel).
Interval ends compared: 312; beyond three standard deviations: 1 (expected by chance 1.0); beyond two: 20 (expected 14.6); root mean square z 1.04. Largest: 3.64 (A.rate.bootstrap_chi2.s1[lo]).
Verdicts and clauses compared: 35; disagreeing: 0.
Beside, Monte Carlo estimates that are not interval ends: 4886; beyond three standard deviations 33 (expected by chance 33.3), beyond two 280 (expected 285.0); root mean square z 1.05. Largest: 4.94 (C.Stage 6 Severson s_w.normal_Geslin.registered.with.median).
Keys present on one side only (not compared): 0.

| Prediction | Main | Checker |
|---|---|---|
| P1 | fails | fails |
| P2 | holds | holds |
| P3 | holds | holds |
| P4 | holds | holds |
| P5 | fails | fails |
| P6 | holds | holds |
| P7 | holds | holds |

## Interval ends beyond three standard deviations

- {"name": "A.rate.bootstrap_chi2.s1[lo]", "main": 0.45502304414783606, "checker": 0.2230762187459738, "diff": 0.23194682540186226, "main_path": "rate_form/bootstrap/q/s1/ci95/0", "checker_path": "partA/forms/rate/bootstrap_chi2/s1_pct_per_K/ci95/0", "main_mc_sd": 0.04487084755321049, "checker_mc_sd": 0.04535012296194902, "main_rep_mean": 0.4125313953961422, "checker_rep_mean": 0.40995134234124175, "replicates": [100, 100], "sd_source": "replicate runs with new seeds", "diff_in_sd": 3.6357148020084216, "pass": false}

V2, attempt 2: fails.
