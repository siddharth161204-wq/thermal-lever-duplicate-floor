# Stage 9: the independent recomputation

Written apart from the study's own Stage 9 code, from `verification/stage9/SPEC.md` and the records it names. Nothing here
has been run on the dataset: no file of it is on the machine where this was written and tested.

## Files

- `ind9_laptop.py`: SPEC sections 1 and 2, where the archive is. It imports Stage 8's independent code
  (`verification/stage8/independent/ind8_laptop.py`, frozen, unchanged) for the archive's reader, the manifest check, the
  steps, the temperatures and the currents, from its own folder or from its place in the repository, and needs numpy and,
  through it, scipy. Writes `ind9_tests.csv`, `ind9_cells.csv`, `ind9_windows.csv` and `ind9_run.json`, derived numbers
  only, after all 54 files have been read.
- `ind9.py`: SPEC sections 3 to 7, in the workspace. Writes one flat JSON file.
- `ind9_test.py`: the tests, on the made-up archive of `tests/stage8_fixture.py`.
- `FLAGS.md`: every choice and reading.

## What was read, and what was not

Read: `verification/stage9/SPEC.md`; `verification/stage8/SPEC.md`; DECISIONS.md D107, D117, D118, D126, D131 and D150 to
D159; `predictions_stage9.md`; `verification/stage8/independent/ind8_laptop.py`, part of `ind8.py` and its README;
`tests/stage8_fixture.py`; `src/stage4/experiment.py` (`n_required`, `power_t`), `src/stage5/s5_inputs.py` (`noise`),
`src/stage7/s7_partC.py` (`draws`, `gap`); `results/stage9_floor.json`, `results/stage7_partC_levers.csv`,
`results/stage8_laptop/main/cells.csv` and `tests.csv`, `inputs/piombo2024/`, the calibration table.

Not read: anything of the study's Stage 9 code, its tests or its results other than `stage9_floor.json`; Stage 8's main
code; `results/stage8_laptop/main/figure_series.csv`; any file of the dataset. No power of a registered module was
simulated.

## How to run

Where the archive is, with `ind9_laptop.py` and `ind8_laptop.py` in one folder (one process, one thread):

    python -I ind9_laptop.py --archive ZIP --manifest manifest_files.csv --table5 table5_test_matrix.csv \
        --calibration calibration.csv --out DIR

In the workspace:

    python -I verification/stage9/independent/ind9.py --laptop DIR --out RESULTS.json --workers 4 \
        [--quick] [--replicate r] [--no-stage8-check]

The tests, about 45 s with two processes:

    python -I verification/stage9/independent/ind9_test.py [--work NEW_DIR] [--workers 2]

## Results of the tests (22 December 2026)

10,191 checks, none failed, in 45 s: 9,067 on the laptop part (all 54 made-up tests and eight windows, against closed
forms and integrals of what was planted), 10 on the four stops, 92 on the arithmetic (among them D155's shares and counts
and D156 (6)'s N and pairs, made again from Stage 8's committed means), 122 on the scorecard's rules at their edges, 92 on
a quick run's keys and counts, 791 on five tests' columns without the archive, and 17 planted faults, each caught.

Times on the made-up archive: the laptop part 1.5 s; the workspace part 20 s with `--quick` and 428 s in full, both with
two processes. With four it was not run; the time of the full run should be about half, and grows with the N of the power
check (about 21 s of one process for a case at N = 17,000).
