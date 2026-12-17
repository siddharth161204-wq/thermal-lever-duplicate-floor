# Stage 8: the computation as registered, for the two codes

This file is part of D132. It fixes, before any cell temperature or branch current of a module test is opened, how
each number of Brief 38's Parts A, B and C and each verdict of `predictions_stage8.md` is computed from the dataset's
files, where D117 to D131 leave a step of the computation open. It changes none of those entries: where this file
and an entry differ, the entry holds and the difference is a fault of this file. "Stated here" marks what no entry
or source fixed.

Two codes follow it, written apart: the study's own (`src/stage8/`) and the independent recomputation
(`verification/stage8/independent/`). Each ends in one flat JSON file of results whose keys are named in section 9,
so that `verification/stage8/v_compare.py` can set them side by side by the classes of section 10.

## 1. The files read

1. The archive, read where it lies, every entry straight from the zip in memory; its size and SHA-256 are checked
   against `inputs/piombo2024/MANIFEST.md` before anything is read, and each entry's size and SHA-256 against
   `inputs/piombo2024/manifest_files.csv` as it is read. A mismatch stops the run.
2. The 54 processed module files, `3_Module_level_experiments/Processed_data/.../<label>.mat`: the table `Data`, all
   fifteen columns (D124 (2)), from the file's subsystem. The label is the file's name less `.mat`. The test's number
   (1 to 54) and its four cells by position are those of `inputs/piombo2024/table5_test_matrix.csv`, matched on
   module, chemistry, ageing, resistance and ambient as the label names them (D123: the files' own names agree with
   the table in all 54).
3. The single-cell files `OCVDis_<cell>.mat` of the 39 cells (any folder of `1_Single_cell_characterisation`):
   `TimeData`, `CurrentData` and `OCV`, read with `scipy.io.loadmat` from the bytes.
4. Beside, for the check of the currents (D126 (7), D131 detail 8): the 54 raw files, sheet `Data`, the columns
   `Test_Time(s)` and `Aux_Voltage(V)_1` to `_5`.
5. In the workspace, records of this study: `results/stage8_a0_ambient_calibration/calibration.csv` (each Hall
   sensor's two straight lines and their residuals' root mean square), `results/stage7_partC_levers.csv` (the forty
   levers), `inputs/floor.json` through Stage 5's `s5_inputs.noise()` (the Geslin floor), `results/posthoc.json`
   (C = 54.65 J/K), Stage 1's outer area `thermal_lever.A_OUTER`, Stage 1's `resolved_cell_steady.SteadyCell`
   (called unchanged), Stage 4's `experiment.n_required`, and Stage 7's `s7_partC.draws`, `noise_from` and `gap`
   (called unchanged, so that both codes draw the same numbers from the same seeds).

Nothing else of the dataset is read. Nothing of it is written outside the run's output folder, and the output holds
derived numbers only (section 8).

## 2. Rows, steps and means

- The rows are taken in the file's order. Test time must be non-decreasing; a decrease stops the run.
- Step k (k = 1 to 8) is the set of rows with `Cycle_Index` 1 and `Step_Index` k; each must be one unbroken run of
  rows, and every row of the table must belong to one of them (D126 (3)). Otherwise the run stops.
- The mean of a quantity x over a set of consecutive rows is time-weighted: the trapezoidal integral of x over the
  rows' test times divided by the last time less the first (stated here). A set of fewer than two rows, or of zero
  length in time, stops the run.
- "The last ten minutes" of step k: its rows with t >= t_end(k) - 600 s, t_end(k) the time of its last row. "The ten
  minutes before": its rows with t_end(k) - 1200 <= t <= t_end(k) - 600 (stated here).
- The discharge is step 5. The cycle is every row from the first of step 2 to the last of step 8. The third rest is
  step 6.

## 3. Temperatures (D118 (1) to (6), (11))

Cell i (i = 1 to 4, its position) reads T_i = `TemperatureC_Cell_i`; the ambient T_a = `Ambient_TemperatureC`.

1. Rest readings R_i and R_a: means over the first rest's last ten minutes.
2. Resolution step: for each of the five channels, the smallest difference larger than 1e-9 K between two distinct
   values it reads over step 1 (stated here); the step is the largest of the five. Tolerance tol = 0.05 K, or the
   step where the step is larger.
3. Fitted change of cell i: the slope of the ordinary least-squares line of T_i on test time over the first rest's
   last ten minutes (rows unweighted), times 600 s.
4. Settled for the rises: |fitted change| <= tol + 1e-9 for all four cells, and |mean of T_a over the last ten
   minutes - mean over the ten before| <= tol + 1e-9. Settled for the spread: (largest fitted change - smallest)
   <= tol + 1e-9. Each is a flag; "flagged" means not settled.
5. Scatter at rest of cell i: the population standard deviation (rows unweighted) of T_i - T_a over the first rest's
   last ten minutes.
6. Rise theta_i = (T_i - T_a) - (R_i - R_a), row by row. S = max_i theta_i - min_i theta_i; U = max_i T_i - min_i
   T_i. S_max and U_max: their largest values over the discharge's rows; S_mean and U_mean: their means over the
   discharge.
7. Each cell's mean rise over the cycle (the "cycle-mean rise", c_i) and over the discharge (d_i).
8. Rest floor F: the mean of S over the third rest's last ten minutes.
9. The analysis paper's measure (D118 (11)), four numbers, each the mean over the discharge of: sqrt(sum_i theta_i^2
   / 3) (as printed, on the rises); sqrt(sum_i (theta_i - mean theta)^2 / 3) (as drawn, on the rises); and the same
   two on the uncorrected rises T_i - T_a (stated here: the rises are named, the correction is not).
10. Warmest: the cell with the largest c_i. A tie for the largest (equal to 1e-12 K) counts as no cell (D131).

## 4. Currents (D118 (7), (8); D130)

1. Signs (stated here): the files' module current `CurrentA` is negative in discharge (D126 (3)); I_m = -CurrentA
   and I_i = -`CurrentA_Cell_i`, positive in discharge as D118 writes them.
2. Zero of channel i: the mean of I_i over the first rest's last ten minutes. I'_i = I_i - zero_i.
3. Over the discharge's rows, unweighted: k = sum(I_m * sum_i I'_i) / sum((sum_i I'_i)^2); the residual root mean
   square r = sqrt(mean((k sum_i I'_i - I_m)^2)); the closure before zeroing sqrt(mean((sum_i I_i - I_m)^2)) and
   after sqrt(mean((sum_i I'_i - I_m)^2)).
4. Tolerances: registered, 3 sqrt(sum of the module's four sensors' rms_A^2) from `calibration.csv` (sensors 1 to 4
   module 1, 5 to 8 module 2, D126 (7)); beside, 1 % of |the mean of I_m over the discharge|. Flagged under a
   tolerance: r > tolerance.
5. Unusable currents (D118 (7)): any channel flat (its population standard deviation of the file's values over the
   discharge is no larger than over the first rest's last ten minutes) or saturated (a tenth or more of the
   discharge's rows equal the channel's largest or smallest value over the whole table). Such a test has no shares,
   no heats and no settling time; it stays in every temperature result.
6. Throughput of cell i: the trapezoidal integral over the discharge of k I'_i, over 3600, in Ah; share = throughput
   over the sum of the four. In a test flagged under a tolerance, the shares under that tolerance come from
   c_i = I'_i I_m / sum_j I'_j, integrated the same way. Shares are given under both tolerances.
7. Spread of the shares: largest share less smallest. Largest carrier: the cell with the largest share (ties as in
   3.10).
8. Post hoc (D118 (10), last sentence): for each cell, the time after the discharge's last row at which |I'_i| falls
   below a tenth of the mean of |I'_i| over the discharge and stays below it for every later row of step 6; none if
   it never does.

## 5. Heats (D118 (9))

Only in tests whose currents are usable and not flagged under the registered tolerance (D131 detail 3). I_i means k
I'_i in this section.

1. The cell's curve: from its `OCVDis` file, the rows with |CurrentData| > 0.5 times the median of |CurrentData|
   (the C/20 discharge; stated here); Q = the trapezoidal integral of |CurrentData| over `TimeData` from the first
   such row, in Ah; U = `OCV`. Rows whose Q does not exceed the previous row's are dropped (stated here).
2. Start: V_rest = the mean of `VoltageV` over the second rest's (step 4's) last ten minutes. Q0 = 0 if V_rest >= U at
   Q = 0; Q_end if V_rest is below every U; otherwise the Q at which the straight line between the first row with
   U <= V_rest and the row before it equals V_rest. Beside: Q0 = 0 for every cell ("full").
3. z_i(t) = Q0 + the trapezoidal integral of I_i from the discharge's first row, over 3600. U_i(t) = U at z_i by
   linear interpolation, held at the curve's end values outside it (numpy.interp); the rows held are counted.
4. The ladder: with R = 0.0054, 1.05 or 3.02 mOhm for the tests at 0, 1 or 3 mOhm and R_c = 1.21 mOhm, J_k = I_k +
   ... + I_4, W_k = V_m + 2 R (J_1 + ... + J_k), V_k = W_k + R_c I_k, V_m = `VoltageV`.
5. E_i = the trapezoidal integral over the discharge of I_i (U_i - V_i), in kJ. Beside: with V_i = V_m; with the
   contact's dissipation added (E_i + the integral of R_c I_i^2); with Q0 = 0. The mean heat over the discharge
   q_i = E_i / (t_end(5) - t_start(5)), in W.
6. Largest heat: the cell with the largest E_i (ties as in 3.10).

## 6. Cooling (D118 (10), D129)

1. t_e = the discharge's last row's time. Registered window: the rows of step 6 with t >= t_e + 1200 s; beside, t >=
   t_e + 600 s. t_w = the window's first row's time.
2. The fit: theta_i = A exp(-(t - t_w) / tau), A and tau by least squares on the rise (rows unweighted), the global
   minimum over tau in [1 s, 1e7 s] of the sum of squares with A at its least-squares value for that tau, tau found
   to a relative precision of 1e-12 (stated here). Beside: the same with a free end value c, theta_i = A exp(-(t -
   t_w) / tau) + c, A and c at their least-squares values for each tau.
3. A time constant is reported only if A > 0 and the minimum lies strictly inside [1 s, 1e7 s] (more than 1e-6
   relative from either end); otherwise the cell has none (P9 counts it).
4. Its 95 % interval: tau +/- t(0.975, n - p) sqrt(s^2 [(J^T J)^-1]_tau,tau), J the Jacobian of the model in its p
   parameters at the minimum, s^2 = the sum of squares over n - p.
5. h_i = C / (tau_i A_outer), C = 54.65 J/K (`results/posthoc.json`), A_outer Stage 1's, for the LG M50T cells only
   (the P-numbered cells and Y1). Two of the three fits disagree when their taus differ by more than the sum of their
   half-widths; the cell's flag says whether any pair does.

## 7. The analyses (workspace)

1. Table (Part A item 1): every number of sections 3 to 6 by test and cell.
2. The factorial (D120): for a response y (S_mean registered; S_max beside), the model with the mean, the four
   factors' main effects and their six two-factor interactions, fitted by least squares on the tests in the set; the
   residual's degrees of freedom are the tests less the model's rank (28 for all 54). The factors: ambient (10, 25,
   40), resistance (0, 1, 3), chemistry (NMC, NCA, Mixed), ageing (aged, unaged; test 32 aged registered, unaged
   beside). A level's mean is the model's prediction averaged evenly over every combination of the other factors'
   levels. Effects: 40 less 10 °C (25 less 10 beside), 3 less 0 mOhm (1 less 0 beside), NCA less NMC and Mixed less
   NMC, aged less unaged; each with its standard error from the fit and the interval estimate +/- t(0.975, df) se.
   Sets: all 54 (registered) and, beside, the tests settled for the spread.
3. Whose heat (Part A item 3): within each test with heats, Spearman's rank correlation of (c_1..c_4) with
   (E_1..E_4), ties given their mean rank; none if either has no spread. Over those tests: c = b E + position
   (positions 2 to 4 against 1) + test (each test its own level), ordinary least squares, b in K per kJ with its 95 %
   interval; and the same with the sum of the neighbours' heats (positions i - 1 and i + 1 within the row) beside the
   cell's own (b_own, b_neighbours).
4. The currents (Part A item 4): the spread of the shares, its mean over the tests at each resistance, at each
   ambient and at each of the nine pairs; under both tolerances.
5. Part B (LG M50T tests, the 18 NMC tests): for each cell with h_i and q_i, `SteadyCell(1.0).solve(q_i, h_i,
   T_amb = mean of T_a over the discharge + 273.15)` and its field: the hottest less the coolest node (D_in), and the
   volume mean less the mean of the outer surface's nodes at mid-height (m_i), as `src/stage8/a0_working.py` takes
   them. Ratio 1 = mean_i D_in,i / S_mean; ratio 2 = range_i (d_i + m_i) / range_i d_i; for a test only when all four
   cells have them. Beside: the same at the other two fits' h where a cell's fits disagree. Item 4: `solve(0.666175,
   h, 298.15)` at h = the median of P9 and, beside, the median over the NMC tests at 25 °C, set against Stage 7's
   0.5240066615301657 K (`results/stage7_partB.json`, registered.dT_cell_K).
6. Part C (D107 (2), (3); D131 (5) to (7)): for test t (its Table 5 number), offsets o_i = c_i - mean c; v_T = their
   population variance. Levers: j = 0 to 39 of `stage7_partC_levers.csv`. The warm band is j = 5, 7, ..., 27 and 32
   (used at 25 and 40 °C), the cold band j = 6, 8, ..., 28 and 29, 31, 33 (at 10 °C), D57; the others, j = 0 to 4,
   30 and 34 to 39, are reported at every ambient. Band medians j = 5 (warm) and 12 (cold). For each test and each
   lever of its band and each of the twelve others: the analytic share s^2 v_T / (s^2 v_T + sd_e^2 / 2), sd_e =
   0.04454298465298393; the gap from `draws([20261217, 10000 + 100 t + j], 100000)`, e = `noise_from(Z, S, "Geslin",
   floors)`, G0 = gap(e), G1 = gap(-(s / 100) o + e): their medians, means and 95th percentiles, the differences
   in points (times 100), and the simulated share (s/100)^2 v_T / mean((-(s/100) o + e)^2). For each lever of the
   band: the pairs from `draws([20261217, 20000 + 100 t + j], 1000000)`, delta = mean(G1 - G0), sd = sqrt(var(G1) +
   var(G0)) (ddof 1), n = `n_required(delta, sd)`, modules 2 n.
7. The scorecard: P1 to P11 by D131, on c_i for "warmest"; d_i beside. Every verdict on the registered set; beside,
   the same rule on the tests settled (for the rises, or the spread for P1 to P4), with test 32 unaged (P7), and
   under the 1 % tolerance (P5, P8, P10). P11 (c): n none (delta <= 0) counts as more than 1,000 pairs (stated
   here). The ends of "between" in P9 and P10 count as between (stated here). Chance counts: the smallest count k
   with P(X >= k) < 0.05 for X binomial(N, 1/4), N the tests in the rule.

## 8. What the laptop step writes (each code into its own folder)

Derived numbers only, as text: one row a test, one row a cell a test, the raw check, and (the study's code only) the
figure's three series: the mean of each theta_i and of S over consecutive 60-second bins of test time from the
cycle's first row, for `M1_NMC_Unaged_R0_T10`, `_T25` and `_T40`. No column of the dataset is copied whole. The
check of the currents (D131 detail 8): for each test, cell i and raw channel j (1 to 4) and each form of the
conversion (sensor 4 (module - 1) + i; the line on the output, and on the output over channel 5), the root mean
square of the converted current less `CurrentA_Cell_i`, row by row, with the converted current's sign taken both ways;
reported as found, scoring nothing. The processed and raw rows must be as many and their test times equal to 1e-6 s;
otherwise the check of that test reports the mismatch and stops nothing.

## 9. The keys of the results file

Flat JSON; a value is a number, a string, a boolean or null. `L` is the test's label, `i` a position 1 to 4.

- `t/L/number`, `t/L/flag/settled_rises`, `t/L/flag/settled_spread`, `t/L/tol_K`, `t/L/resolution_step_K`,
  `t/L/ambient_change_K`, `t/L/S_mean_K`, `t/L/S_max_K`, `t/L/U_mean_K`, `t/L/U_max_K`, `t/L/F_K`,
  `t/L/eq7_printed_K`, `t/L/eq7_drawn_K`, `t/L/eq7_printed_uncorrected_K`, `t/L/eq7_drawn_uncorrected_K`,
  `t/L/warmest` (1 to 4 or null).
- `t/L/currents/usable`, `t/L/currents/k`, `t/L/currents/residual_rms_A`, `t/L/currents/closure_before_A`,
  `t/L/currents/closure_after_A`, `t/L/currents/tol_registered_A`, `t/L/currents/tol_1pct_A`,
  `t/L/currents/flag_registered`, `t/L/currents/flag_1pct`, `t/L/currents/share_spread_registered`,
  `t/L/currents/share_spread_1pct`, `t/L/currents/largest_carrier_registered`, `t/L/currents/largest_carrier_1pct`.
- `t/L/V_rest_V`, `t/L/largest_heat`, `t/L/rank_rise_heat`.
- `t/L/c/i/` + `rest_C`, `fitted_change_K`, `scatter_K`, `cycle_mean_rise_K`, `discharge_mean_rise_K`, `zero_A`,
  `throughput_Ah`, `share_registered`, `share_1pct`, `Q0_Ah`, `heat_kJ`, `heat_Vm_kJ`, `heat_contact_kJ`,
  `heat_full_kJ`, `heat_W`, `held_rows`, `tau_s`, `tau_lo_s`, `tau_hi_s`, `tau_free_s`, `tau_600_s`, `h_W_m2K`,
  `fits_disagree`, `settle_s`, and for Part B `inside_dT_K`, `mean_less_tc_K`.
- `t/L/partB/ratio1`, `t/L/partB/ratio2`.
- `t/L/partC/v_T_K2`, and for each lever j: `t/L/partC/j/share_analytic`, `share_simulated`,
  `median_gap_without`, `median_gap_with`, `median_gap_diff_points`, `mean_gap_diff_points`, `p95_gap_diff_points`,
  and for the band's levers `delta`, `sd_pair`, `pairs_needed`.
- `A/effect/<response>/<reading>/<set>/<effect>/` + `estimate`, `se`, `lo`, `hi`, `df`, where response is S_mean or
  S_max, reading `test32_aged` or `test32_unaged`, set `all` or `settled`, effect `T40_10`, `T25_10`, `R3_0`, `R1_0`,
  `NCA_NMC`, `Mixed_NMC`, `aged_unaged`.
- `A/level_mean/S_mean/T<10|25|40>` and `A/level_mean/S_mean/R<0|1|3>` (plain means over the 18 tests, as P2 and P3
  score them).
- `A/whose_heat/` + `tests`, `median_rank`, `b_own`, `b_own_lo`, `b_own_hi`, `b2_own`, `b2_neighbours`,
  `b2_own_lo`, `b2_own_hi`, `b2_neighbours_lo`, `b2_neighbours_hi`.
- `A/share_spread/<tolerance>/R<r>`, `/T<T>`, `/R<r>_T<T>`.
- `B/median_h_P9`, `B/h_P9_cells`, `B/h_P9_none`, `B/check_h_median/dT_K`, `B/check_h_25C/dT_K`,
  `B/median_ratio1`, `B/median_ratio2`.
- `P/<n>/<part>/` + `count`, `of`, `chance`, `value`, `verdict` (`holds` or `fails`), and `P/<n>/verdict` for each
  of P1 to P11; the variants beside under `Pbeside/<variant>/<n>/...`.

A code may write more keys; only keys both write are compared, and a key one writes and the other does not is listed.

## 10. What the two codes compare, and how (D112)

1. Exact, to 1e-9 relative (or 1e-12 absolute where the value is zero), and equal where not numbers: every number of
   sections 3, 4 and 5 and section 6's flags; section 7.2 to 7.4; every count, flag, cell, chance count and verdict.
2. Fitted: the time constants and their intervals and the loss coefficients (6.2 to 6.5), to 1e-6 relative, since
   two codes minimise the same sum of squares by different routes.
3. Finite elements: Part B's numbers (7.5), to 1e-6 relative; the same solver is called by both, and a rerun of it
   repeats only to about 1e-12 (D132).
4. Analytic in Part C: the shares (analytic), v_T, to 1e-9 relative.
5. Simulated in Part C: every number from the draws. Both codes call Stage 7's `draws` with the seeds above, so the
   same draws are expected and the numbers are compared to 1e-9 relative first; where they are not equal, each code
   is run 20 more times with new seeds (`[20261217, 90000 + 1000 r + j, t]` for the gap and `[20261217, 190000 + 1000 r + j, t]` for the pairs, r = 1 to 20), and the
   two are judged to agree when they differ by no more than three times the standard deviation of the difference
   estimated from those runs (the root of the sum of the two codes' variances over their runs). Pairs needed are
   simulated numbers and are judged so (D112's lesson); the verdict of P11 (c) is exact.
6. A failure of any comparison is a strike on V2. Two strikes: stop and report what happened, verbatim.
