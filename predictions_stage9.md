# Predictions, Stage 9

Stage 8 turned the temperature spread measured in modules of four parallel cells into the share of the variance of ln lifetime within a module that temperature can carry: 0.011 to 1.73 % in nine registered modules, at the median lever of each band. That share rests on each cell's mean rise over the whole cycle, on offsets below what the thermocouples read differently at rest, on the smallest of three measured floors at its point value, and on one lever a band. Stage 9 asks how much the share changes with the window over which a cell's temperature is averaged, with what the thermocouples cannot resolve, with the floor and with the lever, and how many modules a within-module design would need to see it. Stage 8's registered numbers and verdicts stay as they are.

This file is written after Part A0 (DECISIONS.md D150 to D158; the scoring is D159) and before any cell temperature within a charge or a rest, and any temperature weighted by a current, is opened. Its commit and push time are recorded in the README's Stage 9 section. The windows are those of D151, "resolved" and the interval of v_T those of D152, the floors and levers those of D154, the share, the pairs and the within-module design those of D156. Rises carry the rest correction (D118 (3)) wherever a prediction is scored; the same without it is reported beside. "The nine" are Stage 8's registered modules, the NMC tests labelled unaged, one at each ambient and resistance. v_T is the population variance of the four cells' offsets.

Each condition ran once and the 216 positions were filled from 39 cells, so no count below is a test of significance. The levers come from other cells and from differences held for a cell's whole life; the offsets are those of one cycle on cells early in life. The band is the answer, not one lever, and now the window is part of the band.

## What was seen before this file, in the order it was seen

1. Everything Stage 8 committed. `results/stage8_laptop/main/cells.csv` holds, for every cell of every test, its mean rise over the cycle and over the discharge, its reading at rest and its scatter at rest; `tests.csv` each test's S_mean, S_max, U_mean, U_max and rest floor F; `figure_series.csv` 60 s bins of the four rises through the whole cycle of `M1_NMC_Unaged_R0_T10`, `_T25` and `_T40`, three of the nine. For those three every window but the one weighted by a cell's own current could have been computed from the bins. None was, and the file was not opened for this stage.
2. The manuscript's Fig. 6b, which draws the range of the four discharge-mean rises up to about 0.97 K, and a referee read that took from it a standard deviation of at least about 0.34 K, where the largest over the cycle is 0.125 K. Both as the brief of this stage states them; the manuscript was not opened here.
3. The share under the discharge window, with and without the rest correction, for all 54 tests: computed in Part A0 from Stage 8's committed tables after their outcomes were known (D155). A basis of the predictions and not one of them. The next section gives it.
4. What the cycle's mean, the discharge's mean and the steps' lengths imply together: a cell's mean over the charges and rests taken as one (D150 (4)). It was not computed cell by cell. The forecast uses one number a test from it, so predictions 1, 4, 5 and 7 are partly blind on the loaded part, on both charges and on the repeated cycle.
5. The floor's 45 pairs and its intervals (D153), which are no module data.
6. The modules needed by both designs at the two windows seen (D156 (6)), and the simulated power on made-up offsets (D156 (5)). The simulated power of no registered module was run.

Blind: which part of the rest of the cycle lies in the charges and which in the rests, how the two charges differ, which cell is the warmest in a charge, every temperature weighted by a current, and whether the offsets of any window but the cycle and the discharge are resolved.

## The basis: computed from numbers already seen

Share of the variance of ln lifetime at the band's median lever and the registered floor, in per cent; sd is the standard deviation of the four offsets and u the error D152 gives it. NOT BLIND.

| Module | Cycle (registered): sd, share | resolved | Discharge: sd, share | resolved | Discharge, uncorrected share | Discharge, lever measured inside packs |
|--|--|--|--|--|--|--|
| 10 °C, 0 mΩ | 0.060 K, 0.47 | no | 0.142 K, 2.53 | yes | 5.08 | 5.4 |
| 10 °C, 1 mΩ | 0.084 K, 0.90 | no | 0.145 K, 2.63 | no | 1.09 | 5.7 |
| 10 °C, 3 mΩ | 0.117 K, 1.73 | no | 0.559 K, 28.72 | yes | 14.86 | 47.2 |
| 25 °C, 0 mΩ | 0.125 K, 0.27 | no | 0.296 K, 1.48 | yes | 2.28 | 20.1 |
| 25 °C, 1 mΩ | 0.026 K, 0.011 | no | 0.136 K, 0.31 | no | 1.15 | 5.0 |
| 25 °C, 3 mΩ | 0.088 K, 0.13 | no | 0.414 K, 2.85 | yes | 1.54 | 33.0 |
| 40 °C, 0 mΩ | 0.068 K, 0.079 | no | 0.186 K, 0.59 | yes | 0.61 | 9.0 |
| 40 °C, 1 mΩ | 0.078 K, 0.10 | no | 0.134 K, 0.30 | no | 0.68 | 4.9 |
| 40 °C, 3 mΩ | 0.061 K, 0.064 | no | 0.177 K, 0.53 | yes | 0.45 | 8.2 |

So it is known before this file that under the discharge window one of the nine passes 5 %, the module at 10 °C and 3 mΩ, where all three clauses of Stage 8's prediction 11 fail; that at the lower end of the floor's interval four of the nine pass 5 % under that window; and that the registered shares are upper estimates in all nine, because none of the nine modules' offsets over the cycle is resolved.

The forecast for the windows not seen (D157), v_T over the 54 tests as medians: the charge after the discharge 0.045 of the discharge's and 0.42 of the cycle's; both charges 0.044 and 0.40; the loaded part 0.125 and 1.09; the repeated cycle 0.181 and 1.56; the cycle weighted by the module's current 0.257 and 2.21.

## The window named beforehand

Of the windows, the repeated cycle is named here as the most defensible reading of what these levers refer to. A lever was measured between chambers held apart for a cell's whole life, that is, over the sequence a cycled cell repeats: a discharge, a rest and a charge. The registered cycle holds two charges to one discharge, a sequence no cycled cell repeats, and so counts the charge twice. The discharge alone, or a weight by throughput, would need to be known as the phase in which ageing follows temperature, and nothing in this study says so. The reason is about the protocol and rests on no temperature. The registered window stays the registered case, no window is called the right one afterwards, and every window is reported.

## The predictions

Central values are marked as from the study's records and forecast, or from what is already seen. Point values score; intervals are reported beside. A tie for the warmest counts as no.

P1. Where the loaded part and the repeated cycle fall.
Pass rule: (a) the loaded part's v_T lies above the cycle's and below the discharge's in at least 6 of the nine and in at least 36 of the 54 tests; (b) the repeated cycle's does so in at least 8 of the nine and in at least 45 of the 54.
Central values: from the forecast, both in nearly every test, but the loaded part only 9 % above the cycle in v_T, the repeated cycle 56 % above.
Reasons: leaving out the rests raises the discharge's part of the window from about 15 to 17 %, but it also drops the rest after the discharge, where the offsets are still decaying. The two nearly cancel, so small differences between rests and charges can turn (a) in single tests.
Expectation: 65 %; clause (a) is the one at risk.

P2. The charge against the discharge.
Pass rule: (a) the median over the 54 tests of the v_T of the charge that follows the discharge, over the discharge's, is below 0.15; (b) the cell that is warmest over the discharge is the warmest over that charge in at least 27 of the 54.
Central values: from the forecast, 0.045 (0.035 with the heat alone). An error of the thermocouples that lasts through the cycle is already in the cycle's own ratio, 0.115 at the median, and could bring the charge's to about 0.1. The count: about 33. From what is already seen: the warmest cell is the same over the cycle and the discharge in 48 of 54, but the cycle holds the discharge. Chance reaches 20 of 54 with a probability below 5 %.
Reasons: the charge runs at 0.44 of the discharge's current, so at a fifth of its resistive heat for twice the time. Offsets as small as these can be ordered by the thermocouples and not by the cells.
Expectation: 65 %; clause (b) is the one at risk.

P3. The cycle weighted by throughput against the cycle weighted by time.
Pass rule: with each cell's own current as the weight, (a) the median over the 54 tests of v_T over the time-weighted cycle's lies between 1.3 and 3.5; (b) v_T is above the time-weighted cycle's in at least 7 of the nine.
Central values: from the forecast, 2.2 with the module's current; somewhat lower with the cell's own at 1 and 3 mΩ.
Reasons: the discharge carries about 35 % of the throughput and 15 % of the time. The own current shifts the weight within the discharge: a cell that carries less at its end, when the module is warmest, gets a lower mean without being any cooler (D151 (8)).
Expectation: 60 %. Beside, unscored: the own current gives a smaller v_T than the module's in most of the tests at 3 mΩ.

P4. The shares below 5 %, and Stage 8's three clauses.
Pass rule: at the band's median lever and the registered floor, (a) the share is below 5 % in all nine modules in each of four windows, the charge after the discharge, both charges, the loaded part and the repeated cycle, and in at least 8 of the nine in the cycle weighted by the cell's own current; (b) in each of those four windows all three clauses of Stage 8's prediction 11 hold in all nine (share below 5 %; median first-to-last gap raised by less than one point; more than 1,000 pairs needed).
Central values: from the forecast, nine of nine in the four, the largest share 3.6 % in the repeated cycle (bracket 3.4 to 9.9 %) and 1.8 % in the loaded part (1.0 to 5.2 %), both in the module at 10 °C and 3 mΩ, and 0.8 % in the charges, in the one at 10 °C and 1 mΩ; the module at 10 °C and 3 mΩ at 5.6 % when weighted by the module's current and about 3.5 to 5 % by the cell's own. From what is already seen: nine of nine over the cycle, eight over the discharge.
Reasons: only that module has offsets large enough to come near 5 % at a band's median, and its large offsets belong to the discharge.
Expectation: 65 %; the repeated cycle at 10 °C and 3 mΩ is the one at risk.

P5. How many of the nine are resolved.
Pass rule: by D152, resolved in at most 1 of the nine over the charge after the discharge, at most 1 over both charges, at most 2 over the loaded part, 1 to 4 over the repeated cycle and 2 to 5 under the cell's own throughput.
Central values: from the forecast 0, 0, 0, 2 and 3. From what is already seen: 0 over the cycle and 6 over the discharge.
Reasons: u is 0.08 to 0.14 K in every window, since the rest floor sets it and averaging does not lower it; a module is resolved only from a standard deviation of about 0.12 to 0.19 K.
Expectation: 65 %.

P6. Whether the floor changes a count of prediction 4.
Pass rule: at the band's median, against the counts at the registered floor, (a) at the lower end of the floor's interval, sd(e) = 0.0306, the count of the nine below 5 % is lower in the repeated cycle and unchanged in the charge after the discharge, in both charges and in the loaded part; (b) at the upper end, 0.0563, no window's count is lower; (c) under the KIT floor all nine are below 5 % in every window but the discharge.
Central values: from the forecast, 8 of nine in the repeated cycle at the lower end (7.2 % at 10 °C and 3 mΩ), 9 elsewhere among these. From what is already seen: over the discharge 5, 8, 8 and 8 of nine at the lower end, the point, the upper end and the KIT floor.
Reasons: the lower end multiplies a small share by 2.1, the upper end by 0.63 and the KIT floor by 0.18.
Expectation: 60 %.

P7. The largest share among the nine under the lever measured inside packs.
Pass rule: at +5.3371 % per K and the registered floor, the largest of the nine is (a) below 5 % over the charge after the discharge and over both charges; (b) between 2.5 and 8 % over the loaded part; (c) between 4 and 14 % over the repeated cycle; (d) between 5 and 18 % under the cell's own throughput.
Central values: from the forecast 2.4 and 2.3 % (up to 7.6); 4.8 % (3.0 to 10.9); 7.6 % (7.2 to 19.6); 11.7 % with the module's current (9.7 to 19.8) and less with the cell's own. From what is already seen: 4.3 % over the cycle and 47.2 % over the discharge.
Reasons: the pack lever is 4.1 times the warm median and 1.5 times the cold one, so it brings the modules at 25 °C up to those at 10 °C.
Expectation: 50 %. The lever is a pouch cell's at 2C, not these cells'.

P8. The within-module design.
Already computed from seen offsets, so a check on the code and not a prediction: at the band's median, 113 modules at 10 °C and 3 mΩ (the largest registered share) and 17,270 at 25 °C and 1 mΩ (the smallest) under the registered window; 6 at 10 °C and 3 mΩ and 644 at 40 °C and 1 mΩ under the discharge window. The pair design needs 403, 66,554, 22 and 2,134 times as many modules, the second known only to within about 17 % (Monte Carlo).
Pass rule: (a) with 10,000 experiments at the calculated N under the registered noise, the simulated power lies between 0.75 and 0.85 in the three cases that need 113, 17,270 and 644 modules, and between 0.80 and 0.90 in the case that needs 6; (b) under the repeated cycle, the module at 10 °C and 3 mΩ needs between 15 and 120 modules, and the within-module design needs fewer modules than the pair design by a factor of at least 50 in each of the nine.
The brief's rule was 0.75 to 0.85 for every case. The author changed it for the six-module case alone, before this file was pushed and before any registered module was simulated (D159), because the formula's own power there is already 0.834 and the simulation on made-up offsets put the noise's effect at six modules at a further 0.028.
Central values: from the study's records, a power of 0.80 to 0.81 where N is above 100. At N = 6 about 0.86: six is the first whole number past the target, so its formula power is already 0.834, and the noise's heavy tails added 0.028 at six modules on made-up offsets. From the forecast, 53 modules under the repeated cycle.
Reasons: the regression uses every cell's own lifetime and its needs go as one over the share; the gap uses two cells of four, after sorting, and its needs go as one over the share squared.
Expectation: 75 %; clause (b) is the one at risk, since it rests on the forecast of the repeated cycle. Under the brief's rule for all four cases the expectation was 25 %: the six-module case was expected to fail it on the high side, where the design is a little stronger than calculated.

P9. The widest and the narrowest share over all windows.
From what is already seen, at the band's median and the registered floor: the widest so far is 28.72 % (the discharge, 10 °C and 3 mΩ), the narrowest 0.011 % (the cycle, 25 °C and 1 mΩ).
Pass rule: over the nine modules and all the windows, (a) the widest share stays the discharge's 28.72 %, and the largest in any window not yet seen lies between 3 and 12 %; (b) the narrowest lies below 0.02 % and in the module at 25 °C and 1 mΩ or in one at 40 °C.
Central values: from the forecast, 3.6 to 5.6 % for the largest unseen, below 0.01 % for the narrowest, over a charge at 25 °C and 1 mΩ.
Reasons: a window that holds the discharge only in part cannot keep its offsets whole. A share of 0.02 % at the warm median is a standard deviation of 0.034 K, a third of what the thermocouples resolve, so the narrowest number is mostly their error and an upper estimate.
Expectation: 60 %.

## What is reported beside, scoring nothing

Every prediction without the rest correction; without the tests Stage 8 flagged as unsettled for the rises; with the module's current as the weight; v_T less the errors' average part; the intervals of every share from D152; every lever of the band. A clause that cannot be judged has no verdict, and a prediction with such a clause and no failed one has none.

If the discharge, the loaded part or the repeated cycle passes 5 % in registered modules at the band's median, that is the finding and is reported as it comes, whatever it means for the manuscript or for Stage 8's reading.
