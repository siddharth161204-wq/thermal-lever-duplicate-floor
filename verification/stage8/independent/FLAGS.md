# Stage 8, check V2: choices, ambiguities and faults found

Each item says where SPEC.md (or a record it names) leaves a step open or reads two ways, the reading this code
takes, and where it is written in the code. SPEC section 11 (items 1 to 26) now settles these readings for both codes
and is binding; each item it settles is marked "settled by SPEC 11.n", with "changed" where the code was changed to
it. Items F1 to F3 were faults found in the test fixture's planted truth; the fixture has since been fixed for all
three, and the harness now checks the fixture's truth directly and strictly on the plain archive.

## Faults in the fixture's truth against SPEC (fixed in the fixture; kept for the record)

Fixed in `tests/stage8_fixture.py`: the ambient is held steady through the first rest's last twenty minutes (F1), the
discharge currents carry a zero-sum ripple (F2), and the third rest's rises carry a bump that is gone 1,200 s after
the discharge (F3). `ind8_test.py` no longer reports any CONFLICT: on archives `a` and `b` every planted answer of the
truth is checked as a pass or a failure, and the planted faults are run on archive `a`.

**F1 (fixed). Settled for the rises (SPEC 3.4) against the fixture's truth.** `tests/stage8_fixture.py` plants an ambient
that moves as 0.5 sin(2 pi t / 7000) K through the first rest. Over the first rest's last ten minutes the cells' fitted
change (SPEC 3.3, slope times 600 s) comes to about -0.26 K and the ambient's change between the last ten minutes and
the ten before to about -0.24 K, both above tol = 0.05 K. SPEC 3.4 therefore flags 51 of the 54 fixture tests as not
settled for the rises, where the fixture's truth says settled. This code follows SPEC. `ind8_test.py` reports the
difference as a CONFLICT (not a pass and not a fail), and checks the flag instead against the fixture's own planted
series with SPEC 3.4's formula (the planted-formula check), which this code matches in all 54.

**F2 (fixed). Unusable currents (SPEC 4.5) against the fixture's truth.** The fixture plants each cell's current as constant
through the discharge, and makes that constant the channel's smallest value over the whole table. By SPEC 4.5 every
such channel is saturated (all discharge rows at the table's smallest value) and flat (its standard deviation over the
discharge is about 1e-16 A from rounding, against about 1e-18 A over the rest). So SPEC makes 53 of 54 fixture tests
unusable where the truth says usable. This code follows SPEC; the harness reports a CONFLICT and checks that in each
such test every flat or saturated channel is in fact constant through the discharge (standard deviation below
1e-12 A), which holds. The truth's shares, heats and settling times can then only be checked on a variant archive
(see the README) in which the discharge currents carry a zero-sum ripple.

**F3 (fixed). The cooling window cannot be seen in the fixture.** The fixture's third-rest decay is exactly exponential over
the whole of step 6, so the registered (1,200 s), free-end and 600 s fits all return the same tau, and a code that
started the window anywhere would pass. The variant archive adds a decaying bump to step 6 before 1,200 s, so the
three windows differ; on it the fault "window at 600 s" is caught.

## Records and constants

**F4. C.** Settled by SPEC 11.2 (already so). SPEC 6.5 writes C = 54.65 J/K "(`results/posthoc.json`)". The file holds
`time_constants.C_cell_J_per_K` = 54.65464. This code takes the file's value (a relative difference of 8.5e-5 from the
rounded figure, enough to fail SPEC 10.2's 1e-6 if the other code took 54.65). Written to `meta/C_J_per_K`.

**F23. The laptop needs two study records the usage line does not name.** Settled by SPEC 11.1 (already so). SPEC 1.2 matches labels to
`inputs/piombo2024/table5_test_matrix.csv`, and SPEC 4.4 and 8 need `calibration.csv`. `ind8_laptop.py` reads both
from the repository it sits in by default and takes `--table5` and `--calibration` to point elsewhere (for a laptop
without the repository).

**F25. The archive's own size and hash.** Settled by SPEC 11.1 (already so). SPEC 1.1 says MANIFEST.md; the usage given takes one manifest CSV. This
code reads the archive's bytes and SHA-256 from the CSV's first line (`# zip=...; bytes=...; sha256=...`), which
`inputs/piombo2024/manifest_files.csv` carries, and the entries from its rows. Either mismatch exits with code 3 and a
line starting `STOP:` before anything is written.

**F18. --quick.** SPEC names no reduced sizes. `--quick` uses 4,000 modules for the gap and 20,000 for the pairs, and
records `meta/quick`, `meta/n_gap_modules`, `meta/n_pair_modules`. The seeds are unchanged.

## Sections 2 and 3

**F26. Windows.** Settled by SPEC 11.3 (already so). "The last ten minutes": t >= t_end - 600 exactly; "the ten minutes before": t_end - 1200 <= t <=
t_end - 600, so a row at exactly t_end - 600 is in both. Literal.

**F27. Means.** Settled by SPEC 11.4 (already so). Every "mean" not marked "unweighted" is SPEC 2's time-weighted mean, including the module's discharge
mean current for the 1 % tolerance (4.4), the zero (4.2), the threshold of the settling time (4.8, mean of |I'_i|),
V_rest (5.2), and the Part B ambient (7.5). The fitted change (3.3), the scatter (3.5), k, r and the closures (4.3)
are unweighted as written.

**F8. Resolution step (3.2).** Settled by SPEC 11.5 (already so). Distinct values over all of step 1 (not only its last ten minutes). A channel with one
value has no step; the step is the largest of those that have one; if none has, the step is null and tol = 0.05 K.

**F36. The uncorrected rises (3.9)** (settled by SPEC 11.6, already so) are T_i - T_a with no rest correction.

**F28. S_max, U_max** (settled by SPEC 11.6, already so) are row maxima over the discharge, not time-weighted.

## Section 4

**F6. "Any channel" in 4.5** (settled by SPEC 11.7, already so) is read as the four cell channels `CurrentA_Cell_i`, not the module's `CurrentA`: a
module current held constant by the cycler in discharge would make every test unusable.

**F7. Unusable tests** (settled by SPEC 11.7, already so; see A1 below on the throughputs) still carry zero, k, r, the closures, the tolerances and the two flags (4.2 to 4.4 do not depend
on usability); their shares, carriers, throughputs, settling times and heats are null.

**F12. Settling time (4.8).** Settled by SPEC 11.8 (already so). The threshold is a tenth of the time-weighted mean of |I'_i| over the discharge (I'_i, not
k I'_i). The time reported is that of the first row of the final run of below-threshold rows of step 6, less t_e. If
the last row of step 6 is not below, none.

**F29. Shares in a flagged test (4.6):** settled by SPEC 11.9 (already so). c_i = I'_i I_m / sum_j I'_j row by row, integrated by trapezoid, normalised by
their sum. Both tolerances' shares are always written; the registered and 1 % shares differ only where the flags do.

## Section 5

**F9. The OCV curve (5.1).** Settled by SPEC 11.10 (already so). Q is the trapezoidal integral of |CurrentData| over every row from the first selected
row on (rows between selected rows, if any, count), then kept at the selected rows. "The previous row" in "rows whose
Q does not exceed the previous row's are dropped" is read as the last kept row. Whether the selected rows are one
unbroken run is recorded per cell (`curve_contiguous` in cells.csv), not used.

**F10. Q0 (5.2).** Settled by SPEC 11.10 (already so). "U at Q = 0" is the first kept row's U. "Below every U": V_rest < U for every kept row, Q0 =
the last kept Q.

**F11. Which tests get heats.** Settled by SPEC 11.12 (already so). The laptop computes heats for every test with usable currents; the workspace writes
them (and largest heat, rank, Part B) only where the currents are not flagged under the registered tolerance (SPEC 5,
first paragraph). The 1 % variants of P5 and P10 use the tests not flagged under 1 %; for that, Part B is also solved
for NMC tests flagged under the registered tolerance but not under 1 %, and those tests' ratios enter only the 1 %
variant, never a `t/L/...` key.

**F32. Held rows (5.3)** (settled by SPEC 11.11, already so) counts rows with z outside [Q_first, Q_last] of the kept curve.

## Section 6

**F14. The minimisation (6.2).** A log-spaced grid of 4,001 values over [1 s, 1e7 s] finds the basin of the smallest
sum of squares; the root of the derivative of the profile sum of squares in tau (sum of r e s with A, and c in the
free fit, at their least-squares values) is then found with `scipy.optimize.brentq` in the two neighbouring grid
intervals to a relative tolerance of 1e-14. A basin narrower than one grid step could be missed; on the fixtures the
grid point and the root agree to the precision SPEC asks.

**F13. Disagreement (6.5).** Settled by SPEC 11.13 (already so). Pairs are compared only where both fits have a tau and an interval; the flag is null if no
pair can be compared. With exactly exponential data the half-widths are near zero, so any difference in tau reads as
disagreement (this is the case for all variant cells).

**F33. Minimum rows for a fit.** Settled by SPEC 11.13 (already so). A window with fewer than p + 1 rows gives no fit (a df of zero would give no
interval).

## Section 7

**F5. Part B's field.** Settled by SPEC 11.14 (changed). `SteadyCell.solve` returns `dT_cell_K` and no field. The
field is restated from the cell's own operators (Newton with conjugate gradients on the same matrices, as
`a0_working.part_b` restates it) and the run stops unless its hottest less coolest node equals solve's `dT_cell_K` to
1e-9 K. D_in is now the restated field's hottest less coolest node, as 11.14 writes it (it was solve's own number;
the two agree to 1e-9 K by the check). `ind8.py`, `partb_one`. m_i = the
volume-weighted mean less the plain mean of the nodes on the outer radius at the height nearest mid-height.

**F15. Part B beside variants.** Settled by SPEC 11.14 (changed). For a test with any cell whose fits disagree, ratios
1 and 2 are also written with EVERY LG cell of the test at its own free-end h (`partB/ratio1_free`, `ratio2_free`)
and at its own 600 s h (`ratio1_600`, `ratio2_600`), whether or not that cell's own fits disagree. (The code before
kept the cells whose fits agree at the registered h.) A cell without that fit's h makes that variant's ratios null.
Per-cell `h_free_W_m2K` and `h_600_W_m2K` are written. `ind8.py`, `run`, Part B block.

**F16. Ratio 2** (settled by SPEC 11.14, already so) is null where the range of d_i is zero. `B/median_h_25C` is the median h over the NMC tests at 25 °C
used for the beside check.

**F17. Part C statistics.** Settled by SPEC 11.15 (already so). Medians and 95th percentiles are numpy's defaults (linear interpolation). The gap
arrays are Stage 7's `gap` on modules by cells as Stage 7 returns them; the simulated share's mean of squares is over
every module and cell of the gap draws.

**F30. Whose heat (7.3).** Settled by SPEC 11.16 (already so; where no test has heats, the b keys are now written
null rather than left out). `tests` counts the tests with heats; `median_rank` is the median of the per-test rank
correlations over the tests where it is defined. The test levels enter as one indicator per test; b's interval uses
the fit's df.

**F31. Share spread means (7.4)** (settled by SPEC 11.16, already so) are over the usable tests at each level (flagged tests included, with their scaled
shares), under each tolerance.

**F37. Spearman "no spread"** (settled by SPEC 11.16, already so) means all four values equal (to the bit).

**F38. Factorial on the settled set.** Settled by SPEC 11.16 (already so). An effect that the settled subset cannot estimate (its contrast not in the row
space of the design) is null, with its se and interval.

**F19. Scorecard parts.** Settled by SPEC 11.17 (already so: every key and field 11.17 lists is written under that
name; the extra fields `P/1/a/count`, `P/1/a/of`, `P/10/<a|b>/count` and `P/7/mixed/position2`, `position4` are kept
beside them). This code writes:
P1 `a` (S_mean below its upper limit at each ambient, with `a_T10`, `a_T25`, `a_T40`), `b`, `c`; P2 and P3 `a`
(order) and `b` (ratio), with the three means under `mean/`; P4 `a` (count, of, threshold 27); P5 `a` (warmest
equals largest heat, chance) and `b` (b_own and its interval); P6 `a`, `b`; P7 `a` plus `mixed` (reported, not
scored); P8 `a`; P9 `a` (value, count, none); P10 `a`, `b`; P11 `a`, `b`, `c` plus counts at each ambient. A
prediction's verdict is null if any part cannot be judged.

**F20. Settled variants.** Settled by SPEC 11.18 and 11.25 (changed for 11.25). A P1 clause whose test is not settled
now has a null verdict but still carries its value (and P1 `a` its count and of); the code before wrote the value
null. `ind8.py`, `scorecard`, P1 block. P1 to P4 use settled for the spread, the rest settled for the rises. A P1 clause whose test
is not settled is null. P4's threshold stays 27 in the settled variant (D131 writes it as a count). In P11 only the
settled modules are judged.

**F21. P7's set** (settled by SPEC 11.17, already so) is the tests whose aged cells (Table 5) are exactly one, in position 4; the mixed tests (aged cells
in positions 2 and 4) are reported beside with a chance count at p = 1/2. The verdict holds when the count is below
the chance count.

**F22. P2 (a) and P3 (a)** (settled by SPEC 11.17, already so) are read as strict orders of the three level means.

**F34. Variants written.** Settled by SPEC 11.18 (already so). `Pbeside/settled/`, `Pbeside/test32_unaged/` (P7), `Pbeside/tol_1pct/` (P5, P8, P10),
`Pbeside/discharge/` (d_i in place of c_i for "warmest": P5, P7, P8), `Pbeside/unflagged/` (P8 on tests not flagged
under the registered tolerance).

## Section 8

**F35. Raw sheet.** Settled by SPEC 11.19 (already so). The sheet named `Data` is found through the workbook's relationships; empty cells read as NaN; a
row count or time mismatch is reported as the test's status and stops nothing. The rms is written for every cell i,
channel j, form and sign (64 a test); scoring nothing.

## Readings added by SPEC 11

**F39. The ambient change (11.20).** Already so: `ambient_change_K` is signed, the time-weighted mean of T_a over the
first rest's last ten minutes less that over the ten minutes before; settling compares its absolute value with tol.
`ind8_laptop.py`, `temperatures`. Now checked against the planted series (test 17's step gives a negative change).

**F40. Settling comparisons (11.21).** Already so: |fitted change| <= tol + 1e-9 K, |ambient change| <= tol + 1e-9 K
and (largest less smallest fitted change) <= tol + 1e-9 K. `ind8_laptop.py`, `temperatures`.

**F41. Saturated (4.5, 11.22).** Already so: the discharge rows at which the file's value equals the channel's largest
or its smallest value over the whole table, counted together, against a tenth of the discharge's rows.
`ind8_laptop.py`, `currents`.

**F42. The analytic share (11.23).** Already so: a = (s / 100)^2 v_T, share = a / (a + sd_e^2 / 2). `ind8.py`,
`partc_test`.

**F43. The median of six (11.24).** Changed in form: a function `median6` in `ind8.py` now writes
`C/median6/T<T>_R<r>/<share_analytic|median_gap_diff_points|pairs_needed>` by sorting with a null after every
number and taking the mean of the third and fourth, null if either is null (the code before reached the same number
through `math.inf`). Each band lever's `modules_needed` = 2 `pairs_needed`, null where that is null (already so).

**F44. Clauses a variant cannot judge (11.25).** See F20 (changed).

**F45. Stage 7's inside difference (11.26).** Changed: `B/stage7_dT_K` is now written, read from
`results/stage7_partB.json` (`registered/dT_cell_K`) rather than a constant in the code; `B/check_stage7_dT_K` is kept
beside it with the same value. `ind8.py`, `run`, Part B block.

## Where SPEC 11 still leaves a choice (reported, not guessed)

**A1. Throughputs in a test with unusable currents (11.7).** 11.7 lists what such a test still carries (zeros, k, r,
closures, tolerances, the two flags) and what is null (shares, carriers, settling times, heats); `throughput_Ah`
(4.6, a section-9 key) is in neither list. Reading 1: null, as part of the shares (4.5: "no shares"); this code's
reading, unchanged from before. Reading 2: written, since 4.6's throughput is k I'_i integrated and needs nothing that
is unusable.

**A2. P10's `of` (11.17).** 11.17 writes P10 `a` and `b` as (value the median, of) with no count. Reading 1: `of` =
the tests in the rule (NMC, usable, not flagged under the tolerance), as `of` means in P4, P5, P7 and P8; this code's
reading, unchanged, with `count` beside it = the tests that have the ratio (those whose median is taken). Reading 2:
`of` = the number of ratios the median is taken over. The two differ only where a test in the rule lacks the ratio
(a cell without h, or, for ratio 2, a zero range of the d_i).

## Not implementable as written

All four items formerly here are now settled: SPEC 1.1's MANIFEST.md check by 11.1 (F25), SPEC 7.5's field by 11.14
(F5), C by 11.2 (F4), and the fixture's truth by the fixture's fix (F1 to F3).
