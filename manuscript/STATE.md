# State of the manuscript (Brief 39), 23 December 2026: recast with Stage 9, front as the author set it (D140)

Everything below is on the local branch `manuscript`: fdc7b5d (on GitHub) with Stage 9 brought in by a local merge of
`stage9` (fbaa631, now also `main` on GitHub) and this pass on top (DECISIONS D138). Nothing of this pass is pushed,
merged, tagged, released, archived, posted or submitted, and no one has been written to. The author has asked to see
the new front before any push.

## Title (the author's, 23 December 2026; titles.md keeps two alternatives)

How much of the lifetime divergence between parallel lithium-ion cells can temperature explain? An estimate from six public datasets

1. How much of the lifetime divergence between parallel lithium-ion cells can temperature explain? An estimate from six public datasets
2. How much of the lifetime divergence between parallel lithium-ion cells can temperature explain? A registered analysis of six public datasets
3. The thermal share of lifetime divergence in parallel lithium-ion modules against the averaging window, the floor and the lever

Why the first: the abstract carries the registration, and the title does not claim it, because the registration is a commit history and not a registry, the discharge column was known before Stage 9's predictions, the resolution rule was fixed after the values over the cycle and the discharge had been seen, and one rule was changed before the push; "an estimate" is what the paper delivers (the author's brief of 23 December 2026). The second was the title until then.

## Abstract (200 words counted by white space, as a word processor counts; 194 by the brief's rule)

How much of the lifetime divergence between parallel lithium-ion cells can their temperature differences carry? Six public datasets and 73 predictions committed before analysis give a two-part answer. At the median lifetime change per kelvin, measured temperature offsets carry under 3 % of the variance of log-lifetime in eight of nine registered four-cell modules, whatever the window over which a cell's temperature is averaged; most are below the thermocouples' resolution, biasing these shares high. In the ninth, cold and resistive, the share is 1.73 % over the whole test, 2.89 % over a repeated cycle (0.13 to 8.71 % within sensor error) and 28.72 % over the discharge alone; nothing here says which window ageing follows. A regression within modules could detect the share, with 67 such modules over the repeated cycle or 6 over the discharge. Duplicate cells differ in lifetime by 3.0 % on average; the change per kelvin takes both signs between 25 and 40 °C and mostly shortens colder cells' lives between 10 and 25 °C; inside two-cell packs held apart the warmer cell aged first. Each condition ran once, with levers from other cells. Of the 73, 50 held, 21 failed and 2 were unscored.

## Highlights (each at most 85 characters)

- In eight of nine modules temperature carries under 3 % of lifetime variance
- In a cold, resistive module it runs from 0.8 to 28.7 % with the averaging window
- Nothing in this analysis of six public datasets says which window ageing follows
- A regression within modules could detect that share with 6 to 67 such modules
- Duplicate cells on one protocol differ in lifetime by 3.0 % on average

## Last paragraph of the Introduction

This paper sets the floor, the lever and the availability against each other on six public datasets. Its answer has two parts. At the median levers, temperature carries under 3 % of the variance of lifetime within a module of four parallel cells in eight of the nine registered modules, in every window over which a cell's temperature is averaged; in the ninth, at 10 °C and 3 mΩ, it carries 0.80 to 28.72 % with the window: 1.73 % over the whole test, 2.89 % over the repeated cycle, named beforehand as the most defensible (0.13 to 8.71 % within the thermocouples' error), and 28.72 % over the discharge alone. Nothing here says which window ageing follows. Most offsets lie below what the thermocouples resolve, so most shares are biased high, and the levers of one band move the repeated cycle's largest share from 0.40 to 23.76 %. With every cell's lifetime and known offsets, a regression within modules could detect the share in that module with 67 modules over the repeated cycle or 6 over the discharge, and 3 duplicate pairs held 5 K apart in a 10 °C chamber would measure the lever. Each module condition was run once, the temperatures are surface readings, and the levers come from other cells. Of the 73 registered predictions, 50 held, 21 failed and 2 could not be scored.

## Opening of the Results on the share (Section 3.5)

The answer has two parts (Table 5; each module in Table S5 and Fig. S1). At the band's median lever and the registered floor, the share stays below 3 % in eight of the nine registered modules in every one of the seven windows; the largest is 2.85 %, over the discharge at 25 °C and 3 mΩ. That is the share as estimated: the thermocouples resolve few of these offsets, and within their error the upper end of the range reaches 11.58 %, over the discharge at 10 °C and 1 mΩ. In the ninth, at 10 °C with 3 mΩ between the cells, the share runs from 0.80 to 28.72 % with the window: 0.80 % over both charges, 1.73 % over the whole test, 2.89 % over the repeated cycle, 6.61 % weighted by each cell's own current and 28.72 % over the discharge. There the repeated cycle's offsets are resolved, yet their error alone leaves its share anywhere from 0.13 to 8.71 %, and the discharge's from 19.82 to 37.37 %. Nothing in the study says which window ageing follows. Over all nine, the thermocouples resolve the offsets of 0 over the registered cycle, 2 over the repeated cycle and 6 over the discharge, so most shares are biased high. Over all 54 tests the largest share is 9.28 % over the repeated cycle and 49.55 % over the discharge; 1 test reaches 5 % over the registered cycle, 2 over the repeated cycle, 5 by the cell's own current and 11 over the discharge, all at 10 °C and all with resolved offsets.

## First paragraph of the Discussion

The answer has two parts. In eight of the nine registered modules temperature carries under 3 % of the variance of lifetime at the band's median lever in every window, as estimated; in the ninth, at 10 °C and 3 mΩ, it carries 0.80 to 28.72 % with the window, and nothing here says which window ageing follows. In 25 and 40 °C air no test reaches 5 % in any window at the band's median. Temperature can matter in the cold, at high interconnection resistance and under the steepest levers, the three conditions that coincide in the ninth module, where the cold band's steepest lever gives 15.57 % over the registered cycle. Two of the three conditions are in the designer's hands. The resistance between cells sets most of the spread and most of the current imbalance, so busbars and contacts of low resistance should remove most of the thermal term, an inference these tests did not check directly. The cold sets the lever's size and, for all but one lever of the cold band, its sign: there the colder cell ages faster, so in a cold module the warmer cell would be expected to last longer, if the levers of these 18650 cells carry over to the module's cells.

## Conclusions

Temperature's share of the variance of lifetime between parallel cells in the four-cell modules measured here comes in two parts. In eight of nine registered modules it stays under 3 % at the median levers in every one of seven averaging windows, as estimated from offsets that the thermocouples mostly cannot resolve, which biases the shares high. In the ninth, at 10 °C and 3 mΩ, it runs from 0.80 to 28.72 % with the window: 1.73 % over the whole test, 2.89 % over the repeated cycle (0.13 to 8.71 % within the thermocouples' error) and 28.72 % over the discharge; nothing in this study says which window ageing follows. A regression of each cell's lifetime on its offset within modules could detect the share there with 67 modules over the repeated cycle or 6 over the discharge, where comparing pairs of modules needs 16,634 and 130 modules: at the median lever, the cold, resistive module is where the share is both largest and measurable. Over one band of levers the repeated cycle's largest share runs from 0.40 to 23.76 %. Behind these numbers lie a floor of 3.0 % on average and 8.7 % at the 95th percentile between duplicate cells, and more in a second laboratory; levers that take both signs between 25 and 40 °C and mostly shorten colder cells' lives between 10 and 25 °C, while inside three packs held apart each cell aged by its own temperature; and spreads of 0.47 to 1.64 K between four parallel cells over a discharge, set mostly by the resistance between them. A few duplicate pairs held a few kelvin apart in a cold chamber would measure the lever under the most favourable floor and lever. Each condition ran once, the temperatures are surface readings, and the levers come from other cells. Of 73 registered predictions, 50 held, 21 failed and 2 could not be scored.

## Covering letter (manuscript/covering_letter.md; 200 words from the salutation's end to the sign-off)

Dear Editor,

Please consider the enclosed manuscript, "How much of the lifetime divergence between parallel lithium-ion cells can temperature explain? An estimate from six public datasets", as a research article.

Parallel cells drift apart in lifetime, and temperature differences are often blamed. We find a two-part answer. In eight of nine registered four-cell modules, at the median lever, temperature carries under 3 % of the variance of lifetime whatever the window over which a cell's temperature is averaged; most shares are biased high, as most offsets lie below what the thermocouples resolve. In the ninth, cold and resistive, it carries 0.80 to 28.72 % with the window, and nothing in the study says which window ageing follows; a regression within modules could detect the share there with 6 to 67 modules. The answer rests on measured lifetime scatter between identical cells, lifetime change per kelvin and temperature spread between parallel cells.

Every prediction was committed to a public repository before its analysis, and those that failed are reported beside those that held. All code and records are open.

The work is original, has not been published, and is not under consideration elsewhere. There is no funding and no competing interest to declare.

Yours sincerely,

Siddharth Satte
Independent researcher, Pune, India
ORCID 0009-0001-3584-1008
siddharth161204@gmail.com

## Size

Main text 7,477 words by manuscript/wordcount.py's rule (a word holds a letter or digit) against the 7,500 limit, and 7,604 counted by white space as a word processor counts, each per cent sign a word (cut in the brief's order: the Stage 6
interval detail, the Sandia check spacing, the Stage 1 network's brackets, then shorter Limits, literature and
calibration paragraphs, and two side results moved to Section S4); abstract 200 of 200 by white space (194 by the brief's rule). Eight main figures; five main
tables (Table 5, the share against the window, is new). Main PDF 31 pages, supplement 20 (Table S5 and Fig. S1 new).
manuscript/numbers_check.log is empty.

## Stage 9 in the paper

Methods: a new subsection on the seven windows (each with its start and end), the error u and the rule for resolved
offsets (fixed after the cycle's and discharge's values were seen), the floor and lever bands, and the design within
modules. Results: a new subsection on the share against the window, the bands and the design. Discussion and Limits:
the window not fixed, the discharge not blind, shares biased high, the bands taken one at a time. Registration: the
ninth stage's 9 predictions in Table 4 and Table S2 (8 held, P6 failed); P8 held under the rule changed before the push
(0.80 to 0.90 for the six-module case; power 0.8504) and would have failed under the brief's 0.75 to 0.85; without the
rest correction six of nine fail, unscored; 95,342 numbers compared, none different; the display of eight of ten files
before the frozen codes read them (D161) disclosed in the main text and Section S5. Stage 8's registered numbers stand
beside the new ones. Totals by script from every scorecard: 73 predictions, 50 held, 21 failed, 2 unscored.

Sentences corrected because Stage 9 overtook them: "carried out in eight stages" (now nine); the regression within
modules "is not computed here" (now computed, Results); "The shares carry no interval" (now bands); "the analysis of
the module tests ... held all eleven" (Stage 8's held eleven, Stage 9's eight of nine); "in the last two its code was
frozen" (last three).

## The earlier referee points left to Stage 9, closed

- M2 (offsets below resolution; averaging window): answered by Stage 9 in Methods (The window, the resolution and the
  bands), Results (The share against the window), Table 5, Table S5 and Fig. S1. Open: a proper interval for the share
  (see read 3, M4).
- M3 (lever transfer): the range over each band answered in Results (0.40 to 23.76 % over the repeated cycle) and in
  the abstract. Open: the shares under protocol-matched levers and a joint envelope (read 3, M7 and M8).
- M4 (the floor): answered. The floor recomputed from its record returns every archived value to the last digit
  (root mean square 4.37 %, interval 3.06 to 5.63 %; registered sd(e) 1.02 times it), with the shares at both ends and
  under the KIT floor (Methods and Results).
- M6 (module-pair numbers; regression design): answered in Results (67 to 8,997 modules over the repeated cycle, at
  least 248 times fewer than the pair design; 6 to 644 over the discharge; simulated power 0.791 to 0.856).

The third referee read and the cold front read, and what changed after them, are in referee_report.md (Read 3) and
front_read.md.

## The second referee read: every point and what was done (22 December 2026)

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


Two of the m11 additions of 22 December (Stage 7's resolved cell at the model's heat; Stage 8's P6 inner-cell
excess) moved from the Results to Section S4 in this pass, for length.

## Numbers asked for that no results file holds

- The share of test 32 under the other reading of its ageing.
- The module-pair test's calibration at the sizes the modules need (it ran to 2,002 pairs).
- From read 3: a confidence interval for the share from the thermocouples' error (in place of the projection range);
  the shares with v_T less the error's mean contribution in the text (D152 (5) says they are given beside in the
  results; not traced here); F against the decay predicted from the fitted h; the shares in the settled subset and
  under other baseline windows; the module at 25 °C and 0 mOhm without test 53's position 2; the 25 °C shares under the
  cold band; the shares under the levers nearest the module protocol; a joint envelope of floor, lever and sensors;
  the floor and levers at other end-of-life thresholds; per-test shares for all 54 tests in a table; observed values
  beside each prediction in Table S2.

## Gaps

- Data and code statement: names version 1.8.0 (Stages 1 to 9), marked as a gap until the release exists.
  Version 1.8.0 (Stages 1 to 9) is being prepared in another thread and is not released.
- AI declaration and CRediT statement: the author's, marked in main.tex.
- Liu et al. 2019: settled; volume and pages confirmed from RePEc/IDEAS and a citation index, not from the publisher's page (references_check.md).
- Battery Archive asks that a reference to work using its data be sent to it; the author's after publication.

## What remains for the author

Write the AI declaration and CRediT statement; decide whether to run analyses for the open points of the third referee read;
release 1.8.0 (and decide on archiving it), after which the data statement's mark comes off.
