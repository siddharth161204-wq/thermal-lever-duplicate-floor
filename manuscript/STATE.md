# State of the manuscript (Brief 39), 22 December 2026

Everything below is on the branch `manuscript` (from main 8e1a9e8, v1.7.0). Its commits up to 32f55df are on GitHub;
this pass is committed on top of 32f55df. Nothing is merged, tagged, released, archived, posted or submitted, and no one
has been written to.

## Titles (manuscript/titles.md)

1. Preferred: How much of the lifetime divergence between parallel lithium-ion cells can temperature explain? A registered analysis of six public datasets (20 words)
2. Temperature explains little of the lifetime divergence between parallel lithium-ion cells at the spreads measured in four-cell modules
3. The thermal share of cell-to-cell lifetime divergence in parallel lithium-ion modules, from measured levers, temperature spreads and replicate floors

## Abstract (199 words)

On six public datasets, with 64 predictions committed to a public repository before analysis, this study compares the lifetime scatter between identical cells (the floor), the lifetime change per kelvin (the lever) and the measured temperature spread between parallel cells. Duplicate cells under one protocol differ in lifetime by 3.0 % on average and 8.7 % at the 95th percentile. Between 25 and 40 °C the levers take both signs, with a median magnitude of 1.30 % per K; between 10 and 25 °C colder cells mostly live shorter, at a median 3.58 % per K. Inside two-cell packs held 12.5 or 25 K apart, the warmer cell lost low-rate capacity first, its life shorter by 5.34 % per K. Four parallel 21700 cells sit 0.47 to 1.64 K apart on average over a discharge, and their offsets from the module mean have standard deviations of 0.026 to 0.125 K. At the median levers these offsets carry 0.011 to 1.73 % of the variance of lifetime within a module, more only in cold, resistive modules or under steeper levers. Each condition ran once, on surface temperatures, with levers from other cells. Of the 64 predictions, 42 held, 20 failed and 2 could not be scored.

## Highlights (each at most 85 characters)

- In nine modules temperature carries 0.011 to 1.73 % of the variance of lifetime
- Duplicate cells on one protocol differ in lifetime by 3.0 % of their mean on average
- Lifetime per kelvin: median 1.30 % of either sign at 25-40 °C, 3.58 % at 10-25 °C
- In two-cell packs held 12.5 or 25 K apart, the warmer cell aged first
- Four parallel cells sit 0.47 to 1.64 K apart, set mostly by resistance between them

## Size

Main text 7,413 words (Introduction 1,029; Methods 2,445; Results 1,926; Discussion 1,739;
Conclusions 274), counted by manuscript/wordcount.py against the 7,500 limit; abstract 199 of 200. Eight main
figures, four tables. Main PDF 30 pages, supplement 16 pages. Every number in the text, tables, figures and
highlights is traced by script to a results file or a recorded source; manuscript/numbers_check.log is empty.

## Part 0 (test 32), post hoc

Ran once on the laptop, exit 0. By the rule fixed in D135 the answer is "not decided": the model's error (2e = 0.00898)
is larger than the difference between Y1 and a fresh cell in position 4 (0.00663). Recorded in D135 (9),
results/part0_test32.json and Section S6; no registered number changes.

## The pass of 22 December 2026 (DECISIONS D137)

The author answered the six questions of 21 December and set this pass: wording, tables and figures from existing
results only, nothing new computed, no number, prediction or verdict changed. The title, abstract, highlights,
Conclusions and covering letter are unchanged but for the e-mail address, until Stage 9 (a separate chat and branch,
entries from D150) gives the numbers they will be recast with.

1. E-mail: siddharth161204@gmail.com, the first link under the author's name on https://siddharth161204-wq.github.io
   (read 22 December 2026), in the byline and the covering letter.
2. The two-cell record: cited under its published title word for word; the barred word appears nowhere in the
   manuscript's own text.
3. Geslin et al.'s Author Correction: recorded in references_check.md as read by the main chat on 22 December 2026
   (unit of one mileage figure, miles to kilometres; no value used here touched); not cited. The five Nature-family
   references are recorded as checked at the publishers' pages by the main chat, in place of Crossref only.
4. The SSRN preprint: left out of the references and comparisons, the decision in prior_work.md. Cell reuse stated on
   this study's own evidence, in the Data paragraph and the Limits, marked as added after the registered analysis.
   Every count of the author's is confirmed by script (trace_numbers.py, from results/stage8_tests.csv, each test's
   cells checked against the Table 5 transcription): 216 positions from 39 cells; Y1 in 19 tests, GS3 in 18; no test
   made only of cells used once (2 cells sit in one test only); 18 distinct cells in the nine registered modules' 36
   positions.
5. The referee's points: as listed below.
6. The AI declaration and the CRediT statement stay marked gaps for the author.

## Every referee point and what was done with it

The points are those of the second referee read (referee_report.md, word for word). "Done" means changed in this
pass from existing results; "Stage 9" means left to the registered Stage 9; "Limit" means stated in the Limits.

- M1 (share from an open-loop model, no coupling): Limit. The Limits say no coupled electro-thermal-ageing simulation was run and the share is an open-loop estimate for independent cells.
- M2 (offsets below resolution; averaging window): Stage 9 (shares under other windows and without the rest correction, with what the thermocouples cannot resolve). Done here: the offsets are said to be cycle means, rests included, and so smaller than the discharge spread; the resolved and settled counts were already in the Limits.
- M3 (lever transfer): Done: plating regime named where the steepest cold lever is used; chamber secants of other cells stated as a limit; shares under the lever inside packs given beside the medians' shares in the Introduction, Results and Discussion; the KIT levers nearest the module protocol given. Stage 9: the range of the share over each band.
- M4 (floor and its derivation): Done: the shape written out (sigma 0.892, mu -3.908, median of |e| 2.0 %, sd(e) 0.045 against 0.037 for the normal of the same mean, cell deviation S X / sqrt(2)), the 4.8 % gap explained beside 6.2 % for normal deviations of the same mean square, and the 3.0 % named the smallest of three floors in the Methods, Results and Limits. Stage 9: the floor recomputed from the archived record and the share's range over the floor.
- M5 (experiment measures the lever; size): Done in the previous pass (lever, most favourable floor and lever, larger against KIT and warm levers).
- M6 (module-pair numbers; regression design): Stage 9 (within-module regression design). The weak design is already named in the Results and Discussion.
- M7 (comparisons): Done in the previous pass.
- M8 (module protocol): Done: the protocol as the data article prints it and as the files' steps give it (6.47 A charge to 4.2 V, hold to 1.0 A, 30 min rest, discharge at 14.54 to 14.57 A for a median 75 min to 2.5 V, 45 min rest; first rest a median 240 min; the article prints 90 min, 200 mA and 60 min), with the nearest KIT levers.
- M9 (cell-model statements): Done in the previous pass (labelled as the model's). Limit: the sensitivity to the loss coefficient was not computed.
- M10 (a) what is resampled: Done (Sandia cells within ambient; replicate sets; policies within batch; parametric draw for the packs, 3 degrees of freedom; the floor as archived; KIT levers by a t interval). (b), (c): Done in the previous pass.
- M11 (the 5 % statements): Done in the previous pass.
- M12 (a) archiving v1.7.0: the author's decision, open; the Data availability sentence unchanged. (b) Done: the three expected failures reported apart in the text and in a note to Table 4, no count changed. (c) Done: Stage 2's P6 both ways, not rescored (1.91 % per K signed, held; 11.59 % per K times 0.391 K, about 4.5 %, on magnitude). (d) Done in the previous pass. (e) Done in the previous pass.
- M13 (coverage below nominal): left as stated; the warm band's levers whose intervals exclude zero added (9 of 13: 4 above, 5 below). Limit: not rechecked.
- m1: Done in the previous pass.
- m2: Done: windows and signs of both bands in the Results.
- m3: Done: each range's set of tests and averaging window stated; Table S3's offsets to three decimals.
- m4: Done: effects defined (differences of level means averaged evenly over the other factors, test 32 counted as aged, so unbalanced), mixing interval 0.061 to 0.414 K.
- m5: Done: 19 tests with exactly one aged cell (9 NMC, 9 NCA, test 32) and 9 mixed with two; the Data paragraph and Limits corrected, which had said one aged cell in position 4 in every aged test.
- m6: Done: 0.011 % named as test 32, range without it 0.064 to 1.73 %; the share under its other reading is not in the results.
- m7: Done in the previous pass.
- m8: Done: the fast-charge share defined; s_b's interval +0.88 to +17.63 % per K given.
- m9: Done: calibration at 3 pairs 4.95 % (dynamic-cycling floor) and 5.58 % (KIT); module-pair calibration ran up to 2,002 pairs, so it was not checked at the far larger numbers the modules need (stated; not computed).
- m10: Done: 9 of 72 cells have no positive time constant; Fig. 6 holds 15 of the 18 NMC tests, some markers overlapping.
- m11: Done: Stage 7's resolved cell at the model's heat (0.524 K, 1.11 times 0.471 K) and Stage 8's P6 (inner cells 0.032 K warmer at 0 mOhm, -0.014 K at 3 mOhm) in the Results; Stage 7's Part B in the Methods.
- m12: Done: one definition of the thermal share; coined terms beside the standard ones; stage numbers and decision entries out of the main text into Section S1, which maps them and notes Stage 4's earlier use of the term.
- m13: Done in the previous pass.
- m14: Done in the previous pass.
- m15: Done: Fig. 3's inside-pack levers drawn as open triangles and named not independent; band lines drawn over their own groups only.
- m16: Done: Fig. 4b's legend shows all three pack markers; B1 and B2 defined in the caption; the axis ends at 60 C.
- m17: Done: Fig. 5's tests named (5, 53 and 30); features common to all four positions explained as the ambient reading, which cancels in the spread and the offsets; y label says the rise is taken less its value at rest; x label corrected.
- m18: Done: Fig. 6b's quantities defined (largest less smallest of discharge-mean rises and of model mean temperatures) and set against the cycle-mean offsets.
- m19: Done: Fig. 8's legend moved clear of the curves; the caption says the flat part comes from the paired t-test's few degrees of freedom and that the levers are secants, so large differences extrapolate them.
- m20: Done: Fig. 7's caption gives the key per panel and says every design in (c) needs more pairs of modules than the dataset's 54 tests.
- m21: Done: Gogoana et al.'s conditions (two cells in parallel, charged and discharged at 4.5C).
- m22: Done: how a reader obtains the Sandia files (Battery Archive on request; the files' SHA-256 in the repository). The three [GAP] marks are now two: the e-mail is filled.
- m23: Done: the one censored KIT cell leaves 142 of 144 pairs (and 47 registered); the KIT floor pools sets from 0 to 40 C.
- m24: Done in the previous pass.

## Numbers the referee asked for that the results do not hold

- The share in test 32 under the other reading of its ageing (m6): not in the results.
- The module-pair test's calibration at the sizes the modules need, 2 x 10^4 and more (m9): the calibration ran to 2,002 pairs only.
- Everything left to Stage 9 above.

## Gaps

- AI declaration and CRediT statement: the author's, marked in main.tex.
- Version 1.7.0 is on GitHub only; versions up to 1.6.0 are archived under the concept DOI 10.5281/zenodo.23309130.
  Archiving is the author's decision.
- The first referee report's text was lost when the working conversation's context was condensed; referee_report.md
  lists it from notes, marked as such.
- Battery Archive's conditions of use ask that a reference to work using the data be sent to it; that is the author's
  to do after publication.

## What remains for the author

Read the revised manuscript and supplement; write the AI declaration and CRediT statement; decide on archiving
v1.7.0; run Stage 9 (separate chat and branch); then the recast of the title, abstract, highlights, Conclusions and
covering letter under the brief that follows Stage 9.
