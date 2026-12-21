# Brief 39: plan, structure, budget and the results files each Part reads

Working note for the manuscript of Stages 1 to 8 (branch `manuscript`, from main at 8e1a9e8, v1.7.0). Nothing here is
a result; every number in the manuscript is written as `\val{key}` and resolved by `manuscript/trace_numbers.py` from the
results files named below, and `manuscript/numbers_check.py` lists any numeral in the source that is neither a `\val`
nor a listed literal with its source.

## Structure and word budget (main text at most 7,500 words)

| Section | Budget | Holds |
|--|--|--|
| Introduction | 900 | why divergence between parallel cells matters; what is attributed to thermal gradients and on what evidence; what is missing; contributions (with the registration record) |
| Methods | 2,000 | datasets (one paragraph each, licence, what each can and cannot show); the lever (between conditions, within sets, within packs); the floor; the spread and its rest correction; the resolved cell and the loss coefficient; simulated modules, thermal share, first-to-last gap, paired test; calibration (M7.2); registration and independent recomputations |
| Results | 2,500 | 3.1 floor; 3.2 lever; 3.3 availability; 3.4 product; 3.5 the experiment that would measure it; 3.6 predictions that failed |
| Discussion | 1,300 | where temperature matters and where not; module design and BMS; what to measure next; comparison with accepted literature, number beside number; limits in full |
| Conclusions | 300 | M2 order |
| Total | 7,000 | |

Cut order if over (brief, what can go wrong 4): Stage 6 detail, Sandia check-spacing detail, Stage 1 lumped network's brackets.

## Figures (at most eight) and tables

| | Content | Results files |
|--|--|--|
| F1 | the question: floor, lever, availability, and the datasets | none (drawing); dataset names only |
| F2 | the floor: KIT pair differences (distribution) and the Geslin floor's mean, median and 95th percentile with intervals | results/stage2_pairs.csv, results/stage2_lever.json (floor), inputs/floor.json |
| F3 | the forty levers with intervals, by dataset and band | results/stage7_partC_levers.csv |
| F4 | within sets (Stage 5, d against p) beside within packs (Stage 7, L against set point) | results/stage5_pairs.csv, results/stage5_beta.json, results/stage7_cells.csv, results/stage7_partA.json |
| F5 | the measured spread: four rises through one cycle at each ambient; all 54 tests' S_mean against 3F | results/stage8_laptop/main/figure_series.csv, results/stage8_tests.csv |
| F6 | inside one cell against between cells | results/stage8_results.json (t/<label>/c/i: inside_dT, mean_less_tc; ratios) |
| F7 | the product: share, gap rise, pairs over the nine registered modules and the bands | results/stage8_results.json (t/<label>/partC/j), results/stage8_summary.json |
| F8 | pairs needed against the temperature difference held | results/stage4_experiment_curves.csv, results/stage4_experiment.csv |
| T1 | datasets | inputs/*/SOURCES.md, MANIFEST.md (text); counts from results files |
| T2 | levers by dataset and band | results/stage7_partC_levers.csv |
| T3 | the 54 tests by ambient and resistance | results/stage8_paper_numbers.json (grid) |
| T4 | registration record | predictions files, results/*scorecard*.json, verification/*/push_times.json, README and DECISIONS records |

## Results files by Part of the claim (M2)

1. What the paper does: counts of datasets and levers: results/stage7_partC_levers.csv; registration: every scorecard.
2. Floor: inputs/floor.json (Geslin 3.0 %, 8.7 %); results/stage2_lever.json or stage2 floor keys (KIT 7.3 %, 20.5 %); results/stage3_floor.csv (Sandia, resolution-limited); results/stage7_partA.json (uniform pairs).
3. Lever: results/stage7_partC_levers.csv (forty levers), results/stage8_paper_numbers.json registered_constants (band medians); results/stage2_lever.csv (sign and charge rate); results/stage7_partA.json (s_w, s_b, beta, packs).
4. Availability: results/stage8_paper_numbers.json grid (0.47 to 1.64 K), results/stage8_results.json A/effect, results/stage8_summary.json (mean_less_tc 0.267 K, ratio2 1.020).
5. Product: results/stage8_summary.json registered/partC_p11 and partC_all; stage7_at_0471.
6. What follows: results/stage4_experiment.csv (pairs at 2 and 5 K), results/stage8_results.json levers at 10 C.
7. Limits: text, from the stages' limits.

## Prior work and references

`manuscript/prior_work.md` from the recorded searches (`work/prior_work_raw.md` in the project folder); comparators are
used only where the source was read and the number confirmed. `manuscript/references_check.md` from the publisher checks.
