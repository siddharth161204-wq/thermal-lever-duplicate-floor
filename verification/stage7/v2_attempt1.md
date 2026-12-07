# V2, attempt 1: the main analysis against the independent recomputation

Rule (D108): every deterministic number to 1e-9 relative, every interval end within three Monte Carlo standard deviations of the difference, every verdict. Spread of the interval ends: each code's 20 batches.

Deterministic numbers compared: 1886; outside 1e-9 relative: 14. Largest relative difference: 0.13 (B.c3_charge.h25.energy_residual_rel).
Interval ends compared: 312; beyond three standard deviations: 5 (expected by chance 1.5); beyond two: 19 (expected 16.6); root mean square z 1.10. Largest: 3.60 (A.rate.bootstrap_chi2.s_pf[hi]).
Verdicts and clauses compared: 35; disagreeing: 0.
Beside, Monte Carlo estimates that are not interval ends: 4884; beyond three standard deviations 33 (expected by chance 33.3), beyond two 280 (expected 284.9); root mean square z 1.05. Largest: 4.94 (C.Stage 6 Severson s_w.normal_Geslin.registered.with.median).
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

## Deterministic numbers outside 1e-9

- {"name": "A.reg.stage2_form.s1.t3[0]", "main": 2.1348228258320834, "checker": 2.1350677541252265, "rel": 0.00011471687147628966, "abs": 0.000244928293143154, "pass": false}
- {"name": "A.reg.stage2_form.s1.t3[1]", "main": 5.6278181813734625, "checker": 5.627573253080318, "rel": 4.352100321127783e-05, "abs": 0.0002449282931440422, "pass": false}
- {"name": "A.reg.stage2_form.s2.t3[0]", "main": 4.6760008866184135, "checker": 4.676245814911556, "rel": 5.237712105750332e-05, "abs": 0.00024492829314226583, "pass": false}
- {"name": "A.reg.stage2_form.s2.t3[1]", "main": 8.168996242159793, "checker": 8.168751313866649, "rel": 2.9982666888739546e-05, "abs": 0.0002449282931440422, "pass": false}
- {"name": "A.reg.stage2_form.s_b.t3[0]", "main": 4.2786606951105925, "checker": 4.278783159257165, "rel": 2.8621255626630533e-05, "abs": 0.0001224641465720211, "pass": false}
- {"name": "A.reg.stage2_form.s_b.t3[1]", "main": 6.025158372881282, "checker": 6.0250359087347105, "rel": 2.032546515662285e-05, "abs": 0.00012246414657113291, "pass": false}
- {"name": "A.P32.5/+25.0.share_total.t3[0]", "main": 0.5308773929927428, "checker": 0.5308810782751309, "rel": 6.941822827829222e-06, "abs": 3.6852823880328955e-06, "pass": false}
- {"name": "A.P32.5/+25.0.share_total.t3[1]", "main": 0.5834343030174403, "checker": 0.5834306177350522, "rel": 6.3165336165068336e-06, "abs": 3.6852823880328955e-06, "pass": false}
- {"name": "A.P32.5/-25.0.share_total.t3[0]", "main": 0.5509136492365515, "checker": 0.5509173345189395, "rel": 6.689356382751834e-06, "abs": 3.6852823880328955e-06, "pass": false}
- {"name": "A.P32.5/-25.0.share_total.t3[1]", "main": 0.6034705592612489, "checker": 0.6034668739788609, "rel": 6.1068138809361485e-06, "abs": 3.6852823880328955e-06, "pass": false}
- {"name": "A.P32.5/-12.5.share_total.t3[0]", "main": 0.5039265412376294, "checker": 0.5039302265200174, "rel": 7.313080649045978e-06, "abs": 3.6852823880328955e-06, "pass": false}
- {"name": "A.P32.5/-12.5.share_total.t3[1]", "main": 0.5564834512623268, "checker": 0.5564797659799388, "rel": 6.622447405530574e-06, "abs": 3.6852823880328955e-06, "pass": false}
- {"name": "C.V7.n.warm", "main": 409511.0, "checker": 400444.0, "rel": 0.022141041388387614, "abs": 9067.0, "pass": false}
- {"name": "C.V7.n.cold", "main": 8234.0, "checker": 8232.0, "rel": 0.00024289531212047608, "abs": 2.0, "pass": false}

## Interval ends beyond three standard deviations

- {"name": "A.reg.bootstrap_fixed_geslin.P32.5/-25.0.dL_Ah[hi]", "main": -6319.44911479762, "checker": -6308.890384097321, "diff": 10.558730700298838, "main_path": "registered/bootstrap_floors/Geslin/q/dL_Ah|P32.5/-25.0/ci95/1", "checker_path": "partA/forms/reg/bootstrap_fixed_geslin/Pm25/dL_Ah/ci95/1", "main_mc_sd": 1.8744148496319486, "checker_mc_sd": 2.886366986556482, "sd_source": "20 batches each", "diff_in_sd": 3.067979933511621, "pass": false}
- {"name": "A.reg.bootstrap_fixed_geslin.P32.5/-25.0.dL_Ah_extended[hi]", "main": -6319.44911479762, "checker": -6308.890384097321, "diff": 10.558730700298838, "main_path": "registered/bootstrap_floors/Geslin/q/dL_Ah_extended|P32.5/-25.0/ci95/1", "checker_path": "partA/forms/reg/bootstrap_fixed_geslin/Pm25/dL_Ah_extrapolated_beyond_2000/ci95/1", "main_mc_sd": 1.8744148496319486, "checker_mc_sd": 2.886366986556482, "sd_source": "20 batches each", "diff_in_sd": 3.067979933511621, "pass": false}
- {"name": "A.rate.bootstrap_chi2.s1[lo]", "main": 0.45502304414783606, "checker": 0.2230762187459738, "diff": 0.23194682540186226, "main_path": "rate_form/bootstrap/q/s1/ci95/0", "checker_path": "partA/forms/rate/bootstrap_chi2/s1_pct_per_K/ci95/0", "main_mc_sd": 0.04853574931221614, "checker_mc_sd": 0.046701713837726304, "sd_source": "20 batches each", "diff_in_sd": 3.4436190185884756, "pass": false}
- {"name": "A.rate.bootstrap_chi2.s_pf[hi]", "main": 6.8779965606591595, "checker": 6.958470989321929, "diff": 0.08047442866276988, "main_path": "rate_form/bootstrap/q/s_pf/ci95/1", "checker_path": "partA/forms/rate/bootstrap_chi2/spf_pct_per_K/ci95/1", "main_mc_sd": 0.014867138036903768, "checker_mc_sd": 0.01666445593343761, "sd_source": "20 batches each", "diff_in_sd": 3.603483959862541, "pass": false}
- {"name": "A.rate.bootstrap_chi2.tau[lo]", "main": -1.7194991401647899, "checker": -1.7396177473304824, "diff": 0.02011860716569247, "main_path": "rate_form/bootstrap/q/tau/ci95/0", "checker_path": "partA/forms/rate/bootstrap_chi2/tau/ci95/0", "main_mc_sd": 0.0037167845092260497, "checker_mc_sd": 0.004166113983359409, "sd_source": "20 batches each", "diff_in_sd": 3.6034839598624924, "pass": false}

V2, attempt 1: fails.
