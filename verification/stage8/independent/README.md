# Stage 8, check V2: the independent recomputation

Written apart from the study's own Stage 8 code, from `verification/stage8/SPEC.md` and the records it names. Nothing
here has been run on the real dataset: no file of it is on the machine where this was written and tested.

## Files

- `ind8_laptop.py`: the part that runs where the archive is (SPEC sections 1 to 6 and 8). Standard library, numpy and
  scipy only (CPython 3.13). Checks the archive and every entry against the manifest (exit code 3 and a line starting
  `STOP:` on a mismatch, nothing written), reads every entry straight from the zip in memory, decodes the MAT-files'
  subsystem with its own reader (compressed or not), reads `OCVDis_<cell>.mat` with `scipy.io.loadmat`, reads the
  raw workbooks' sheet `Data` with the standard library, and writes derived numbers only: `laptop.json` (the numbers
  the workspace part reads), `tests.csv` (one row a test), `cells.csv` (one row a cell a test), `raw_check.csv` (the
  check of the currents, 64 rms a test) and `run.json` (hashes, counts, time). At most 4 worker processes.
- `ind8.py`: the workspace part (SPEC sections 5 to 7 and 9). Reads the laptop folder and the study's records, runs
  the factorial, whose heat, the currents' spreads, Part B (Stage 1's `SteadyCell(1.0).solve`, unchanged), Part C
  (Stage 7's `draws`, `noise_from`, `gap` and Stage 4's `n_required`, unchanged, with SPEC 7.6's seeds) and the
  scorecard with its variants, and writes one flat JSON file with SPEC 9's keys (and more, see FLAGS.md). At most 4
  worker processes, one BLAS thread each.
- `ind8_test.py`: the tests on the made-up archive of `tests/stage8_fixture.py` (see below).
- `FLAGS.md`: every choice and ambiguity, with the faults found in the fixture's truth.

## What was read, and what was not

Read: `verification/stage8/SPEC.md`; DECISIONS.md D57, D107, D115 to D131; `predictions_stage8.md`;
`tests/stage8_fixture.py`, `tests/stage8_a0_synthetic.py`; `inputs/piombo2024/*`;
`results/stage8_a0_ambient_calibration/calibration.csv`, `results/stage7_partC_levers.csv`,
`results/stage7_partB.json`, `results/posthoc.json`, `inputs/floor.json`; `src/resolved_cell_steady.py`
(SteadyCell), `src/thermal_lever.py` (A_OUTER), `src/stage4/experiment.py` (n_required), `src/stage5/s5_inputs.py`
(noise), `src/stage7/s7_partC.py` (draws, noise_from, gap, and the imports they need), `src/stage8/a0_working.py`
(part_b only).

Not read: anything else under `src/stage8/`, anything under `verification/stage8/` but SPEC.md and this folder,
anything under `verification/stage7/`, anything else of `src/stage7/`, and nothing under `/home/user/work/repo`.

## How to run

Where the archive is (the two study records default to this repository's copies):

    python -I verification/stage8/independent/ind8_laptop.py --archive ZIP --manifest MANIFEST_CSV --out DIR \
        [--table5 inputs/piombo2024/table5_test_matrix.csv] \
        [--calibration results/stage8_a0_ambient_calibration/calibration.csv] [--workers 4]

In the workspace:

    python -I verification/stage8/independent/ind8.py --laptop DIR --out RESULTS.json [--quick] [--replicate r]

`--quick` cuts Part C to 4,000 modules for the gap and 20,000 for the pairs and is recorded in `meta/quick`.
`--replicate r` (r = 1 to 20) uses SPEC 10.5's seeds `[20261217, 90000 + 1000 r + j, t]` and
`[20261217, 190000 + 1000 r + j, t]`. `--no-partb` skips the finite elements; it is for the fault runs only and is
recorded in `meta/partB_run`.

The tests:

    python3 -I verification/stage8/independent/ind8_test.py [--work DIR] [--skip-raw] [--variant] [--faults]

## The tests

`ind8_test.py` builds the fixture's archives with `tests/stage8_fixture.py` (as fixed for FLAGS.md F1 to F3), runs
both parts on each (the workspace part with `--quick`), and checks every planted answer of the fixture's truth
strictly, to 1e-6 relative (no CONFLICT is allowed any longer):

- `a`: the fixture as written, without raw files;
- `b`: the same with raw files (the check of SPEC 8: rows and times, and the planted conversion, line form, sign plus,
  channel j = i, at rms below 1e-9 A);
- `v` (only with `--variant`): the earlier variant archive, now an extra; the fixture carries its own steady ambient,
  ripple and bump.

It also checks: the planted signed ambient change and fitted changes (SPEC 3.3, 11.20) from the fixture's own series;
that the rises are flagged exactly in the planted DRIFT_ONE, DRIFT_ALL and AMB_STEP tests and the currents unusable
exactly in CLIPPED; SPEC 11.2 (C as stored), 11.14 (the beside ratios written where a cell's fits disagree), 11.24
(every `C/median6/...` key against its own median of six, and `modules_needed` = 2 `pairs_needed`), 11.25 (P1's
clauses in the settled variant carry their values) and 11.26 (`B/stage7_dT_K`); the factorial on the planted S_target
with test 32 unaged (the planted effects returned to 1e-9, df 28); unusable and flagged tests (no shares, heats or
settling where unusable; heats and Part B absent where flagged under the registered tolerance; the sets of P5, P8,
whose heat and P7); the manifest stops (a changed entry and a changed archive both exit with code 3 and `STOP:`,
nothing written); the MAT reader on compressed and uncompressed files and on integer columns; and SPEC 11.22 on a
made-up table (a channel at the table's largest value on 6 % of the discharge's rows and at its smallest on another
6 % is saturated), which the fixture cannot test because its clipped channel is also flat.

### Results (17 December 2026, after SPEC 11)

With raw files and the planted faults (`--work /tmp/ind8v3/work --faults`, 659 s in all):

    archive a: built in 2.0 s, laptop part 10.5 s, workspace part (--quick) 247.0 s
      [a] 2743 checks passed, 0 failed
    archive b: built in 13.7 s, laptop part 17.5 s, workspace part (--quick) 256.9 s
      [b] 2796 checks passed, 0 failed
      [factorial] 8 checks passed, 0 failed
      [manifest] 3 checks passed, 0 failed
      [mat] 2 checks passed, 0 failed
      [units] 1 checks passed, 0 failed
    baseline (unchanged code, same run as the faults): 0 checks fail
    faults caught: 6 of 6
    ALL CHECKS PASSED

### The planted faults

Each fault is planted alone in a copy of `ind8_laptop.py` (the file itself is never changed), both parts are run on
archive `a` (workspace with `--quick --no-partb`), the fixture checks and the unit check are applied, and the copy is
removed; `__pycache__` is cleared before each run. A baseline run of the unchanged code through the same path fails
no check; a fault is caught when a check fails that the baseline passes.

| Fault | Checks failed (of 2744) | First failing checks |
| --- | --- | --- |
| The mean not weighted by time (plain mean of the rows) | 284 | rest floor F, cycle-mean rises (e.g. F 0.158427 against 0.158413) |
| The current's sign not flipped (I = CurrentA) | 266 | the zeros, k (-1.0057 against 1.0057) |
| The cooling window started at 600 s, not 1,200 s | 298 | time constants (e.g. 1786.8 s against 1810.7 s) |
| The rails' currents summed from cell 1 (J_k = I_1 + ... + I_k) | 200 | heats (e.g. 0.160531 kJ against 0.158836 kJ) |
| The ambient change written unsigned (SPEC 11.20) | 1 | test 17's ambient change (0.199167 against -0.199167) |
| Saturated counted at the largest value only (SPEC 11.22) | 1 | the unit check of 11.22 |

## Runtimes

Measured on this machine (4 workers, one BLAS thread each) on the fixtures' 54 tests, which are shorter than the real
ones:

- laptop part: 10 to 11 s without raw files, 15 to 18 s with them. The real archive is 758 MB; the time there will be
  set by reading and hashing it and by the raw workbooks, and has not been measured.
- workspace part with `--quick`: about 240 to 260 s on the fixture, nearly all of it Part B's finite elements (since
  SPEC 11.14, three fits' h for every LG cell of a test in which any cell's fits disagree, each a solve and a restated
  field, about 2.5 s each on one thread). Part C's time depends only on the 54 tests and their levers; Part B's grows
  with the number of LG cells with an h and with how many tests have a disagreement.
