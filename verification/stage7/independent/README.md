# Stage 7: the independent recomputation (check V2)

This folder holds a second, independent computation of every number and verdict of Stage 7, written from brief 36,
`DECISIONS.md` D99 to D110 and `predictions_stage7.md`, tested on synthetic files only, and frozen by the commit that
carries it before any value of the real dataset was opened. Of `src/stage7/` only the Part A0 structure reader
(`a0_read.py`, `a0_matlist.py`) and the Part A0 power script (`a0_power.py`) were read, and of `results/stage7_*`
only `results/stage7_a0_power.json`; nothing is imported from them. No file of `verification/stage7/` outside this
folder was read. Every run of this code was on the synthetic files of `synthetic_test.py`; the code takes the data
folder as an argument.

The registered analysis functions are this checker's own (`ind7_stats.py`); `ind7_selfcheck.py` compares them with
the study's own in a separate script that `ind7.py` never imports. The physical models are called unchanged, as
D106 says: `src/resolved_cell_steady.py` (`SteadyCell`) and the radial study's `stage2_correction.py` (`Corrected`,
`analytic_steady`) at v1.4.0.

## How to run it on the real files

    python3 -I verification/stage7/independent/ind7.py --data <dir> --out verification/stage7/independent/ind7_results.json

`<dir>` holds `Cell_Capacity_Loss_Data.mat`, `Ah_Throughput.mat` and `Ah_Break.mat`, directly or under `Data/` or
`Cycling_Characterisation/Data/`. With none of `--partA`, `--partB`, `--partC` given, all three parts run (`--parts
all` is the same). Each file's size and SHA-256 are checked against `inputs/naylor2024/MANIFEST.md` before it is
read. Nothing is written but the `--out` file; a short summary (the verdicts, the time, the number of keys) goes to
standard output.

Exit codes: 0 when the run is complete; 3 on a V1 stop, when the `--out` file holds `V1_stop` (the reason),
`stopped: true` and the archived inputs already read; 1 with a message if a cell does not reach c (or c'), or if an
archived input differs from what D99 (3), D101 or D109 print (`setpoints.csv`, the manifest's entries, the floors'
sd(e), the ends of Stage 4's warm band, the Geslin floor's 95th percentile).

Other options, none needed for the registered run: `--partA`, `--partB`, `--partC` (one part at a time; Part C
alone leaves Part A's five levers out of the band, which shifts the lever indices and so the seeds of the others),
`--no-radial` (skip Part B's radial field beside), `--no-v7` (skip V7's simulated power), `--boot`, `--modules-c2`,
`--modules-c3`, `--v7-experiments`, `--v5-replicates` (draw counts; the defaults are the registered 100,000
bootstrap draws, 100,000 modules per lever, arrangement and noise, 1,000,000 modules for the paired comparison,
10,000 V7 experiments, and 20 replicates of V5's simulation of 10,000 datasets), and `--synthetic-files`, which
records a manifest mismatch instead of stopping, for the synthetic test only.

Requirements: Python 3.13, numpy 2.5, scipy 1.18, scikit-fem 12 and pyamg (imported by
`src/resolved_cell_steady.py`). The runs here used Python 3.13.18, numpy 2.5.3, scipy 1.18.1, scikit-fem 12.0.2 and
pyamg 5.3.0. Part B's radial field beside needs `external/m50-radial-vs-resolved-field` at tag v1.4.0, commit
ca94d26ccae5b65e83101b6bdd374d9599c00937, as D99 (3) fetches it; without it, add `--no-radial`.

Archived inputs read from the repository: `inputs/naylor2024/a0/setpoints.csv` and `inputs/naylor2024/MANIFEST.md`
(checked against this code's own tables), `inputs/floor.json` (Geslin floor), `results/stage2_lever.json` (KIT floor,
Stage 2's 24 levers, the band medians and Stage 4's warm band), `results/stage3_lever.csv`,
`results/stage6_paper_numbers.json`, `results/stage4_resistance.json` and `results/stage4_resolved_cell.json`.

Processes and runtime. Everything is single-process except V7's simulated power, which spreads its experiments over
four worker processes while the main process waits. On this machine (four cores), the synthetic main case at the
registered settings took 380.2 s: Part A 2.2 s, Part B 28.6 s, Part C 349.3 s, of which V7 at the warm band median
(400,444 pairs, 4.0 x 10^9 pair draws) 308.1 s and at the cold one 7.0 s. Part C's cost does not depend on the
data except through Part A's five levers, so the real run should take about the same.

## What each file implements

| File | What | Decisions |
|---|---|---|
| `ind7.py` | the command line, the archived inputs, the scorecard call, the JSON | D99, D108 V2 |
| `ind7_common.py` | packs, cells, set points and files; the generator and seed groups; the archived levers, floors, band medians, warm band, resistance and Stage 4 row; the checks of `setpoints.csv` and `MANIFEST.md` | D99 (3), D101, D107 (1) |
| `ind7_stats.py` | the log-normal shape; the paired-t power by quadrature over the chi distribution; the sample size; the detectable lever within and between packs; the within-pack simulation of Stage 5 | D61, D105 |
| `ind7_partA.py` | the reader and V1; Q, l, c, m, J, k\*, f, L, L_Ah, lambda, l(i, 1); sigma and sd(e)_u; s1, s2, s_b, d_p, s_p, s_w, s_pf, tau, pi, pi_u, beta and beta_interp; the lifetime differences in cycles and Ah; the throughput shares; the rate form, the record without the first interval and the -ln lambda form with the fallback; every interval of D103; the power of D105 with V5 | D101 to D105, D108 V1 and V5 |
| `ind7_partB.py` | `SteadyCell(1.0).solve` at q = (1 x 5 A)^2 R(25 C), 25 C, h = 5, 10, 25; the two beside heats; the ratios to 0.471 and 0.227 C; the radial field beside with its D18 parabola; V6 | D106, D108 V6 |
| `ind7_partC.py` | the band of 40 levers; the divergences; the gap G with and without the thermal term under four noise models and three arrangements; the analytic and simulated thermal shares; the paired comparison and the pairs needed; V7; the two measures beside the paper's 5.2 % | D107, D108 V7 |
| `ind7_score.py` | the verdict of each of P1 to P7, clause by clause, from point values, with the intervals beside | D109 |
| `synthetic_test.py` | the synthetic files in the real layout, the planted values, the noisy coverage, every V1 stop, the positive-sign and fallback cases | D108 V4's sense, for this code |
| `ind7_selfcheck.py` | this checker's statistical functions against the study's own (`src/stage4/experiment.py`, `src/stage5/s5_power.py`) and `results/stage7_a0_power.json` | the task's self-check |
| `ind7_keylist.py` | the key list below, from any output of `ind7.py` (reads the output only) | none |

`FLAGS.md` holds every reading chosen where D99 to D110 allow more than one, the numerical notes for the comparison,
what is worth the author's eye, what this review changed in the inherited code and why, and the two-strikes record.

## Seeds

Every stream is `numpy.random.Generator(numpy.random.SFC64(numpy.random.SeedSequence(entropy)))` with entropy
`[5190731, group, *extra]`, this checker's own (not the study's `[20261207, k]`). Each result records its entropy
list as `seed` or `seeds`; the output's `seeds` record gives the base, the groups and the generator.

| Group | Number | Extra |
|---|---|---|
| `boot_<form>_chi2`, `boot_<form>_geslin`, `boot_<form>_kit` | 11, 12, 13 (reg); 21 to 23 (rate); 31 to 33 (nofirst); 41 to 43 (lambda) | none |
| `v5_sim` | 51 | floor (0 Geslin, 1 KIT), replicate |
| `c2_noise` | 61 | noise model, lever, arrangement |
| `c3_noise` | 71 | noise model, lever |
| `v7` | 81 | band median (0 warm, 1 cold), worker |

Monte Carlo standard deviations, for V2's rule of three: each bootstrap interval end carries `mc_sd` from 20 equal
batches of the draws; the gap statistics carry `mc_sd` from 20 batches; the simulated shares carry
`thermal_share_simulated_mc_sd`; the paired comparison carries `delta_mc_sd`; V5 carries its replicates and their
standard deviation; V7 carries `mc_sd_of_power`.

## The synthetic test

    python3 -I verification/stage7/independent/synthetic_test.py --v7-experiments 10000 --json-out <file>

It writes `Cell_Capacity_Loss_Data.mat`, `Ah_Throughput.mat` and `Ah_Break.mat` in the real layout and checks the
written files against `inputs/naylor2024/a0/structure.json` (variable paths, classes, dimensions, field names and
order, the MATLAB 5.0 header; 17 checks by 3 columns, 2000 by 4 throughput rows, the per-pack rows of
`throughput_dch_cumsum`, `Ah_Break` by the authors' construction). The capacities are planted from known lifetimes
with losses linear in cycles: s1 = 1.5 and s2 = 6.2 % per K (s_b = 3.85), s_w = 3.0 % per K (beta = 0.779221), a
position advantage, known pair differences, c = 4 %, lifetimes 550.3 to 1800.0 cycles, and throughput shares with a
slope change at cycle 1000. It runs `ind7.py` on them and checks every deterministic planted value against the test's
own closed forms to 1e-9 relative, in Parts A, B and C and the scorecard. It also runs:

- twelve noisy datasets (each cell's ln L moved by a draw of the Geslin floor's shape at the cell scale, seeds
  `[5190731, 909, k]`, 20,000 bootstrap draws each): every L must be recovered from the noisy capacities to 1e-9
  relative, and the planted s_b, s_w and beta must lie inside the registered bootstrap interval in at least 9 of the
  12 draws, the planted d_p in at least 30 of the 36 pack draws;
- one file set for each V1 stop, each of which must stop the run with exit code 3 and its own reason: mixed signs in
  a capacity column, a zero in one, a non-finite capacity, a non-finite throughput, a decreasing throughput column,
  an `Ah_Break` mismatch of 1e-6 Ah, and a manifest mismatch;
- a file set under a `Data/` folder in which the capacity columns of P20.0/0.0 are positive, which must be read as
  Q = closs01C and give every L of the main case;
- the fallback of D102 (5), a plant with c = 1 %, which must be scored on -ln lambda and say so.

Last run, at the registered settings (10,000 V7 experiments), on the machine above:

    793 checks passed, 0 failed
    SYNTHETIC TEST PASSED in 409 s

with all seven verdicts holding on the plant, every V1 stop stopping for its own reason, and the noisy coverage
s_b 11, s_w 12 and beta 11 of 12 draws, d_p 35 of 36. Without `--v7-experiments` the test runs V7 with 2,000
experiments; `--quick` runs Part A only, without the noisy cases. `ind7_synthetic.json` is the main case's output of
that run (687,970 bytes, 15,909 leaf keys).

## The self-check

    python3 -I verification/stage7/independent/ind7_selfcheck.py --out verification/stage7/independent/ind7_selfcheck.json

It compares 50 values of this checker's functions with the study's: `lognormal_shape`, `power_t` and `n_required`
of Stage 4, `detectable_calc` of Stage 5, and every calculated entry of `results/stage7_a0_power.json` (the
noncentralities needed and the detectable levers within and between packs under both floors; its simulated values
rest on the study's seed and are set beside this checker's in `FLAGS.md`, section 3). Last run: largest relative
difference 3.2e-15, at the power for n = 2, delta = 0.5, sd = 0.0445 (`ind7_selfcheck.json`).

## The output and its keys

One JSON object, written on one line. Levers in % per K carry `_pct_per_K` in their key; levers without it are per
K. Shares and the pair differences are fractions unless the key says `_pct` or `_pct_points`. Temperatures are in
C and differences in K. An interval is `ci95: [lo, hi]` with `mc_sd: [lo, hi]` where it is a Monte Carlo quantity.

The list below has every leaf key of `ind7_synthetic.json`, with repeated names collapsed:

    python3 -I verification/stage7/independent/ind7_keylist.py verification/stage7/independent/ind7_synthetic.json

`<cell>` stands for the twelve cells (B1102 to B1120); `<pack>` for the six pack ids under V1; `<held pack>` for
`Pp25`, `Pm25` and `Pm12p5`; `<uniform pack>` for `P20`, `P32p5` and `P45`; `<form>` for `reg` (registered, ln L),
`rate` (-ln l(i, 1), D104 (1)), `nofirst` (ln L', D104 (2)) and `lambda` (-ln lambda, D102 (5)); `<bootstrap>` for
`bootstrap_chi2` (D103 (2)), `bootstrap_fixed_geslin` and `bootstrap_fixed_kit` (D103 (3)); `<file>` for the three
`.mat` files; `<heat>` for `registered_1C_5Ah`, `beside_1C_4.85Ah` and `beside_C3_charge_5Ah`; `<arrangement>` for
`registered_equally_spaced`, `bracket_two_at_each_end` and `bracket_one_at_each_end_two_at_the_mean`; `<lever>` for
the 40 labels of `partC.band`; `<noise>` for `Geslin` (registered), `KIT`, `normal_Geslin` and `normal_KIT` in Part
C, and for `Geslin`, `KIT` and `uniform_pairs_<form>` in Part A's power; `<floor>` for `Geslin` and `KIT`;
`<warm|cold>` for the two band medians; `<group>` for the seed groups; `[i]` for an entry of a list of records.

Under the fallback, `partA.power.uniform_pairs_lambda` joins `uniform_pairs_reg`, and `scorecard.P2.intervals.<held
pack>.dL_cycles` is null (the -ln lambda form has no lifetimes in cycles; the registered form's interval is under
`partA.forms.reg`). A V1 stop writes only `what`, `decisions`, `parts_run`, `settings`, `environment`, `seeds`,
`inputs`, `V1_stop`, `stopped` and `seconds`.

The 585 patterns, in the order of the output:

    what
    decisions
    parts_run.A
    parts_run.B
    parts_run.C
    settings.bootstrap_draws
    settings.modules_c2
    settings.modules_c3
    settings.v7_experiments
    settings.v5_replicates
    settings.radial_beside
    settings.v7_run
    settings.synthetic_files_flag
    settings.data_dir
    environment.python
    environment.numpy
    environment.scipy
    environment.platform
    seeds.base
    seeds.groups.<group>
    seeds.generator
    seeds.entropy
    inputs.floors.<floor>.mean
    inputs.floors.<floor>.median
    inputs.floors.<floor>.p95
    inputs.floors.<floor>.pairs
    inputs.floors.<floor>.mu
    inputs.floors.<floor>.sigma
    inputs.floors.<floor>.sd_e
    inputs.floors.<floor>.file
    inputs.band_medians.<warm|cold>.label
    inputs.band_medians.<warm|cold>.s_pct_per_K
    inputs.band_medians.<warm|cold>.ci95_pct_per_K
    inputs.stage4_warm_band.min_pct_per_K
    inputs.stage4_warm_band.max_pct_per_K
    inputs.stage4_warm_band.levers
    inputs.levers_read.stage2
    inputs.levers_read.stage3
    inputs.levers_read.stage6
    inputs.R_25C_ohm
    partA.manifest.<file>.path
    partA.manifest.<file>.bytes
    partA.manifest.<file>.sha256
    partA.manifest.<file>.manifest_bytes
    partA.manifest.<file>.manifest_sha256
    partA.manifest.<file>.match
    partA.manifest.all_match
    partA.manifest.synthetic_files_flag
    partA.V1.packs.<pack>.folder
    partA.V1.packs.<pack>.name
    partA.V1.packs.<pack>.closs01C_col1
    partA.V1.packs.<pack>.closs01C_col1_summary.finite
    partA.V1.packs.<pack>.closs01C_col1_summary.negative
    partA.V1.packs.<pack>.closs01C_col1_summary.zero
    partA.V1.packs.<pack>.closs01C_col1_summary.positive
    partA.V1.packs.<pack>.closs01C_col1_all_finite
    partA.V1.packs.<pack>.closs01C_col1_one_sign
    partA.V1.packs.<pack>.closs01C_sign_B1
    partA.V1.packs.<pack>.closs01C_sign_B2
    partA.V1.packs.<pack>.throughput_tot_cumsum_first_row_nonnegative
    partA.V1.packs.<pack>.throughput_dch_cumsum_rows
    partA.V1.packs.<pack>.throughput_dch_cumsum_rows_as_structure_json
    partA.V1.packs.<pack>.ah_break_max_abs_diff_Ah
    partA.V1.packs.<pack>.ah_break_positions_nan_in_both
    partA.V1.pass
    partA.m
    partA.c
    partA.J
    partA.fallback_applies
    partA.scored_form
    partA.without_first_interval.m_prime
    partA.without_first_interval.c_prime
    partA.cells.<cell>.pack
    partA.cells.<cell>.pack_id
    partA.cells.<cell>.position
    partA.cells.<cell>.T_set_C
    partA.cells.<cell>.Q0_Ah
    partA.cells.<cell>.Q_Ah
    partA.cells.<cell>.loss
    partA.cells.<cell>.l1
    partA.cells.<cell>.final_loss
    partA.cells.<cell>.lambda
    partA.cells.<cell>.neg_ln_lambda
    partA.cells.<cell>.neg_ln_l1
    partA.cells.<cell>.k_star
    partA.cells.<cell>.f
    partA.cells.<cell>.L_cycles
    partA.cells.<cell>.ln_L
    partA.cells.<cell>.L_Ah
    partA.cells.<cell>.L_Ah_wholecycle_at_L
    partA.cells.<cell>.throughput_tot_Ah
    partA.cells.<cell>.throughput_dch_Ah
    partA.cells.<cell>.k_star_prime
    partA.cells.<cell>.f_prime
    partA.cells.<cell>.L_prime_cycles_from_125
    partA.cells.<cell>.loss_prime
    partA.cells.<cell>.L_range_uniform_sigma
    partA.cells.<cell>.L_range_Geslin_cell_scale
    partA.cells.<cell>.L_range_KIT_cell_scale
    partA.forms.<form>.y_by_cell.<cell>
    partA.forms.<form>.defined
    partA.forms.<form>.point.s1_pct_per_K
    partA.forms.<form>.point.s2_pct_per_K
    partA.forms.<form>.point.sb_pct_per_K
    partA.forms.<form>.point.sw_pct_per_K
    partA.forms.<form>.point.spf_pct_per_K
    partA.forms.<form>.point.beta
    partA.forms.<form>.point.beta_interp
    partA.forms.<form>.point.tau
    partA.forms.<form>.point.pi
    partA.forms.<form>.point.means.<uniform pack>
    partA.forms.<form>.point.<held pack>.warm_cell
    partA.forms.<form>.point.<held pack>.cool_cell
    partA.forms.<form>.point.<held pack>.T_warm_C
    partA.forms.<form>.point.<held pack>.T_cool_C
    partA.forms.<form>.point.<held pack>.dT_K
    partA.forms.<form>.point.<held pack>.d
    partA.forms.<form>.point.<held pack>.s_pct_per_K
    partA.forms.<form>.point.<held pack>.p_registered
    partA.forms.<form>.point.<held pack>.p_interp
    partA.forms.<form>.point.<held pack>.dL_cycles
    partA.forms.<form>.point.<uniform pack>.B1
    partA.forms.<form>.point.<uniform pack>.B2
    partA.forms.<form>.point.<uniform pack>.pi_u
    partA.forms.<form>.point.<uniform pack>.pair_diff
    partA.forms.<form>.sigma
    partA.forms.<form>.sd_e_u
    partA.forms.<form>.stage2_form.s1.value_pct_per_K
    partA.forms.<form>.stage2_form.s1.se_pct_per_K
    partA.forms.<form>.stage2_form.s1.ci95_z196_pct_per_K
    partA.forms.<form>.stage2_form.s1.ci95_t3_pct_per_K
    partA.forms.<form>.stage2_form.s2.value_pct_per_K
    partA.forms.<form>.stage2_form.s2.se_pct_per_K
    partA.forms.<form>.stage2_form.s2.ci95_z196_pct_per_K
    partA.forms.<form>.stage2_form.s2.ci95_t3_pct_per_K
    partA.forms.<form>.stage2_form.sb.value_pct_per_K
    partA.forms.<form>.stage2_form.sb.se_pct_per_K
    partA.forms.<form>.stage2_form.sb.ci95_z196_pct_per_K
    partA.forms.<form>.stage2_form.sb.ci95_t3_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.sw.value_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.sw.se_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.sw.ci95_z196_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.sw.ci95_t3_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.spf.value_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.spf.se_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.spf.ci95_z196_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.spf.ci95_t3_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.<held pack>.value_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.<held pack>.se_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.<held pack>.ci95_z196_pct_per_K
    partA.forms.<form>.stage2_form.beside_within_pack_generalised.<held pack>.ci95_t3_pct_per_K
    partA.forms.<form>.<bootstrap>.draws
    partA.forms.<form>.<bootstrap>.mode
    partA.forms.<form>.<bootstrap>.sigma_cell
    partA.forms.<form>.<bootstrap>.sb_zero_draws_left_out_of_beta
    partA.forms.<form>.<bootstrap>.s1_pct_per_K.ci95
    partA.forms.<form>.<bootstrap>.s1_pct_per_K.mc_sd
    partA.forms.<form>.<bootstrap>.s1_pct_per_K.draws_used
    partA.forms.<form>.<bootstrap>.s1_pct_per_K.draws_left_out
    partA.forms.<form>.<bootstrap>.s2_pct_per_K.ci95
    partA.forms.<form>.<bootstrap>.s2_pct_per_K.mc_sd
    partA.forms.<form>.<bootstrap>.s2_pct_per_K.draws_used
    partA.forms.<form>.<bootstrap>.s2_pct_per_K.draws_left_out
    partA.forms.<form>.<bootstrap>.sb_pct_per_K.ci95
    partA.forms.<form>.<bootstrap>.sb_pct_per_K.mc_sd
    partA.forms.<form>.<bootstrap>.sb_pct_per_K.draws_used
    partA.forms.<form>.<bootstrap>.sb_pct_per_K.draws_left_out
    partA.forms.<form>.<bootstrap>.sw_pct_per_K.ci95
    partA.forms.<form>.<bootstrap>.sw_pct_per_K.mc_sd
    partA.forms.<form>.<bootstrap>.sw_pct_per_K.draws_used
    partA.forms.<form>.<bootstrap>.sw_pct_per_K.draws_left_out
    partA.forms.<form>.<bootstrap>.spf_pct_per_K.ci95
    partA.forms.<form>.<bootstrap>.spf_pct_per_K.mc_sd
    partA.forms.<form>.<bootstrap>.spf_pct_per_K.draws_used
    partA.forms.<form>.<bootstrap>.spf_pct_per_K.draws_left_out
    partA.forms.<form>.<bootstrap>.beta.ci95
    partA.forms.<form>.<bootstrap>.beta.mc_sd
    partA.forms.<form>.<bootstrap>.beta.draws_used
    partA.forms.<form>.<bootstrap>.beta.draws_left_out
    partA.forms.<form>.<bootstrap>.beta_interp.ci95
    partA.forms.<form>.<bootstrap>.beta_interp.mc_sd
    partA.forms.<form>.<bootstrap>.beta_interp.draws_used
    partA.forms.<form>.<bootstrap>.beta_interp.draws_left_out
    partA.forms.<form>.<bootstrap>.tau.ci95
    partA.forms.<form>.<bootstrap>.tau.mc_sd
    partA.forms.<form>.<bootstrap>.tau.draws_used
    partA.forms.<form>.<bootstrap>.tau.draws_left_out
    partA.forms.<form>.<bootstrap>.pi.ci95
    partA.forms.<form>.<bootstrap>.pi.mc_sd
    partA.forms.<form>.<bootstrap>.pi.draws_used
    partA.forms.<form>.<bootstrap>.pi.draws_left_out
    partA.forms.<form>.<bootstrap>.<held pack>.d.ci95
    partA.forms.<form>.<bootstrap>.<held pack>.d.mc_sd
    partA.forms.<form>.<bootstrap>.<held pack>.d.draws_used
    partA.forms.<form>.<bootstrap>.<held pack>.d.draws_left_out
    partA.forms.<form>.<bootstrap>.<held pack>.s_pct_per_K.ci95
    partA.forms.<form>.<bootstrap>.<held pack>.s_pct_per_K.mc_sd
    partA.forms.<form>.<bootstrap>.<held pack>.s_pct_per_K.draws_used
    partA.forms.<form>.<bootstrap>.<held pack>.s_pct_per_K.draws_left_out
    partA.forms.<form>.<bootstrap>.<held pack>.dL_cycles.ci95
    partA.forms.<form>.<bootstrap>.<held pack>.dL_cycles.mc_sd
    partA.forms.<form>.<bootstrap>.<held pack>.dL_cycles.draws_used
    partA.forms.<form>.<bootstrap>.<held pack>.dL_cycles.draws_left_out
    partA.forms.<form>.<bootstrap>.<held pack>.dL_Ah.ci95
    partA.forms.<form>.<bootstrap>.<held pack>.dL_Ah.mc_sd
    partA.forms.<form>.<bootstrap>.<held pack>.dL_Ah.draws_used
    partA.forms.<form>.<bootstrap>.<held pack>.dL_Ah.draws_left_out
    partA.forms.<form>.<bootstrap>.<held pack>.dL_Ah_extrapolated_beyond_2000.ci95
    partA.forms.<form>.<bootstrap>.<held pack>.dL_Ah_extrapolated_beyond_2000.mc_sd
    partA.forms.<form>.<bootstrap>.<held pack>.dL_Ah_extrapolated_beyond_2000.draws_used
    partA.forms.<form>.<bootstrap>.<held pack>.dL_Ah_extrapolated_beyond_2000.draws_left_out
    partA.forms.<form>.<bootstrap>.<held pack>.draws_beyond_2000_cycles.warm
    partA.forms.<form>.<bootstrap>.<held pack>.draws_beyond_2000_cycles.cool
    partA.forms.<form>.<bootstrap>.<uniform pack>.pair_diff.ci95
    partA.forms.<form>.<bootstrap>.<uniform pack>.pair_diff.mc_sd
    partA.forms.<form>.<bootstrap>.<uniform pack>.pair_diff.draws_used
    partA.forms.<form>.<bootstrap>.<uniform pack>.pair_diff.draws_left_out
    partA.forms.<form>.<bootstrap>.<uniform pack>.pi_u.ci95
    partA.forms.<form>.<bootstrap>.<uniform pack>.pi_u.mc_sd
    partA.forms.<form>.<bootstrap>.<uniform pack>.pi_u.draws_used
    partA.forms.<form>.<bootstrap>.<uniform pack>.pi_u.draws_left_out
    partA.forms.<form>.<bootstrap>.seed
    partA.forms.<form>.description
    partA.sd_sh.registered_from_total_shares
    partA.sd_sh.beside_from_discharge_shares
    partA.sd_sh.beside_from_shares_upto_earlier_crossing
    partA.sd_sh.beside_from_shares_upto_earlier_crossing_checkgrid
    partA.packs.<uniform pack>.name
    partA.packs.<uniform pack>.B1
    partA.packs.<uniform pack>.B2
    partA.packs.<uniform pack>.share_B1.tot
    partA.packs.<uniform pack>.share_B1.dch
    partA.packs.<uniform pack>.share_B1.early
    partA.packs.<uniform pack>.share_B1.early_checkgrid
    partA.packs.<uniform pack>.earlier_crossing_cycles
    partA.packs.<uniform pack>.L_cycles
    partA.packs.<uniform pack>.L_Ah
    partA.packs.<uniform pack>.final_loss
    partA.packs.<uniform pack>.throughput_tot_Ah
    partA.packs.<held pack>.name
    partA.packs.<held pack>.warm_cell
    partA.packs.<held pack>.cool_cell
    partA.packs.<held pack>.T_warm_C
    partA.packs.<held pack>.T_cool_C
    partA.packs.<held pack>.dT_K
    partA.packs.<held pack>.L_cycles.warm
    partA.packs.<held pack>.L_cycles.cool
    partA.packs.<held pack>.L_Ah.warm
    partA.packs.<held pack>.L_Ah.cool
    partA.packs.<held pack>.dL_cycles_warm_minus_cool
    partA.packs.<held pack>.dL_Ah_warm_minus_cool
    partA.packs.<held pack>.dL_Ah_wholecycle_at_L_warm_minus_cool
    partA.packs.<held pack>.final_loss.warm
    partA.packs.<held pack>.final_loss.cool
    partA.packs.<held pack>.throughput_tot_Ah.warm
    partA.packs.<held pack>.throughput_tot_Ah.cool
    partA.packs.<held pack>.throughput_dch_Ah.warm
    partA.packs.<held pack>.throughput_dch_Ah.cool
    partA.packs.<held pack>.share_warm_tot
    partA.packs.<held pack>.share_warm_dch
    partA.packs.<held pack>.share_warm_upto_earlier_crossing
    partA.packs.<held pack>.share_warm_upto_earlier_crossing_checkgrid
    partA.packs.<held pack>.earlier_crossing_cycles
    partA.packs.<held pack>.earlier_cell
    partA.packs.<held pack>.share_warm_tot_ci95_z196
    partA.packs.<held pack>.share_warm_tot_ci95_t3
    partA.packs.<held pack>.share_warm_dch_ci95_z196
    partA.packs.<held pack>.share_warm_dch_ci95_t3
    partA.packs.<held pack>.share_warm_dch_ci95_z196_own_kind_sd_sh
    partA.packs.<held pack>.share_warm_dch_ci95_t3_own_kind_sd_sh
    partA.packs.<held pack>.share_warm_upto_earlier_crossing_ci95_z196
    partA.packs.<held pack>.share_warm_upto_earlier_crossing_ci95_t3
    partA.packs.<held pack>.share_warm_upto_earlier_crossing_ci95_z196_own_kind_sd_sh
    partA.packs.<held pack>.share_warm_upto_earlier_crossing_ci95_t3_own_kind_sd_sh
    partA.packs.<held pack>.share_warm_upto_earlier_crossing_checkgrid_ci95_z196
    partA.packs.<held pack>.share_warm_upto_earlier_crossing_checkgrid_ci95_t3
    partA.packs.<held pack>.share_warm_upto_earlier_crossing_checkgrid_ci95_z196_own_kind_sd_sh
    partA.packs.<held pack>.share_warm_upto_earlier_crossing_checkgrid_ci95_t3_own_kind_sd_sh
    partA.packs.<held pack>.warm_reaches_first_scored_form
    partA.packs.<held pack>.warm_reaches_first_by_L_cycles
    partA.packs.<held pack>.ageing_vs_throughput
    partA.power.sum_dT2_K2
    partA.power.nc_needed.t_df2
    partA.power.nc_needed.t_df3
    partA.power.nc_needed.normal
    partA.power.s_b_used_for_beta_pct_per_K
    partA.power.<noise>.sd_e
    partA.power.<noise>.between.dT_<12.5|25>.t_df3_pct_per_K
    partA.power.<noise>.between.dT_<12.5|25>.normal_pct_per_K
    partA.power.<noise>.within.stage5_calc_df2_pct_per_K
    partA.power.<noise>.within.t_df3_pct_per_K
    partA.power.<noise>.within.normal_pct_per_K
    partA.power.<noise>.within.stage5_sim_df2_lognormal_pct_per_K
    partA.power.<noise>.within.stage5_sim_df2_lognormal_replicate_0_pct_per_K
    partA.power.<noise>.within.stage5_sim_df2_lognormal_replicate_sd_pct_per_K
    partA.power.<noise>.within.stage5_sim_df2_lognormal_mc_sd_of_mean_pct_per_K
    partA.power.<noise>.within.stage5_sim_df2_lognormal_replicates_pct_per_K
    partA.power.<noise>.within.stage5_sim_replicates
    partA.power.<noise>.within.stage5_sim_datasets
    partA.power.<noise>.within.stage5_sim_seeds
    partA.power.<noise>.V5_rel_diff
    partA.power.<noise>.V5_pass_within_15pct
    partA.power.<noise>.V5_replicates_passing_within_15pct
    partA.power.<noise>.V5_note
    partA.power.<noise>.beta_min.stage5_calc_df2
    partA.power.<noise>.beta_min.t_df3
    partA.power.<noise>.beta_min.normal
    partA.power.<noise>.beta_min.stage5_sim_df2_lognormal
    partA.power.<noise>.beta_min.stage5_sim_df2_lognormal_replicate_0
    partA.seconds
    partB.conditions.T_amb_C
    partB.conditions.h_W_per_m2K
    partB.conditions.h_registered
    partB.conditions.R_25C_ohm
    partB.conditions.reference_differences_K
    partB.conditions.note
    partB.heats.<heat>.current_A
    partB.heats.<heat>.q_W
    partB.heats.<heat>.definition
    partB.heats.<heat>.factor_on_registered
    partB.mesh_nodes_half_model
    partB.V6_stage4_rerun.q_W
    partB.V6_stage4_rerun.h
    partB.V6_stage4_rerun.T_amb_C
    partB.V6_stage4_rerun.dT_cell_K
    partB.V6_stage4_rerun.archived_dT_cell_K
    partB.V6_stage4_rerun.difference_K
    partB.V6_stage4_rerun.pass_within_1e-9_K
    partB.V6_stage4_rerun.T_max_C
    partB.V6_stage4_rerun.archived_T_max_C
    partB.V6_stage4_rerun.T_max_difference_K
    partB.V6_stage4_rerun.energy_residual_rel
    partB.V6_stage4_rerun.cg_all_converged
    partB.resolved.<heat>.h_<5|10|25>.h
    partB.resolved.<heat>.h_<5|10|25>.q_W
    partB.resolved.<heat>.h_<5|10|25>.T_max_C
    partB.resolved.<heat>.h_<5|10|25>.T_min_C
    partB.resolved.<heat>.h_<5|10|25>.T_vol_mean_C
    partB.resolved.<heat>.h_<5|10|25>.T_surface_mean_C
    partB.resolved.<heat>.h_<5|10|25>.dT_cell_K
    partB.resolved.<heat>.h_<5|10|25>.dT_hot_minus_mean_K
    partB.resolved.<heat>.h_<5|10|25>.hot_node.r_mm
    partB.resolved.<heat>.h_<5|10|25>.hot_node.z_mm
    partB.resolved.<heat>.h_<5|10|25>.hot_node.theta_deg
    partB.resolved.<heat>.h_<5|10|25>.cold_node.r_mm
    partB.resolved.<heat>.h_<5|10|25>.cold_node.z_mm
    partB.resolved.<heat>.h_<5|10|25>.cold_node.theta_deg
    partB.resolved.<heat>.h_<5|10|25>.ratio_over_0.471
    partB.resolved.<heat>.h_<5|10|25>.ratio_over_0.227
    partB.resolved.<heat>.h_<5|10|25>.energy_residual_rel
    partB.resolved.<heat>.h_<5|10|25>.newton_iterations
    partB.resolved.<heat>.h_<5|10|25>.cg_all_converged
    partB.radial_beside.<heat>.h_<5|10|25>.h
    partB.radial_beside.<heat>.h_<5|10|25>.q_W
    partB.radial_beside.<heat>.h_<5|10|25>.q_W_per_m3
    partB.radial_beside.<heat>.h_<5|10|25>.R_m
    partB.radial_beside.<heat>.h_<5|10|25>.H_m
    partB.radial_beside.<heat>.h_<5|10|25>.beta_W_per_m3K
    partB.radial_beside.<heat>.h_<5|10|25>.k_z_W_per_mK
    partB.radial_beside.<heat>.h_<5|10|25>.k_across_W_per_mK
    partB.radial_beside.<heat>.h_<5|10|25>.nodes
    partB.radial_beside.<heat>.h_<5|10|25>.T_core_C
    partB.radial_beside.<heat>.h_<5|10|25>.T_surface_C
    partB.radial_beside.<heat>.h_<5|10|25>.dT_core_minus_surface_K
    partB.radial_beside.<heat>.h_<5|10|25>.Delta_core_K
    partB.radial_beside.<heat>.h_<5|10|25>.Delta_surface_K
    partB.radial_beside.<heat>.h_<5|10|25>.dT_hot_minus_cold_K
    partB.radial_beside.<heat>.h_<5|10|25>.ratio_core_surface_over_0.471
    partB.radial_beside.<heat>.h_<5|10|25>.ratio_core_surface_over_0.227
    partB.radial_beside.<heat>.h_<5|10|25>.ratio_hot_cold_over_0.471
    partB.radial_beside.<heat>.h_<5|10|25>.ratio_hot_cold_over_0.227
    partB.radial_beside.<heat>.h_<5|10|25>.V6_max_abs_diff_from_analytic_steady_K
    partB.radial_beside.<heat>.h_<5|10|25>.V6_pass_within_1e-3_K
    partB.V6_radial_pass_all
    partB.reading.registered_within_cell_difference_K
    partB.reading.over_0.471
    partB.reading.over_0.227
    partB.seconds
    partC.band[i].source
    partC.band[i].label
    partC.band[i].cell
    partC.band[i].conditions
    partC.band[i].s
    partC.band[i].ci95
    partC.band[i].key
    partC.band[i].index
    partC.band[i].abs_s
    partC.band[i].s_pct_per_K
    partC.band[i].ci95_pct_per_K
    partC.band_levers
    partC.noise_models.<noise>.kind
    partC.noise_models.<noise>.mu
    partC.noise_models.<noise>.sigma
    partC.noise_models.<noise>.sd_e
    partC.noise_models.<noise>.sd_cell
    partC.noise_models.<noise>.registered
    partC.noise_models.<noise>.label
    partC.arrangements.<arrangement>.offsets_0.471_K
    partC.arrangements.<arrangement>.offsets_0.227_K
    partC.arrangements.<arrangement>.v_T_K2_at_0.471
    partC.arrangements.<arrangement>.v_T_K2_at_0.227
    partC.divergence.<lever>.divergence_pct
    partC.divergence.<lever>.divergence_ci95_pct
    partC.divergence.<lever>.divergence_hot_minus_cold_pct_registered_equally_spaced
    partC.divergence.<lever>.divergence_hot_minus_cold_pct_bracket_two_at_each_end
    partC.divergence.<lever>.divergence_hot_minus_cold_pct_bracket_one_at_each_end_two_at_the_mean
    partC.gaps.<noise>.noise
    partC.gaps.<noise>.arrangements.<arrangement>.offsets_K
    partC.gaps.<noise>.arrangements.<arrangement>.v_T_K2
    partC.gaps.<noise>.arrangements.<arrangement>.modules
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.with_thermal.median
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.with_thermal.mean
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.with_thermal.p95
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.with_thermal.sd
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.without_thermal.median
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.without_thermal.mean
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.without_thermal.p95
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.without_thermal.sd
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.increase_median_pct_points
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.increase_mean_pct_points
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.increase_p95_pct_points
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.mc_sd.order
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.mc_sd.with
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.mc_sd.without
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.mc_sd.increase_pct_points
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.thermal_share_analytic
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.thermal_share_simulated
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.thermal_share_simulated_mc_sd
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.thermal_share_sim_pooled_var_form
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.thermal_share_sim_within_module_var_form
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.V7_share_rel_diff
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.V7_share_pass
    partC.gaps.<noise>.arrangements.<arrangement>.levers.<lever>.seed
    partC.pairs_needed.<noise>.noise
    partC.pairs_needed.<noise>.arrangement
    partC.pairs_needed.<noise>.offsets_0.471_K
    partC.pairs_needed.<noise>.offsets_0.227_K
    partC.pairs_needed.<noise>.modules
    partC.pairs_needed.<noise>.levers.<lever>.mean_G_0.471
    partC.pairs_needed.<noise>.levers.<lever>.mean_G_0.227
    partC.pairs_needed.<noise>.levers.<lever>.delta
    partC.pairs_needed.<noise>.levers.<lever>.delta_mc_sd
    partC.pairs_needed.<noise>.levers.<lever>.sd_pair_difference
    partC.pairs_needed.<noise>.levers.<lever>.pairs_needed
    partC.pairs_needed.<noise>.levers.<lever>.modules_needed
    partC.pairs_needed.<noise>.levers.<lever>.power_at_n
    partC.pairs_needed.<noise>.levers.<lever>.seed
    partC.measures_52.paper_pct
    partC.measures_52.paper_note
    partC.measures_52.dT_change_K
    partC.measures_52.levers.<lever>.measure_i_change_in_hot_cold_lnL_difference_pct
    partC.measures_52.levers.<lever>.measure_ii_relative_change_in_mean_ageing_rate_pct
    partC.measures_52.levers.<lever>.measure_ii_relative_change_in_mean_ageing_rate_pct_bracket_two_at_each_end
    partC.measures_52.levers.<lever>.measure_ii_relative_change_in_mean_ageing_rate_pct_bracket_one_at_each_end_two_at_the_mean
    partC.measures_52.largest_measure_ii_pct
    partC.measures_52.largest_measure_i_pct
    partC.V7_share.levers_scored
    partC.V7_share.pass_all
    partC.V7_share.max_abs_rel_diff
    partC.V7_share.max_abs_rel_diff_in_mc_sd
    partC.V7_share.failures
    partC.V7_share.note
    partC.V7_share_beside.<noise>.<arrangement>.levers_scored
    partC.V7_share_beside.<noise>.<arrangement>.pass_all
    partC.V7_share_beside.<noise>.<arrangement>.max_abs_rel_diff
    partC.V7_share_beside.<noise>.<arrangement>.max_abs_rel_diff_in_mc_sd
    partC.V7_share_beside.<noise>.<arrangement>.failures
    partC.V7_power.<warm|cold>.pairs
    partC.V7_power.<warm|cold>.experiments
    partC.V7_power.<warm|cold>.simulated_power
    partC.V7_power.<warm|cold>.mc_sd_of_power
    partC.V7_power.<warm|cold>.method
    partC.V7_power.<warm|cold>.workers
    partC.V7_power.<warm|cold>.pair_draws
    partC.V7_power.<warm|cold>.seconds
    partC.V7_power.<warm|cold>.pass_0.75_to_0.85
    partC.V7_power.<warm|cold>.seeds
    partC.V7_power.<warm|cold>.label
    partC.V7_power.<warm|cold>.s_pct_per_K
    partC.V7_power.pass_all
    partC.band_median_labels.<warm|cold>
    partC.part_A_levers_in_band
    partC.seconds
    scorecard.P1.holds
    scorecard.P1.clauses[i].clause
    scorecard.P1.clauses[i].holds
    scorecard.P1.clauses[i].value
    scorecard.P1.clauses[i].rule
    scorecard.P1.note
    scorecard.P1.warm_band_range_pct_per_K
    scorecard.P1.intervals.s1.bootstrap_chi2_pct_per_K.ci95
    scorecard.P1.intervals.s1.bootstrap_chi2_pct_per_K.mc_sd
    scorecard.P1.intervals.s1.stage2_form_z196_pct_per_K
    scorecard.P1.intervals.s1.stage2_form_t3_pct_per_K
    scorecard.P1.intervals.s2.bootstrap_chi2_pct_per_K.ci95
    scorecard.P1.intervals.s2.bootstrap_chi2_pct_per_K.mc_sd
    scorecard.P1.intervals.s2.stage2_form_z196_pct_per_K
    scorecard.P1.intervals.s2.stage2_form_t3_pct_per_K
    scorecard.P2.holds
    scorecard.P2.clauses[i].clause
    scorecard.P2.clauses[i].holds
    scorecard.P2.clauses[i].value.warm_cell
    scorecard.P2.clauses[i].value.cool_cell
    scorecard.P2.clauses[i].value.L_cycles.warm
    scorecard.P2.clauses[i].value.L_cycles.cool
    scorecard.P2.clauses[i].value.scored_form_value_warm
    scorecard.P2.clauses[i].value.scored_form_value_cool
    scorecard.P2.clauses[i].rule
    scorecard.P2.note
    scorecard.P2.intervals.<held pack>.d.ci95
    scorecard.P2.intervals.<held pack>.d.mc_sd
    scorecard.P2.intervals.<held pack>.dL_cycles.ci95
    scorecard.P2.intervals.<held pack>.dL_cycles.mc_sd
    scorecard.P3.holds
    scorecard.P3.clauses[i].clause
    scorecard.P3.clauses[i].holds
    scorecard.P3.clauses[i].value
    scorecard.P3.clauses[i].rule
    scorecard.P3.note
    scorecard.P3.beta_registered_form
    scorecard.P3.beta_interp_beside
    scorecard.P3.intervals.beta.ci95
    scorecard.P3.intervals.beta.mc_sd
    scorecard.P3.intervals.beta_draws_left_out_for_s_b_zero
    scorecard.P4.holds
    scorecard.P4.clauses[i].clause
    scorecard.P4.clauses[i].holds
    scorecard.P4.clauses[i].value
    scorecard.P4.clauses[i].rule
    scorecard.P4.clauses[i].value.scored_form_value_warm
    scorecard.P4.clauses[i].value.scored_form_value_cool
    scorecard.P4.clauses[i].value.warm
    scorecard.P4.clauses[i].value.cool
    scorecard.P4.intervals.<held pack>.share_warm_tot_z196
    scorecard.P4.intervals.<held pack>.share_warm_tot_t3
    scorecard.P4.intervals.<held pack>.d.ci95
    scorecard.P4.intervals.<held pack>.d.mc_sd
    scorecard.P4.intervals.<held pack>.dL_Ah.ci95
    scorecard.P4.intervals.<held pack>.dL_Ah.mc_sd
    scorecard.P4.note
    scorecard.P5.holds
    scorecard.P5.clauses[i].clause
    scorecard.P5.clauses[i].holds
    scorecard.P5.clauses[i].value
    scorecard.P5.clauses[i].rule
    scorecard.P5.note
    scorecard.P5.intervals_fraction.<uniform pack>.ci95
    scorecard.P5.intervals_fraction.<uniform pack>.mc_sd
    scorecard.P5.pair_differences_registered_form_pct.<uniform pack>
    scorecard.P6.holds
    scorecard.P6.clauses[i].clause
    scorecard.P6.clauses[i].holds
    scorecard.P6.clauses[i].value.dT_cell_K
    scorecard.P6.clauses[i].value.ratio
    scorecard.P6.clauses[i].rule
    scorecard.P6.note
    scorecard.P6.beside_h_5_and_25_ratio_over_0.471.h_<5|10|25>
    scorecard.P7.holds
    scorecard.P7.clauses[i].clause
    scorecard.P7.clauses[i].holds
    scorecard.P7.clauses[i].value
    scorecard.P7.clauses[i].rule
    scorecard.P7.clauses[i].value.largest_pct
    scorecard.P7.clauses[i].value.lever
    scorecard.P7.band_medians.<warm|cold>.label
    scorecard.P7.band_medians.<warm|cold>.thermal_share_analytic
    scorecard.P7.band_medians.<warm|cold>.thermal_share_simulated
    scorecard.P7.band_medians.<warm|cold>.thermal_share_simulated_mc_sd
    scorecard.P7.band_medians.<warm|cold>.median_increase_pct_points
    scorecard.P7.band_medians.<warm|cold>.pairs_needed
    scorecard.P7.band_medians.<warm|cold>.delta
    scorecard.P7.band_medians.<warm|cold>.delta_mc_sd
    scorecard.P7.note
    scorecard.fallback_applies
    scorecard.scored_form
    scorecard.verdicts.P1
    scorecard.verdicts.P2
    scorecard.verdicts.P3
    scorecard.verdicts.P4
    scorecard.verdicts.P5
    scorecard.verdicts.P6
    scorecard.verdicts.P7
    scorecard.not_scored
    seconds
    key_count

## The files, frozen

SHA-256 of each file of this folder as committed (this README aside):

| File | Bytes | SHA-256 |
|---|---|---|
| `ind7.py` | 9,361 | `bfb362c8394fca27ac7aceec9e2e39d5c1ee512889c86e92c2b2876a99274719` |
| `ind7_common.py` | 13,099 | `79e5f1dea4fb091392f31e26ad8fedb3d84c502e430b76e7e1d19c4aade3c56d` |
| `ind7_stats.py` | 6,584 | `eac92968f7f40c1ebed5ee0125272db85893988caaabc7a91b9a00193a3494c6` |
| `ind7_partA.py` | 32,825 | `0858771d9c5ee54087bc9a7de363fb079ff0492bb59d817ddb0f5dc4fb77effd` |
| `ind7_partB.py` | 7,308 | `34477e357aea8ad317520601f578f5de09874a353f6e0a273a0ba31be7a63dbf` |
| `ind7_partC.py` | 19,526 | `7637e1fde555c515f635f873f6cbef5e0c48b1d664f2b9b355724b76e93980c2` |
| `ind7_score.py` | 10,618 | `a2d9eab423e5103560c5848682663aa8f8b39bfa1dfb27cc2ecccc8dfb99c8ff` |
| `ind7_selfcheck.py` | 5,787 | `9b20ba763d8a80a084e0a6d8d7d77193965f0b52ec9c68445527a9343d6a6483` |
| `synthetic_test.py` | 48,915 | `5e70575a1089a0db5eb3b67be2f3e927ec81ce9e1ace450c1dc253b510473ccd` |
| `ind7_keylist.py` | 3,776 | `b70c80645547d05d5e986c3f3a7c0d106d4aa0afd57f2e1d64c3799d145a8acf` |
| `ind7_synthetic.json` | 687,970 | `0aa118ecd23a0b47735666545bfbb2327906fb5879e67b68be3f387faa2c28e8` |
| `ind7_selfcheck.json` | 7,498 | `095c8d197b9f5c0f0d3b73d241b1ac4fdff848cc4dee7c06d4098ad14123a450` |
| `FLAGS.md` | 18,736 | `6fad2b6d48620e3251d66420e541c4c365952bceb1e099f650c6a456d1ee1944` |
