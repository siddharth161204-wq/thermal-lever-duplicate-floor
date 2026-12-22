# Stage 9, the independent recomputation: choices and readings

Every place where `verification/stage9/SPEC.md`, the entries D150 to D159 and `predictions_stage9.md` left a choice, read
two ways or disagree, with the reading `ind9_laptop.py` and `ind9.py` took. "Can strike" marks a reading that, taken the
other way by the other code, would show as a difference under SPEC 8.

## A. To settle before the freeze: contradictions, and readings that can strike

A1. Suffixes of the scorecard's keys (SPEC 6, 7). SPEC gives "(count)" and "(value)" and never the ending. Read as Stage
8's SPEC 9: `/count`, `/of`, `/value`, `/verdict`; for P7 and P9 also `/module` and `/window`. So
`P/5/loaded/count`, `P/9/widest/value`, `P/8/b/N/value`. Can strike, or leave the whole scorecard uncompared (8.7).

A2. The window's name in the variant `module_weight` (6.11). "throughput_module in place of throughput_own" does not say
whether the key keeps the replaced window's name. Taken: the window's true name, in the keys
(`Pbeside/module_weight/5/throughput_module/count`) and in P9's `window`. The other reading keeps `throughput_own`.
P9's `window` can strike; the rest would be listed and not compared.

A3. Which verdict keys exist (6.10). "Each clause P/<n>/<clause>/verdict": for P1 the parts are `a_nine`, `a_54`, ... and
the clauses of D159 are (a), (b). Written: both, `P/1/a_nine/verdict` and `P/1/a/verdict`. The clauses per prediction are
P1 to P4 a, b; P5 the five windows D159 names (`P/5/<window>/verdict`; none for the cycle and the discharge); P6 a, b, c;
P7 a, b, c, d; P8 a (each case `P/8/a/<label>/<window>/verdict` and `P/8/a/verdict`), b (`b/N/verdict`,
`b/smallest_ratio/verdict`, `b/verdict`); P9 a, b. P4's windows and P7's windows carry no verdict of their own.

A4. A clause without a verdict beside a failed one. D159 (4): "a prediction with such a clause and no failed one has none",
so a failed clause decides. Stage 8's SPEC 11.17 has the opposite (one null part, null prediction), and Stage 9's SPEC
does not say that it departs from it. D159 (4) is taken, at the prediction and at a clause made of parts. Can strike.

A5. P8 (b) and nulls. SPEC 6.8: a null ratio "counts as at least 50"; D159 (4): a clause that cannot be judged has no
verdict. SPEC is taken. But SPEC 5.3 makes the ratio null in two cases: no number of pairs suffices (then "at least 50"
is right) and N null (v_T = 0, where neither design is defined). SPEC's sentence covers both, so both count as at least
50 here; if all nine were null the value is null and the clause holds. The number of nulls is written as
`P/8/b/smallest_ratio/nulls`. A null N of the module at 10 °C and 3 mOhm gives a null verdict for `b/N`.

A6. SPEC 8.2 allows N to differ by one but not what is made from it. At N = 6 against 7, `modules_ratio` differs by 14 %
(its limit is 1e-3), `power_formula` by far more than 1e-8 and `power_simulated` by about 0.05, so a difference 8.2
passes would strike three times elsewhere. The same holds for `pairs_needed_mcse` where the pairs are few (65 or 66), and
`clause_pairs` is exact while the pairs may differ by one at 1,000. Proposed: where N (or the pairs) differs within 8.2,
the numbers made from it are listed and not compared. Nothing in the codes depends on this.

A7. "Every prediction" beside. The predictions file's last section says every prediction is reported without the rest
correction, without the unsettled tests and with the module's weight. SPEC 6.11 leaves P8 out of all three. SPEC is
taken: no `Pbeside/.../8/...`. P8 (b) could be formed for the settled set and the module's weight from numbers already
made, and uncorrected too; P8 (a) uncorrected would need powers that SPEC 5.2 does not simulate. The predictions file
should not be contradicted silently.

A8. The intervals of the shares. The same section promises "the intervals of every share from D152; every lever of the
band". SPEC 4.2 gives `share_lo`, `share_hi` only at the median and the pack lever and only at the point floor. SPEC is
taken; since v_lo and v_hi are written, the rest can be made from them.

A9. P9 (a) names a number. D159: "the widest share stays the discharge's 28.72 %". SPEC 6.9 judges only the module and the
window. SPEC is taken: the value is not tested (in the registered set 2.7 makes it so anyway). In the variant
`uncorrected`, where that share is 14.86 % (D155 (2)), the clause can therefore "hold" though the share is not 28.72 %.

A10. `throughput_own` in a test that takes the module's weight (3.1): "takes throughput_module's values". Read as all of
them: the four means, `effective_s` and `rest_part`. The other reading keeps the own current's `rest_part` where the test
is only flagged. By D150 (5) no real test is flagged or unusable, so it can strike only on the made-up archive.

A11. `of`. SPEC names it only for the variant `settled`. Written beside every count, beside the two medians (P2 a, P3 a:
the tests in the median) and beside each `P/7/<window>` (the modules the largest is taken over); not for P8 and P9. If
the other code writes `P/9/.../of`, it is listed.

A12. The variant `settled` "without verdicts": no verdict key is written at all, not even null. "P4 (b) included" is read
as: P4 (b)'s counts are among those reported.

A13. The settled set holds 24 of the 54 tests and only three of the nine modules (M1_NMC_Unaged_R0_T10, _R0_T40 and
_R3_T40, from Stage 8's committed `tests.csv`), and not the module at 10 °C and 3 mOhm on which P4, P6, P7 and P9 turn.
Not a reading, but it should be said wherever that variant is quoted. With no module in the set the largest and smallest
are null.

A14. A test's ratio that has no denominator (v_T of the discharge or of the cycle exactly zero) in P2 (a), P3 (a): the
median's value and its verdict are null. SPEC says nothing. It cannot arise from readings with scatter.

A15. `meta/` keys. Both codes will write some; SPEC 7 names none and 8 does not leave them out. Mine all begin `meta/`
(quick, replicate, modules_gap, modules_pairs, experiments, workers, stage8_check, stage8_worst_K, python, numpy, scipy,
seconds). The comparison should skip that prefix.

A16. Replicates and D156 (7). SPEC 8.3 appends r to a seed as its last index; D156 (7) allows, for the within-module
experiments, "a further last index for each part of a split run". A split run's part 1 and replicate 1 would then share a
seed. This code never splits a run, so r is the only further index here; it is appended to the power check's seeds too.

A17. P8 (a) is worded by N in D159 ("the three cases that need 113, 17,270 and 644 modules") and by module and window in
SPEC. SPEC is taken: the rule 0.80 to 0.90 belongs to M1_NMC_Unaged_R3_T10 over the discharge whatever N comes out. The N
used is written as `P/8/a/<label>/<window>/N`. The four N come out as 113, 17,270, 6 and 644 from Stage 8's committed
means with this code.

## B. Readings with little room, stated for the record

B1. `clause_share` under `sim/F/j/` uses the analytic share at v_T (D131 (5), D159), not the simulated one.

B2. `rest_part` is one number: the integrals over steps 4 and 6 added. The one-second gaps between steps belong to the
run's integral and to neither rest, as 2.4 says.

B3. `t/L/W/length_s` for the two weighted windows is the length of the run 2-8, the cycle's. `effective_s` and
`rest_part` are written for those two windows only.

B4. The error's second term. D152 (1) writes mean(s_i^2) times one bracket with one T_eff; SPEC 3.3 has the bracket inside
the mean with each cell's own T_i. They differ only under the cell's own current. SPEC is taken.

B5. s_i, F and the settled flags are the same for the corrected and the uncorrected means; F is made from corrected rises
(Stage 8's SPEC 3.8) in both.

B6. Medians: the middle two averaged (P2, P3; numpy's median for the gaps, Stage 8's SPEC 11.15).

B7. "Largest" and "smallest" in P7 and P9: a tie goes to the first in the order of windows of SPEC 4.5 and, within a
window, of modules 0, 1, 3 mOhm by 10, 25, 40 °C. SPEC gives no rule. The tie rule of 1e-12 is used for the warmest cell
only.

B8. P2 (b): "the same and not null": a tie over either window counts as no.

B9. P6 (a) "unchanged" is equality of counts; (b) runs over the seven windows; (c) is read as nine of nine.

B10. `power_simulated` is written for all 144 cases of 5.2, null where N is null or above 20,000. It is not written
elsewhere.

B11. The noncentral t: scipy's `nct.sf(tc) + nct.cdf(-tc)`. Where scipy's lower tail is nan it is taken as zero if
Phi(-nc) < 1e-12, else the run stops (as Stage 4's `power_t` does). SPEC does not name the routine; checked here against
a quadrature over the chi-square to 1e-7.

B12. The power check uses the closed form of the regression: a constant for each module takes out its mean, so the slope
is sum(o y) / (N sum o^2) and the residual sum follows. Checked against least squares with a column for each module.

B13. "|t| exceeds the critical value" is strict; so are P1's order, P2 (a), P3 (b), P4, P7 (a), P9 (b). Ends count in P3
(a), P5, P7 (b) to (d), P8, P9 (a).

B14. Exit codes. SPEC 1.1 fixes 3 for a mismatch with the manifest. The stops of the definitions (test time that
decreases, a step in pieces, steps out of the file's order, a value that is not finite, not 54 files, a label not in
Table 5) print `STOP:` and exit with code 2, as in Stage 8's independent code, with nothing written. The workspace's
stops (2.7 among them), for which SPEC gives no code, exit with 3.

B15. Only the 54 processed files must be in the manifest. Stage 8's independent code stopped for any entry of the zip
that is missing there; here the others are neither read nor judged ("Nothing else of the archive is read").

B16. `table5_test_matrix.csv` and `calibration.csv` have no hash in SPEC to be checked against. Their SHA-256, the
manifest's, this code's and `ind8_laptop.py`'s are written to `ind9_run.json`.

B17. "Before anything else is read" (1.1): the manifest is read first, since it holds the hash.

B18. Steps, temperatures and currents are Stage 8's independent functions, imported unchanged, so the readings of Stage
8's SPEC 11 carry over (the zeros are time-weighted means, "flat" and "saturated" are of the four cell channels). Two
tests are added: every value finite, and the eight steps one after another. The import needs scipy on the laptop.

B19. Chance counts (8.6): SPEC 6 and 7 ask for none, and none is written.

B20. SPEC's first line places it in D160, which DECISIONS.md does not hold yet.

## C. Keys written beyond SPEC 7

`t/L/number`; `P/1/<part>/verdict`; `P/2/a/of`, `P/3/a/of`, `P/7/<window>/of`; `P/8/a/<label>/<window>/N`;
`P/8/b/smallest_ratio/nulls`; `meta/...`.
