# Stage 9: the computation as registered, for the two codes

Part of D160. It fixes how each number of Brief 42's Parts A, B and C and each verdict of `predictions_stage9.md` is computed, where D150 to D159 leave a step open, before any new cell temperature is opened. Where this file and an entry differ, the entry holds and the difference is a fault of this file. Two codes follow it, written apart: the study's (`src/stage9/`) and the independent recomputation (`verification/stage9/independent/`). Each ends in one flat JSON file with section 7's keys, compared by section 8.

## 1. The files read

1. The archive, read where it lies: its size and SHA-256 against the first line of `inputs/piombo2024/manifest_files.csv` before anything else is read, and each processed module file's size and SHA-256 against its row as it is read. A mismatch stops the run with a line starting `STOP:`, exit code 3 and nothing written. The 54 files `3_Module_level_experiments/Processed_data/.../<label>.mat`, table `Data`, fifteen columns, as Stage 8's SPEC 1.2. Nothing else of the archive is read.
2. With it on the laptop: `table5_test_matrix.csv` and `calibration.csv` (column `rms_A` by sensor; sensors 1 to 4 module 1, 5 to 8 module 2).
3. In the workspace: `results/stage8_laptop/main/cells.csv` (the check of 2.7), `results/stage7_partC_levers.csv`, `results/stage9_floor.json` (`band/sd_e_lo`, `band/sd_e_hi`), Stage 5's `s5_inputs.noise()`, Stage 4's `experiment.n_required`, Stage 7's `s7_partC.draws` and `gap`, called unchanged. `results/stage8_laptop/main/figure_series.csv` is read by neither code.

## 2. The laptop part

1. Steps, time-weighted means, rest readings R_i and R_a, the rise theta_i, the scatter s_i, the rest floor F, the two settled flags, the channels' zeros, `usable` and the two current flags: Stage 8's SPEC sections 2, 3 (1 to 6, 8) and 4 (1 to 5), with its section 11's readings.
2. The windows as runs of whole steps, a run being every row from its first step's first to its last step's last: cycle (2-8); discharge (5-5); charge_after (7-8); charges (2-3, 7-8); loaded (2-3, 5-5, 7-8); repeated (5-8).
3. The mean of x over a window: the sum over its runs of the trapezoidal integral of x over test time, over the sum of the runs' lengths (last time less first). The window's length is that sum; its effective length is the same.
4. throughput_own: over the run 2-8, the trapezoidal integral of the product w x over that of w, w = |I'_i|, I'_i the cell's current zeroed on the first rest (no factor k). Effective length: (integral of w)^2 / (integral of w^2). Rest part of the weight: the integrals of w over steps 4 and 6, each within its own rows, over the integral over the run. Null in a test whose currents are not usable. throughput_module: the same with w = |`CurrentA`|.
5. For every cell and window: the mean of theta_i (corrected) and of T_i - T_a (uncorrected).
6. Written, derived numbers only, and only after all 54 files have been read.
7. In the workspace, each cell's corrected mean over the cycle and the discharge must equal Stage 8's `cycle_mean_rise_K` and `discharge_mean_rise_K` within 1e-9 K; otherwise the run stops.

## 3. Offsets and resolution (D151 (8), D152)

1. Where a test is flagged under the registered tolerance or its currents are not usable, throughput_own takes throughput_module's values (`source` says `module`, else `own`).
2. x_i the four means of a window and correction; offsets o_i = x_i - mean x; v_T their population variance; sd its root. Warmest: the position of the largest x_i, null if another is within 1e-12 K.
3. u^2 = (F / d2)^2 + mean over i of s_i^2 (60 / 600 + 60 / T_i), T_i the cell's effective length in s, d2 = 2.0587507460; uncorrected, plus the sample variance (divisor 3) of the four R_i.
4. q = sqrt(7.814727903251179 / 4). sd_lo = max(0, sd - q u), sd_hi = sd + q u; v_lo, v_hi their squares; resolved = sd_lo > 0; v_less_noise = max(0, v_T - 0.75 u^2).

## 4. Shares, gaps, pairs (D154, D156)

1. Levers and bands: Stage 8's SPEC 7.6; band medians j = 5 (25 and 40 °C) and 12 (10 °C); the pack lever j = 3. Floors: point, lo, hi, KIT; sd_e = 0.04454298465298393, `band/sd_e_lo`, `band/sd_e_hi`, 0.10412996462328801; mu and sigma of point and KIT from `noise()`; lo and hi keep point's sigma, mu = mu_point + ln(sd_e / sd_e_point).
2. Share = (s/100)^2 v / ((s/100)^2 v + sd_e^2 / 2): for every test, window and correction, at every lever of the ambient's band and the pack lever, at every floor, v = v_T; and at v_lo and v_hi for the median and the pack lever at the point floor.
3. Gap and pairs, for the median and the pack lever: the nine registered modules, all windows, corrected at the four floors and uncorrected at the point; the other 45 tests, all windows, corrected at the point. Z, S = draws(seed, n); e = S exp(mu + sigma Z) / sqrt 2; x = -(s/100) o + e; G0 = gap(e), G1 = gap(x). With n = 100,000 and the gap's seed: `share_simulated` = (s/100)^2 v_T / mean(x^2), `median_gap_without`, `median_gap_with`, `median_gap_diff_points` = 100 (median G1 - median G0). With n = 1,000,000 and the pairs' seed: delta = mean(G1 - G0), sd_pair = sqrt(var G1 + var G0) (divisor n - 1), `pairs_needed` = n_required(delta, sd_pair), null if delta <= 0.
4. Standard errors: of share_simulated, share_simulated / mean(x^2) times the standard deviation (divisor n - 1) over modules of the module's mean of x^2, over sqrt n; of the median gap's difference, the standard deviation (divisor 49) of the 50 differences of medians over the modules b, b + 50, b + 100, ..., over sqrt 50, times 100; of delta, the standard deviation of G1 - G0 (divisor n - 1) over sqrt n; of the pairs, 2 n_pairs se(delta) / delta.
5. Seeds (D156 (7)): [20261222, kind, window, correction, floor, test number, j]; kind 1 gap, 2 pairs; window 0 cycle, 1 discharge, 2 charge_after, 3 charges, 4 loaded, 5 repeated, 6 throughput_own, 7 throughput_module; correction 0 corrected, 1 not; floor 0 point, 1 lo, 2 hi, 3 KIT.
6. Clauses of Stage 8's prediction 11: share < 0.05; median_gap_diff_points < 1; pairs_needed null or > 1000.

## 5. The within-module design (D156 (3))

1. nc(N) = |s|/100 sqrt(4 N v_T) / (sd_e / sqrt 2), 3N - 1 degrees of freedom, two-sided 5 %, both tails counted; N the smallest integer from 1 whose power is at least 0.80; null if v_T = 0. For every case of 4.3, with the power at N.
2. The check, for the nine modules, all windows, corrected, point floor, median and pack lever: 10,000 experiments of N modules, noise as in 4.3, the slope with a constant for each module fitted in each, and the share of experiments whose |t| exceeds the critical value. Each code draws in its own way from seeds that begin [20261222, 3, window, 0, 0, test number, j]. Not run, and null, where N > 20,000: there each estimate rests on more than 80,000 cells' noise and the formula stands alone.
3. modules_ratio = 2 pairs_needed / N, null where either is.

## 6. The scorecard

D159's rules, on the corrected values, `throughput_own` with 3.1. "Nine" are the nine registered modules of D131. Counts of the 54 are over all tests.
1. P1: `a_nine`, `a_54`, `b_nine`, `b_54` (count): v_cycle < v < v_discharge, strictly.
2. P2: `a` (value: the median of v_charge_after / v_discharge; median of an even count is the mean of the middle two); `b` (count of tests whose two warmest cells are the same and not null).
3. P3: `a` (value: the median of v_throughput_own / v_cycle); `b` (count of the nine with v_throughput_own > v_cycle).
4. P4: `a/<window>` (count of the nine with share < 0.05) for all seven scored windows; `b/<window>` (count with all three clauses) for the same; the verdict uses the windows D159 names.
5. P5: `<window>` (count of the nine resolved) for the seven windows.
6. P6: `<floor>/<window>` (count below 5 % at the median lever) for the four floors and seven windows; verdicts `a`, `b`, `c`. In (c) the windows are the seven less the discharge.
7. P7: `<window>` (value: the largest share of the nine at the pack lever; `module` its label) for the seven windows.
8. P8: `a/<label>/<window>` (value: the simulated power) for M1_NMC_Unaged_R3_T10 and M2_NMC_Unaged_R1_T25 over the cycle and M1_NMC_Unaged_R3_T10 and M2_NMC_Unaged_R1_T40 over the discharge; `b/N` (value: N of M1_NMC_Unaged_R3_T10, repeated); `b/smallest_ratio` (value: the smallest modules_ratio of the nine, repeated, nulls left out; a null counts as at least 50).
9. P9: `widest` (value, `module`, `window`), `widest_unseen` (over the windows other than cycle and discharge), `narrowest` (value, `module`, `window`); shares at the median lever over the nine and the seven windows. Clause (a) holds if the widest is the discharge's of M1_NMC_Unaged_R3_T10 and the largest unseen lies in [0.03, 0.12]; (b) if the narrowest is below 0.0002 and its module is M2_NMC_Unaged_R1_T25 or one at 40 °C.
10. "Between" counts its ends (D159 (5)) except in P1. Each prediction has `P/<n>/verdict` and each clause `P/<n>/<clause>/verdict`: `holds`, `fails` or null.
11. Variants, `Pbeside/<variant>/<n>/...`, for P1 to P7 and P9, all with the same rules: `uncorrected` (the uncorrected means throughout; the clauses of P4 (b) from the uncorrected simulations; P6 from the analytic shares), `module_weight` (throughput_module in place of throughput_own). `settled`: the same counts, values and `of` over the tests settled for the rises only, without verdicts, P4 (b) included.

## 7. The keys

`L` the label, `W` one of the eight windows, `C` `cor` or `unc`, `F` a floor, `j` a lever.
- `t/L/F_K`, `t/L/settled_rises`, `t/L/flag_registered`, `t/L/usable`; `t/L/c/i/scatter_K`, `t/L/c/i/rest_C`.
- `t/L/W/length_s`; `t/L/throughput_own/source`; `t/L/W/c/i/effective_s`, `t/L/W/c/i/rest_part` (the two weighted windows).
- `t/L/W/C/` + `rise_i` (i = 1 to 4), `offset_i`, `sd_K`, `v_T_K2`, `u_K`, `v_lo_K2`, `v_hi_K2`, `resolved`, `v_less_noise_K2`, `warmest`; `share/F/j`; `share_lo/j`, `share_hi/j`.
- `t/L/W/C/sim/F/j/` + `share_simulated`, `share_simulated_mcse`, `median_gap_without`, `median_gap_with`, `median_gap_diff_points`, `median_gap_diff_points_mcse`, `delta`, `delta_mcse`, `sd_pair`, `pairs_needed`, `pairs_needed_mcse`, `clause_share`, `clause_gap`, `clause_pairs`.
- `t/L/W/C/within/F/j/` + `N`, `power_formula`, `modules_ratio`, `power_simulated` (only the cases of 5.2).
- `P/...` and `Pbeside/...` as section 6 names them.

## 8. What the two codes compare, and how

1. Exact: flags, sources, warmest cells, `resolved`, clauses, counts, labels, windows and verdicts, equal; temperatures and lengths within 1e-9 (absolute) or 1e-9 relative; every other number that is computed and not simulated (v_T and what follows from it, u, shares, power_formula) within 1e-8 relative or 1e-12 absolute.
2. Whole numbers found by a search, `N` and `pairs_needed`: within 1 or 1e-6 relative, whichever is larger, since a last digit can move a search by one. `modules_ratio` and `pairs_needed_mcse`: 1e-3 relative.
3. Simulated from the same draws (4.3, 4.4): both codes call Stage 7's `draws` with 4.5's seeds, so 1e-8 relative or 1e-12 absolute. Where one is not, each code is run 20 more times with r = 1 to 20 appended to the seed, and the two agree if they differ by no more than three times the root of the sum of the two codes' variances over those runs.
4. Simulated from each code's own draws: `power_simulated` only. The spread of repeated runs is that of a count of 10,000, sqrt(p (1 - p) / 10,000) for each code. The two agree when they differ by no more than 4.5 times the root of the sum of the two variances. The limit is 4.5 and not 3 because about 140 powers are compared: at 3 one would differ by chance about once in three comparisons of the whole file, at 4.5 about once in a thousand.
5. Verdicts of P8 (a) are compared as verdicts; if they differ and 4 finds the powers in agreement, the difference is reported as a power at the edge of its rule and is not a strike.
6. A chance count, should either code write one: the smallest k from 0 to N whose binomial tail is below 5 %, null where none exists (D158 (3)). The key of D133 (5) is written by neither code.
7. A key only one code writes is listed and not compared. Any other failure is a strike. Two strikes stop the work and are reported verbatim.

## 9. Readings settled before either code is frozen

The independent recomputation, written from sections 1 to 8 alone, listed in its FLAGS.md the places that left a choice or read two ways. Each is settled here before either code is frozen. All but item 5 are the reading it had taken; neither code was brought to the other.

1. Endings of the scorecard's keys: `/count`, `/of`, `/value`, `/verdict`, and `/module`, `/window` in P7 and P9. `of` stands beside every count, beside the medians of P2 (a) and P3 (a) and beside each window of P7 (A1, A11).
2. In the variant `module_weight` keys and P9's `window` carry the window's true name, `throughput_module` (A2).
3. Verdict keys: each part of P1 (`a_nine`, `a_54`, `b_nine`, `b_54`) and its clauses `a`, `b`; P5's five windows that D159 names; P6 `a`, `b`, `c`; P7 `a` to `d`; P8 each case of (a), `a`, `b/N`, `b/smallest_ratio`, `b`; the clauses of the rest (A3).
4. Nulls: a failed part decides, else a part without a verdict leaves none (D159 (4)); this departs from Stage 8's SPEC 11.17 (A4). A null ratio of P8 (b) counts as at least 50; it is null only where no number of pairs suffices or v_T is exactly zero, and the nulls are counted (A5). A median with a test of zero denominator is null (A14).
5. Prediction 8 beside. The predictions file promises every prediction without the rest correction, without the unsettled tests and with the module's weight, and section 6.11 left out P8. The predictions file holds. The study's code writes `Pbeside/uncorrected/8` (its four powers simulated with correction index 1) and `Pbeside/settled/8` (without verdicts); under `module_weight` P8 is the registered one, since no window it names is weighted. The independent code does not write them; what they rest on, `within/` and `sim/` of the uncorrected means, is compared, and the four uncorrected powers are the study's alone, which is said where they are quoted (A7).
6. Where `N` or `pairs_needed` differs between the codes within 8.2, the numbers made from it (`modules_ratio`, `pairs_needed_mcse`, `power_formula`, `power_simulated`, `clause_pairs`) are listed and not compared (A6).
7. The interval of a share at another lever or floor than 4.2's follows from v_lo and v_hi, and the report's tables take it from there (A8).
8. P9 (a) is judged by the module and the window. In the registered set 2.7 fixes the value at 28.72 %; in the variant `uncorrected` the clause then speaks of the place and not of that number, and this is said (A9).
9. Under 3.1 throughput_own takes all of throughput_module's values, the effective length and the rest part included (A10).
10. `settled` has no verdict keys. By Stage 8's committed flags it holds 24 of the 54 tests and three of the nine modules, and not the one at 10 °C and 3 mOhm, on which predictions 4, 6, 7, 8 and 9 turn; this is said wherever the variant is quoted (A12, A13).
11. Keys that begin `meta/` are not compared (A15). A further last index of a seed is the replicate for kinds 1 and 2 and the part of a split run for kind 3 (A16). P8 (a)'s cases are the four modules and windows of 6.8, whatever N comes out, and the N is written beside (A17).
12. Section B of FLAGS.md stands as read there. A stop for a manifest mismatch exits with 3 in both codes; for the definitions' own stops the codes differ (3 and 2), and either is a stop.
