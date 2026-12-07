# Stage 7, the independent checker: readings, flags and changes

Written before any value of the real dataset was opened: every run of this code was on synthetic files made by
`synthetic_test.py`. Nothing in `DECISIONS.md` or `predictions_stage7.md` was changed. Where D99 to D110 allow more
than one reading, the most literal one is registered here; where a second reading is cheap, it is computed beside
under its own key, so that V2's comparison can see both. Keys are written as in the README's key list (`<held pack>`,
`<lever>` and so on).

## 1. Readings of D99 to D110

1. **J and the finiteness rule.** D102 (5) defines J as the last check at which all twelve losses are finite, which
   allows for a missing loss, but V1 (D108) stops on any non-finite value of `closs01C`. Whenever V1 passes, J = 16.
   J is computed as D102 (5) writes it (`partA.J`).

2. **Two interpolations of the throughput.** D102 (4) builds L_Ah on the check grid; D103 (2) bootstraps the Ah
   differences through A(i, n) interpolated linearly between whole cycles. The point value is D102 (4)'s (`L_Ah`);
   the whole-cycle value at the same L is beside (`L_Ah_wholecycle_at_L`, `dL_Ah_wholecycle_at_L_warm_minus_cool`).

3. **A drawn lifetime beyond cycle 2000.** D103 (2) does not say what A(i, n) is past the end of the test, which a
   bootstrap draw of L\* can reach. Registered: A is held at A(i, 2000) (numpy's `interp`), so the Ah difference
   saturates. Beside: A extended linearly at the mean rate of the last check interval
   (`dL_Ah_extrapolated_beyond_2000`). The draws beyond 2000 cycles are counted per pack (`draws_beyond_2000_cycles`).

4. **Stage 2's form for a within-pack lever.** D103 (3)'s se = sigma sqrt(1/2 + 1/2) / dT is the between-pack form
   (a mean of two cells each side). s1, s2 and s_b carry it as registered. s_p, s_w and s_pf carry the matching
   generalisation, se(s_p) = sigma sqrt 2 / dT_p, se(s_w) = sigma sqrt(2 / sum dT^2), se(s_pf) = sigma / 25, under
   `stage2_form.beside_within_pack_generalised`.

5. **Which sd_sh goes with which share.** D103 (5) builds sd_sh from the uniform packs' shares of total throughput.
   It is applied to all three shares of D102 (7) (`..._ci95_z196`, `..._ci95_t3`); each beside share also carries
   an interval from the uniform packs' shares of its own kind (`..._own_kind_sd_sh`).

6. **The power with sd(e)_u (D105 (5)).** Stage 5's simulation needs a shape, which only a floor's mean and 95th
   percentile give (D61). The calculations (the noncentral t with 2 and with 3 degrees of freedom, the normal test)
   are evaluated at sd(e)_u (`partA.power.uniform_pairs_<form>`); the simulation runs under the two floors only.

7. **V5's simulated value.** The checker uses its own seeds, so one run of 10,000 datasets cannot reproduce the
   study's single run. The registered value is the mean of 20 independent replicates of 10,000 datasets each;
   replicate 0 (the analogue of one run), all replicates, their standard deviation and the number of replicates
   inside the 15 % band are beside.

8. **"100,000 modules per lever and arrangement" (D107 (2)).** Independent draws for each lever, arrangement and
   noise model, each with its own recorded seed; inside a lever, with and without the thermal term use the same
   draws, as D107 (2) asks.

9. **The brackets (D107 (2)).** "Two cells at each end, and one at each end with two at the mean" is read with the
   registered end points: at 0.471 K, (-0.2355, -0.2355, +0.2355, +0.2355) and (-0.2355, 0, 0, +0.2355), v_T
   0.05546025 and 0.027730125 K^2 against the registered 0.03081125. The brackets carry the divergences, the gap
   distributions and the measures of D107 (4) beside. The pairs needed use the registered offsets only, since
   D107 (3) defines its two arrangements as the registered offsets over 0.471 and over 0.227 K.

10. **Stage 6's levers (D107 (1)).** "Within-set and between-policy levers ... registered, pooled and by dataset" is
    read as the six levers of the `registered` block of `results/stage6_paper_numbers.json`: s_w and s_b, pooled and
    for each of the two datasets. The band then holds 40 levers: Part A's 5, Stage 2's 24, Stage 3's 5 determinable
    registered-1C levers and these 6.

11. **The simulated thermal share (D107 (2)).** Registered: s^2 v_T / (s^2 v_T + mean(e^2)), the analytic formula
    with the cells' noise variance taken from the draws (mean(e^2) is unbiased for sd(e)^2 / 2), with a delta-method
    Monte Carlo standard deviation. Beside: s^2 v_T over the variance of ln L pooled over every cell of every module
    (`thermal_share_sim_pooled_var_form`, the same to first order), and over the mean within-module population
    variance (`thermal_share_sim_within_module_var_form`), which holds only three quarters of the noise variance in
    expectation and so exceeds the analytic share by about a third where the share is small (synthetic run, Part A's
    s1: 0.00935 against 0.00694 analytic and 0.00702 registered simulated).

12. **Range ends and thresholds (P1, P3, P5, P6).** Range ends count as inside. D109's thresholds are used at the
    precision of the archived files (+1.909739993894462 and -3.454761765373426 % per K, 8.717631863980334 %), which
    the scorer checks against the values it reads; they differ from the printed values only past the fourth decimal.

13. **P2's "shorter L" and P4's "reaches c first".** Both are scored on the scored form (ln L under the registered
    form, -ln lambda under the fallback): the warmer cell's value is the smaller. `warm_reaches_first_by_L_cycles` is
    beside.

14. **The fallback of D102 (5).** P4's L_Ah clause stays on L_Ah as D102 (4) defines it; the scorecard's note says
    so. Part A's five levers enter Part C's band from the scored form, so under the fallback they are the -ln lambda
    form's levers. The synthetic fallback case runs Part A and the scorecard; Part C under the fallback follows the
    same code path and was not run on its own.

15. **The pair difference under the fallback.** Computed as 2 |tanh(D / 2)|, D the difference of the two cells'
    scored values, which equals |L_B1 - L_B2| / mean(L_B1, L_B2) when the form is ln L.

16. **P7.** (a) The share is the analytic one of D107 (2); the simulated one is beside with its Monte Carlo standard
    deviation. A negative median increase satisfies "exceeds ... by less than one percentage point". (b) Read on the
    pairs n, not the 2n modules; when delta <= 0, `n_required` gives none, which counts as more than 1,000 pairs (no
    number of pairs detects the term), and the clause's rule text says so. (c) Read on measure (ii), its largest value
    over the band; measure (ii) cannot be negative with offsets symmetric about the module mean.

17. **L' of D104 (2).** The crossing of c' is searched from k = 2, and L' = 125 (k\*' - 1 + f') - 125, the cycles
    after the check at 125.

18. **The share up to the earlier crossing (D102 (7)).** A is interpolated between whole cycles at the crossing; the
    check-grid reading is beside (`..._checkgrid`).

19. **V1, read literally.** Stops (exit code 3, a short JSON with `V1_stop`): a file's size or SHA-256 against
    `inputs/naylor2024/MANIFEST.md`; `closs01C` not 17 by 3, or a non-finite value or mixed signs in a cell's column
    (columns 2 and 3), a zero counting as a sign of its own; `throughput_tot_cumsum` not 2000 by 4, or its columns 2
    and 3 non-finite or decreasing; `throughput_dch_cumsum` not N by 4; `Ah_Break` not 17 by 4, or not equal to the
    authors' construction to 1e-9 Ah in every pack and column (a NaN at the same place in both counts as equal, and
    such places are counted). Recorded, not stops: column 1 of `closs01C` (its values, the count of each sign, and
    whether it would pass the finiteness and one-sign rules); the row count of `throughput_dch_cumsum` against
    `structure.json`; whether the first row of `throughput_tot_cumsum` is non-negative.

20. **D102 (6), the logged temperatures.** Not computed: the set point is the temperature in every result here. The
    raw archive's plate temperatures would enter beside only, and this checker has no code for them.

21. **Seeds.** This checker's own generator and seeds (README), not the study's `default_rng([20261207, k])`, as the
    task requires. Its Monte Carlo numbers therefore differ from the study's by Monte Carlo error only, and each
    carries a Monte Carlo standard deviation for V2's three-standard-deviation rule: the bootstrap interval ends and
    the gap statistics from 20 equal batches, the simulated shares by the delta method, delta of the paired
    comparison from the standard error of the common-draw differences, V7's power from the binomial.

## 2. Numerical notes for the comparison

- The 12.5 K pack's dT is 38.8 - 26.3 = 12.499999999999996 in double precision; the levers use it as computed, and
  the power uses sum dT^2 = 1406.25 as D105 prints it. The difference is 3e-16 relative.
- The registered offsets are 0.471 x (-1/2, -1/6, 1/6, 1/2): 0.471 / 6 = 0.07849999999999999 in double precision,
  and v_T = 0.03081125 K^2.
- Measure (ii) lies between 4e-8 and 3e-4 as a fraction on the synthetic case (every arrangement). Written as a
  ratio of two means minus one it loses digits to cancellation: on the synthetic case the inherited ratio form
  differed from the present form by up to 4.0e-9 relative (a bracket arrangement; 5.2e-10 at the registered
  offsets). The present form, (E1 - E2) / (1 + E2) with
  Ek = mean expm1(s t), agrees with a 50-digit computation to 1e-9 relative (`synthetic_test.py`). A code that
  computes the ratio minus one directly can miss V2's 1e-9 on this quantity by cancellation alone.
- Part B's resolved cell differs between two runs of the same code by up to 2e-12 relative (its iterative solvers);
  V6's rerun of Stage 4's row agreed to 0.0 K in the last run.

## 3. Worth the author's eye

1. **V5's 15 % rule is a near-tie under the Geslin floor.** This checker's calculation of the detectable within-pack
   |s| agrees with `results/stage7_a0_power.json` to 5.2e-16 relative (0.6715287616534083 against
   0.6715287616534086 % per K). The simulated value, the mean of 20 replicates of 10,000 datasets, is 0.5706 % per K
   (replicate standard deviation 0.0055, Monte Carlo standard deviation of the mean 0.0012), -15.03 % of the
   calculated: 9 of the 20 replicates fall inside the 15 % band. Part A0's single run gives 0.5772 (-14.04 %), 1.2
   replicate standard deviations from this mean, so the two agree and the rule sits on the line: V5's verdict at the
   Geslin floor turns on the seed. Under the KIT floor: 1.3784 % per K, -12.19 %, 20 of 20 inside (Part A0's run:
   1.3855, -11.75 %). The output holds the mean, the replicates and the count
   (`V5_replicates_passing_within_15pct`). These numbers do not depend on the data.

2. **V7's 2 % rule on the thermal share fails by chance at a rate worth knowing.** With 400,000 noise draws per
   lever, the simulated share's relative Monte Carlo standard deviation is about 0.76 % x (1 - share) under the
   Geslin floor (from exp(4 sigma^2) - 1 of the log-normal's square), so the 2 % rule is a test at 2.6 standard
   deviations or more at each lever. Over the 29 levers scored in the synthetic run, the chance that at least one
   fails by Monte Carlo noise alone is about 15 % by that formula (26 % with the 20-batch estimates of each lever's
   standard deviation). In the synthetic run all 29 passed: the largest relative deviation was 1.53 % (KIT 10-100
   1.67/1.00C 25 to 40 C) and the largest in Monte Carlo standard deviations 2.28 (a Stage 6 within-set lever).
   `V7_share.max_abs_rel_diff_in_mc_sd` lets a failure be read.

3. **V7's power at the warm band median is a large simulation.** The calculated n there is 400,444 pairs, so 10,000
   experiments are 4.0 x 10^9 pair draws: 308 s over four processes on this machine. Resampling a pool of pair
   differences instead is biased here (the pool's own mean carries a Monte Carlo error of several per cent of delta,
   delta being 2.5e-4 against a pair standard deviation of 0.056), so the frozen code draws afresh. Synthetic run:
   0.7979 at the warm median and 0.8078 at the cold one (8,232 pairs, 7 s), each with Monte Carlo standard deviation
   0.004. These do not depend on the data.

4. **The Ah intervals near cycle 2000 (reading 3).** A cell whose L is near 2000 cycles gives bootstrap draws beyond
   the measured A, where the registered reading saturates and pulls the upper end of the Ah interval toward the
   whole-test throughput. Which reading the main analysis uses is worth stating.

5. **The authors' row convention (D101 (3)).** Row n of `throughput_tot_cumsum` is read as the throughput after
   cycle n, with A(i, 0) = 0; how the missing cycles of Supplementary Table S2 sit in these rows is not documented,
   so every Ah result inherits the authors' processing. Nothing here can check it.

6. **P7 (b) against the predictions' central values.** The predictions expect about 390,000 pairs at the warm median
   and 6,900 at the cold one from a second-order expansion with normal noise. This checker gives 400,444 and 8,232
   under the Geslin floor's log-normal shape, and 394,386 and 7,232 with normal noise of the same mean square. All
   are above 1,000; the predictions allow a factor of about two for the shape.

7. **Part B and most of Part C do not depend on the dataset.** The synthetic run therefore already holds this
   checker's values for them: the resolved within-cell difference at h = 10 is 0.5240 K, 1.1125 times 0.471 C
   (P6's range is 0.9 to 1.4); at the band medians the analytic shares are 0.525 % and 3.828 %, the median gap
   increases 0.041 and 0.271 percentage points, and the largest measure (ii) of the 35 archived levers is 0.0159 %.
   P7 (c) also takes Part A's five levers, and P1 to P5 rest on the data alone. The code of Part B was not changed in
   this review.

## 4. What this review changed in the inherited code, and why

The Monte Carlo numbers of the inherited output and of the present one are bit-identical wherever both have them
(8,966 values of Part C compared, and every value of Part A common to both), since the seeds and the computations
were kept.

- `ind7_common.py`: the unused seed group `c3_brackets` removed; the generator is described once (`GENERATOR`,
  written under `seeds`) and each result's `seed` is its entropy list. Before, every record repeated the generator's
  name.
- `ind7_partA.py`: V1 records `closs01C_col1_all_finite` and `closs01C_col1_one_sign` beside column 1's values, since
  D108 asks for column 1 to be recorded; the mixed-sign stop's message says that a zero counts as a sign of its own;
  each held pack gains `warm_reaches_first_by_L_cycles`; V5 records the seed of every replicate
  (`stage5_sim_seeds`), not only the first.
- `ind7_partC.py`: (1) Monte Carlo standard deviations of the gap's median, mean and 95th percentile, with and
  without the thermal term, and of their increases (`mc_sd`), which V2 needs and the inherited records lacked.
  (2) Measure (ii) written with expm1 (section 2), since the ratio form missed 1e-9. (3) The gap records regrouped as
  `gaps.<noise>.arrangements.<arrangement>.levers.<lever>`; per-record copies of the lever's label and value, of the
  noise model's parameters and of the module count dropped (they are in `partC.band`, `partC.noise_models` and
  `modules`); the intermediate variances and the per-record `V7_share_scored` and `V7_share_rel_diff_in_mc_sd`
  replaced by the beside shares of reading 11 and by the summaries `V7_share` (registered: Geslin, registered
  offsets) and `V7_share_beside` (every other noise and arrangement), each with `max_abs_rel_diff_in_mc_sd`.
  The inherited `thermal_share_simulated_population_variance_form` is the present
  `thermal_share_sim_within_module_var_form`.
- `ind7_score.py`: rewritten. Each verdict carries its intervals beside, as D109 says (P1: the bootstrap and Stage 2
  form for s1 and s2; P2: d and the cycle difference per held pack; P3: beta with the draws left out; P4: the share's
  intervals, d and the Ah difference; P5: the pair differences; P6: the ratios at h = 5 and 25; P7: the band
  medians' simulated shares and delta with their Monte Carlo standard deviations). The thresholds are checked
  against the archived files and quoted at full precision in the rule texts, and the range ends are stated. P7 (b)
  reads none (delta <= 0) as more than 1,000 pairs and says so. P7 reads the regrouped Part C output.
- `ind7.py`: the output is written without indentation; with the regrouping, the synthetic main case's output fell
  from 1,192,312 to 687,970 bytes. The `seeds` record gives the base, the groups, the generator and the entropy rule.
- `synthetic_test.py`: rewritten. It checks the written files' layout against `inputs/naylor2024/a0/structure.json`
  (variable paths, classes, dimensions, field names and order, the MATLAB 5.0 header); every deterministic planted
  value at 1e-9 relative, Parts B and C included; the forms of D104 and D102 (5) against their closed forms; the noisy
  cases' coverage of s_b, s_w, beta and each d_p; and a stop for each V1 condition the task names and more: mixed
  signs, a zero, a non-finite capacity, a non-finite throughput, a decreasing throughput column, an `Ah_Break`
  mismatch of 1e-6 Ah, and a manifest mismatch. It adds a case under a `Data/` folder in which one pack's capacity
  columns are positive, and the fallback case. The inherited test, by its own description, had no case for a
  decreasing throughput column.
- New: `ind7_keylist.py` (prints the README's key list from an output), `ind7_selfcheck.json` (the self-check's
  record). `README.md` and this file rewritten; the inherited draft's flag on the predictions' working-values table
  was dropped: 1455 and 909 cycles are 2000 c / m at the table's rounded losses (5.5 and 8.8 %), and the text's
  interpolation of ln L gives 1460 and 902 cycles, the same within that rounding.

## 5. Two strikes

No check failed in this review, so none failed twice. Runs, all on synthetic files: the inherited code passed its own
test first (284 checks, 0 failed); after the changes, `--quick` passed 456 of 456 twice, a full run with 2,000 V7
experiments 790 of 790, and the final run at the registered settings (10,000 V7 experiments) 793 of 793, in 409 s.
The inherited draft of this file recorded three failures seen once each and fixed before this review: a crash in the
beta-floor table, the thermal-share definition of reading 11, and the pool resampling of section 3, item 3. None of
them was seen again here.
