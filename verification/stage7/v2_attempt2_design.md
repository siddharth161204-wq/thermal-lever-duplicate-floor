# V2, attempt 2: what it is, written before it was run (2026-12-07T10:50:38Z)

Attempt 1 (verification/stage7/v2_attempt1.md, run at 10:46:54 UTC) failed the rule of D108 in two ways, recorded in
D112: 12 interval ends of the beside forms of D103 (3) and (5) differed by up to 1.1e-4 relative, because the main
code took t(3) as the exact 97.5th percentile (3.18245) where D103 prints 3.182, which the checker used; and 5 of 312
bootstrap interval ends (3 distinct quantities) lay beyond three Monte Carlo standard deviations, each code's standard
deviation estimated from 20 batches of its own draws (largest 3.60, the rate form's s_pf). The comparison script had
also classed V7's number of pairs as deterministic; it is computed from each code's simulated delta and spread.

Attempt 2, fixed before it is run:
1. The main code takes t(3) = 3.182 as D103 prints it (src/stage7/s7_analysis.py, T3); Part A re-run: only the 27
   t(3) entries change (verified by a full diff of results/stage7_partA.json; the cells table and the scorecard's
   verdicts are unchanged).
2. The rule is D108's, unchanged: every deterministic number to 1e-9 relative, every interval end within three Monte
   Carlo standard deviations of the difference, every verdict.
3. The Monte Carlo standard deviation of each interval end is measured by 100 replicate runs of each code's own Part A,
   unchanged, with new seeds (verification/stage7/v2_replicates.py; main [7120000 + r, k], checker
   [8120000 + r, group], r = 1 to 100), as Stage 6 measured its checker's (D96); the driver reproduces every registered
   end exactly when given the registered seeds (360 of 360 main ends, 576 of 576 checker ends). The registered values
   are unchanged: those of the registered seeds.
4. V7's number of pairs is compared beside, as a Monte Carlo quantity whose spread is twice delta's relative spread.
5. If attempt 2 fails, it is V2's second strike: stop and report, verbatim, with a reading of why.
