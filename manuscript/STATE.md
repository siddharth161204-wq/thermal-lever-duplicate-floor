# State of the manuscript (Brief 39), 21 December 2026

Everything below is on the local branch `manuscript` (from main 8e1a9e8, v1.7.0). Nothing has been pushed beyond
0efbe0a, merged, tagged, released, archived, posted or submitted, and no one has been written to.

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

Main text 6,237 words (Introduction 1,001; Methods 1,758; Results 1,594; Discussion 1,610; Conclusions 274), counted
by manuscript/wordcount.py against the 7,500 limit; abstract 199 of 200. Eight main figures, four tables. Main PDF 27
pages, supplement 16 pages. Every number in the text, tables, figures and highlights is traced by script to a results
file or a recorded source; manuscript/numbers_check.log is empty.

## Part 0 (test 32), post hoc

Ran once on the laptop, exit 0. By the rule fixed in D135 the answer is "not decided": the model's error (2e = 0.00898)
is larger than the difference between Y1 and a fresh cell in position 4 (0.00663). The recorded share lies nearer the
share with Y1, but the rule does not let that decide it. No registered number changes. Recorded in D135 (9),
results/part0_test32.json and Section S6.

## What the readers said and what changed

- Two cold front reads (front_read.md): both would send the paper to review with changes to the front matter. The title
  became a question, the terms are defined in the abstract, the warm lever is given as a magnitude of either sign, the
  bridge from spread to share is given, and the registration clause says where. The editors' wish to put the share
  before the floor was not taken, because the brief fixes the order of claims.
- Two referee reads (referee_report.md), both "major revision". After the first: two sign errors in the LFP lever's
  description corrected, comparisons with published work set on like quantities, test 32 stated wherever it bears, and
  the main limits disclosed. The first report's text was not kept as a file, so it is listed from notes; a second
  referee read of the revised manuscript is kept word for word. After the second: wording only, chiefly that the share
  comes from a model of independent cells without current feedback, that the proposed experiment measures the lever
  and needs 3 pairs only under the most favourable floor and lever, that cell-interior statements are the cell model's,
  and that negative results are stated with their detection limits. Recorded in D136.

## Referee points not done (each needs new analysis or the author's decision)

A coupled electro-thermal-ageing check of the feedback; shares under other averaging windows, without the rest
correction, or with intervals over the floor, levers and thermocouples; the share range of each band in the abstract;
the within-module regression design; recomputing the dynamic-cycling floor in this paper and the derivation of sigma_e
(the referee reads it as set by the 95th percentile) and the 4.8 % gap; the module tests' protocol (currents, rests)
in the Methods; resampling details and calibration at three pairs; sensitivity to h; the factorial contrasts for
mixing and ageing and the count of tests with one aged cell (19 against 27 labelled aged); Stage 2 P6's verdict under
the cold band's steepest lever; separate reporting of the three failures Stage 1 expected; test 32's share under the
other reading; further figure changes (Fig. 3 groups, Fig. 4b legend, Fig. 5 panel tests and negative rises, Fig. 6b
quantity, Fig. 8 legend); archiving v1.7.0 with a DOI.

## Gaps

- Corresponding e-mail: the brief says to use the address the repository's research page gives; I could not find
  which page that is. Marked as a gap in main.tex and the covering letter.
- AI declaration and CRediT statement: left as marked gaps, as the brief says.
- Reference SatteTwoCell: the archived record's own title contains a word the brief bars from the text; the citation
  keeps the record's title as published. Author to decide.
- Geslin et al. (Nature Energy) has an Author Correction, 10.1038/s41560-026-02182-8, that I could not read.
- nature.com refused my reads, so the three Nature-family references (Geslin, Severson, Attia) are checked against
  Crossref only (references_check.md).
- An SSRN preprint, 10.2139/ssrn.7764219, found in the prior-work search and not read (prior_work.md).
- Version 1.7.0 is on GitHub only; versions up to 1.6.0 are archived under the concept DOI 10.5281/zenodo.23309130.

## What remains for the author

Read the manuscript and supplement; fill the e-mail, AI declaration and CRediT statement; decide on the SatteTwoCell
title, the Geslin correction and the SSRN preprint; decide which referee points to take up; decide whether to push the
branch, archive v1.7.0 and choose a journal. The covering letter (covering_letter.md, 181 words) names no journal.
