# Stage 8: state

Branch `stage8`, built on `main` at `547084d` (v1.6.0). Predictions `abfe6f7`, pushed at 11:53:10 UTC on 17 December 2026 before any outcome was opened; both codes frozen at `d76e179`, pushed at 14:48:09 UTC the same day; the archive read once, on the author's laptop, on 18 December 2026. Nothing is merged, tagged, released or archived.

## Results

| Ambient and resistance | Mean S_mean of 6 tests (K) | Tests with S_mean > 3 F | Registered NMC module: thermal share at the band's median | Median gap raised by (points) | Pairs for 5 % and 80 % power |
|--|--|--|--|--|--|
| 10 C, 0 mOhm | 0.472 | 2 of 6 | 0.47 % | 0.039 | 298,992 |
| 10 C, 1 mOhm | 0.920 | 4 of 6 | 0.90 % | 0.064 | 82,784 |
| 10 C, 3 mOhm | 1.641 | 6 of 6 | 1.73 % | 0.123 | 22,920 |
| 25 C, 0 mOhm | 0.532 | 2 of 6 | 0.27 % | 0.021 | 905,431 |
| 25 C, 1 mOhm | 0.810 | 4 of 6 | 0.011 % | 0.002 | 644,410,725 |
| 25 C, 3 mOhm | 1.307 | 6 of 6 | 0.13 % | 0.012 | 3,513,051 |
| 40 C, 0 mOhm | 0.484 | 3 of 6 | 0.079 % | 0.004 | 9,909,891 |
| 40 C, 1 mOhm | 0.725 | 3 of 6 | 0.10 % | 0.008 | 5,915,906 |
| 40 C, 3 mOhm | 1.145 | 5 of 6 | 0.064 % | 0.003 | 14,438,956 |

Beside, at Stage 7's simulated 0.471 C: 0.52 and 3.83 % of the variance, +0.04 and +0.27 points, 409,511 and 8,234 pairs at the warm and the cold median. The rest floor F is 0.141 to 0.268 K. Whose heat: 0.155 K per kJ of a cell's own heat (95 %: 0.093 to 0.217), 0.013 K per kJ of its neighbours' (-0.005 to +0.031). Part B: median h 15.75 W/(m2 K) over 63 LG M50T cells; inside one cell a median 0.638 K; ratio 1 0.761, ratio 2 1.020; Stage 7's 0.524 K changes by 0.09 %.

## Predictions

| | Verdict | Found |
|--|--|--|
| P1 | Held | S_mean 0.380, 0.818 and 0.498 K; S_max at 25 C 1.995 K |
| P2 | Held | 1.011, 0.883 and 0.785 K at 10, 25 and 40 C; factor 1.288 |
| P3 | Held | 0.496, 0.818 and 1.364 K at 0, 1 and 3 mOhm; ratio 2.750 |
| P4 | Held | 35 of 54 (at least 27) |
| P5 | Held | 22 of 54 (chance 20); 0.155 K per kJ |
| P6 | Held | +0.032 K at 0 mOhm; -0.014 K at 3 mOhm |
| P7 | Held | 3 of 19 (fewer than 9) |
| P8 | Held | 20 of 54 (chance 20) |
| P9 | Held | 15.75 W/(m2 K) |
| P10 | Held | 0.761; 1.020 |
| P11 | Held | 9, 9 and 9 of 9 modules |

Beside, unscored: without the tests unsettled for the rises, P8 fails (8 of 24 against a chance count of 11); every other variant holds. Of the five unscored expectations, three held and two failed: the spread of the shares does not rise with the resistance (0.0134, 0.0125 and 0.0221), and the variants do not leave every verdict unchanged.

## Three sentences

Four cells in parallel sit 0.47 to 1.64 K apart on average over a discharge, mostly by the resistance between them (+0.868 K from 0 to 3 mOhm) and less as the ambient warms (-0.226 K from 10 to 40 C), and a cell's rise follows its own heat, 0.155 K per kJ, not its neighbours', 0.013 K per kJ. A surface thermocouple understates its cell's mean by a median 0.267 K and holds 0.638 K inside the cell out of sight, but the spread between the cells' mean temperatures is 1.020 times the spread between their surfaces. Against the Geslin floor the measured spread carries 0.011 to 1.73 % of the variance of log lifetime within a registered module and raises its median first-to-last gap of 4.8 % by at most 0.12 points, with 22,920 to 644,410,725 pairs of modules needed to see it; only the cold band's largest lever passes 5 %.

## Limits

Each condition was run once, so no significance is claimed and the factorial's effects are judged against its own interactions. A spread below about three times the floor, 0.42 to 0.80 K, is not resolved, and the floor may hold a remainder of the discharge's spread (D129 (4)). The loss coefficient holds the neighbours and the holder as well as the air. The heats rest on each cell's C/20 curve, held at its end for 70 cells in 19 tests, where all 18 negative heats are (post hoc, D134), and on the ladder's circuit for the cells' voltages, to which the heats at 3 mOhm are sensitive (1.40 to 4.44 kJ per cell). The aged cell's age and place cannot be told apart. Part C's levers come from other cells and from differences held for a whole life, and the spread is one cycle's on cells early in life; the band is the answer, not one lever. The independent recomputation differs in one unscored number (a strike, D133 (5)).

## What remains for the author

Reading the branch and deciding whether it merges, whether a version is tagged and released, and whether it is archived; none of these has been done. The README's archive line and the citation files still name v1.6.0. The note's Stage 8 lines are in `note/thermal_lever_note.md`, but its PDF was not rendered again, since the workspace has no Chromium: `note/thermal_lever_note.pdf` still holds Stages 1 to 7, and `./render_note.sh` in `note/` renders it with Stage 8. The independent recomputation's one difference is recorded as a first strike and not repaired; a second strike on that comparison would stop the work.
