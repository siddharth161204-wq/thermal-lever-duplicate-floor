# Predictions, Stage 7

Packs held apart in temperature: in the pack study of Naylor Marlow, Chen and Wu (Communications Engineering 3, 2, 2024; data doi:10.5281/zenodo.10207731, CC BY 4.0), twelve Kokam SLPB11543140H5 pouch cells were cycled 2000 times at 2C in six two-cell parallel packs, each cell between plates held at its own set point: three packs uniform at 20.0, 32.5 and 45.0 °C, three held apart about 32.5 °C by 25 K (warm cell in position B2), 25 K (warm cell in B1) and 12.5 K (warm cell in B1). Stage 7 asks what the lever is, in % of lifetime per K, inside the held-apart packs against between the uniform packs; what one temperature per cell hides at the conditions of the module model paper (Fasolato et al., Journal of Energy Storage 129, 116942, 2025); and what half a kelvin across a four-cell module can do, as a distribution.

This file was written after Part A0 was committed and pushed (commit 3a2bb7d, pushed 7 December 2026 at 06:47 UTC) and before any capacity, resistance, throughput or ageing current of the dataset was opened. Its own commit hash and push time are recorded in the README's Stage 7 section. The names and definitions are those of DECISIONS.md D102 to D107, the pass rules are those of D109, and the intervals those of D103, all fixed in Part A0. Signs as in every stage: s = -d ln L / dT, positive when the warmer cell lives shorter; s1 is the lever between the uniform packs from 20 to 32.5 °C, s2 from 32.5 to 45 °C, s_b from 20 to 45 °C; s_w is the within-pack lever over the three held-apart packs; beta = s_w / s_b. L is a cell's cycles to the common level of capacity loss c, the smallest of the twelve final losses rounded down to a whole per cent.

## What was seen before this file

1. The text of the two papers, the pack paper's supplementary information and its peer review file, read in full. What they print about the outcome is listed in the next section with pages. The figures that plot the outcome (the pack paper's Fig. 2c and 2d, Fig. 9b and Supplementary Fig. S7) were not read for values; the central values below rest on the printed text and numbers only.
2. The disclosures of D110, which make some predictions not blind. (1) The member listing of `OCV_Fitting.zip`, printed with file sizes, gives a rough proxy of capacity retention for packs P20.0/0.0, P45.0/0.0 and P32.5/+25.0: the ratio of the last to the first 0.1C discharge file's size is 0.946 and 0.950 for the 20 °C pair, 0.886 and 0.891 for the 45 °C pair, and 0.948 (B1, 20 °C) and 0.893 (B2, 45 °C) in the +25 K pack. A file's size grows with the discharge's length, so one minus each ratio is a proxy of the cell's final loss (5.4, 5.0, 11.4, 10.9, 5.2 and 10.7 %), probably an underestimate, since a file carries some content that does not grow with the discharge. No proxy exists for packs P32.5/0.0, P32.5/-25.0 and P32.5/-12.5. (2) The sample counts of pack 1's first 28 dynamic cycles. (3) The array lengths of the processed files (the number of recorded cycles of each pack).
3. Nothing else of the dataset: no value of any capacity, resistance, throughput or current array was opened, and no figure of the dataset's `Figures` folders.

## What the papers print about the outcome

The pack paper (Naylor Marlow, Chen and Wu 2024), main text:

- Abstract (p. 1): two modes, convergent degradation with homogeneous temperatures and, more detrimental, divergent degradation driven by thermal gradients, attributed to cathode impedance growth that is negatively correlated with temperature.
- p. 4: after 2000 cycles P20.0/0.0 loses about 25 % of its accessible (dynamic) capacity while its static capacity loss is "consistent between cells and low (~5% loss)"; P45.0/0.0 loses about 11 % of accessible capacity, close to its static (reference) capacity loss of about 13 %.
- p. 5: P32.5/+25.0 and P32.5/-25.0 lose accessible capacity faster than P32.5/0.0; reducing the gradient from 25 to 12.5 K (P32.5/-25.0 against P32.5/-12.5) reduces the loss of accessible capacity by 65 %; little difference between the positive and negative gradients.
- p. 5: in the held-apart packs, static capacity loss deviates significantly between cells, "proportional to the cell temperature"; no significant deviation in its rate with the direction of the gradient; minimal differences in the rate of capacity loss among cells cycled below 32.5 °C, and a rate that "accelerates significantly above 32.5 °C".
- p. 5: the 0.05 s resistance grows linearly by 35 to 48 % over 2000 cycles in every cell; the 5 s resistance grows faster at lower temperature; in P32.5/+25.0 the two cells' 5 s resistances diverge above 7.5 kAh of throughput, to 20 % apart; similar in P32.5/-12.5 and P32.5/-25.0.
- p. 6: in P32.5/+25.0 the current is initially higher in B2, the warm cell, and the current distribution diverges during ageing, the cells' DC resistances diverging at about 1000 cycles; P32.5/-25.0 diverges as well; the mean current difference increases in every pack with a gradient.
- p. 7: P32.5/-12.5 diverges much less than the 25 K packs.
- pp. 7 and 8 (Fig. 7 and its text): with a gradient, by the end of life the mean current through the cooler cell's branch is reduced and the warmer cell's increased.
- p. 9: in packs with a gradient the high temperature cells are discharged preferentially; in P20.0/0.0 the state-of-charge deficit doubles from about 20 % in both cells to 40 % at end of life.
- p. 11: the state-of-charge deficit of the low temperature cells is 5 % higher in P32.5/-25.0 than in P32.5/+25.0.
- p. 11: the end-of-life state of health ranges from 96 % to 86 % and is well correlated with the cycling temperature and with the loss of lithium inventory, the dominant cause of capacity loss; the largest cell degradation is about 15 %.
- p. 11: loss of lithium inventory ranges from 3.8 % (P32.5/+25.0 B1, at 20 °C) to 13.5 % (P45.0/0.0 B1); loss of cathode active material from 6.2 % (P32.5/+25.0 B1) to 10.1 % (P45.0/0.0 B1); loss of anode active material from 1.0 % (P45.0/0.0 B1) to 3.9 % (P32.5/-12.5 B1). Cathode loss dominates below 32.5 °C, lithium inventory loss above, and the two are about equal at 32.5 °C.
- p. 11: in every pack the cell with the higher peak currents shows more cathode loss; in all three uniform packs that is B1, most of all in P45.0/0.0.
- p. 11: the held-apart packs diverge in cell capacity, through rates of capacity loss that diverge with the temperature difference.
- p. 12: cathode loss is relatively insensitive to the cycling temperature (8 to 11 %).
- p. 13 (conclusions): the gradients cost both instantaneous and lifetime performance against uniform packs at the same mean temperature; the low temperature uniform packs lose dynamic performance faster but show minimal static capacity loss.

Its supplementary information and peer review file:

- Supplementary p. 1: the pairs were matched to resistance differences below 0.45 % and capacity differences below 0.85 %, except pair 3 (P32.5/+25.0) at 1.314 % (65.6 mAh).
- Supplementary p. 8 (and Peer Review File p. 6): the degradation is at no point significantly non-linear over the cycles studied.
- Peer Review File p. 6: the capacity changes by under 1 % with the temperature of measurement (about 4.88 Ah at 1C and 20 °C against 4.92 Ah at 45 °C); all checks were made at 20 °C.

The model paper (Fasolato et al. 2025):

- p. 12: one module rearranged by capacity lowered the largest temperature difference between its four cells from 0.471 to 0.227 °C and the mean standard deviation of cell current from 0.0649 to 0.0573 A, and the energy lost over 500 cycles by 5.2 % (from -7.83 to -7.42 %) and the spread of SEI resistance by 60.9 %.
- pp. 10 and 11: the cell's location is the second most important factor for long-term heterogeneity, after the initial electrode volume fractions.
- pp. 8 and 10: the largest temperature difference is taken between the cells' lumped surface temperatures and is reached at low state of charge.

## Working values behind the central values

From what the paper prints: final static losses of about 5 % at 20 °C and about 13 % at 45 °C (p. 4), little difference among cells below 32.5 °C and acceleration above (p. 5), and linear fade (Supplementary p. 8), so that L is close to 2000 c / m for a cell of final loss m. Assumed where the paper prints nothing: about 6 % at 32.5 °C (flat below the knee the paper describes) and, interpolating ln L linearly, about 8.8 % at 38.8 °C and 5.5 % at 26.3 °C.

| Set point | Central final loss | Central L at c = 4 % | Basis |
|---|---|---|---|
| 20.0 °C (four cells) | 5 % | 1600 cycles | Paper p. 4; proxies 5.0 to 5.4 % (not blind) |
| 26.3 °C (P32.5/-12.5 B2) | 5.5 % | 1455 cycles | Paper p. 5, assumed |
| 32.5 °C (two cells) | 6 % | 1333 cycles | Assumed from paper p. 5 |
| 38.8 °C (P32.5/-12.5 B1) | 8.8 % | 909 cycles | Interpolated |
| 45.0 °C (four cells) | 13 % | 615 cycles | Paper p. 4; proxies 10.7 to 11.4 % (not blind) |

The common level c: expected 4 %, possibly 3 %. The smallest end-of-life state of health is printed as 96 % (p. 11), and the proxies put the 20 °C cells at 5.0 to 5.4 %, so the smallest final loss most likely lies between 4 and 5 %. The fallback of D102 (5), used if c < 2 %, is not expected.

## The predictions

P1. The levers between the uniform packs against the bands of Stages 2 and 3.
Pass rule (D109): s2 > 0, s2 > s1, s2 exceeds the largest lever of Stage 4's warm band (+1.9097 % per K, KIT 10-90 0.33/0.33C), and s1 lies within that band's range (-3.4548 to +1.9097 % per K).
Central values: s1 +1.5, s2 +6.2 and s_b +3.8 % per K (from the working values: ln(1600/1333)/12.5, ln(1333/615)/12.5 and ln(1600/615)/25).
Reasons: from what the paper prints, the static losses of about 5 and 13 % (p. 4) give s_b; the flat region below 32.5 °C and the acceleration above it (p. 5) put most of it into s2. From the study records, 20 to 32.5 °C straddles the temperatures near which the study's earlier levers change sign (the warm band median +1.3029 % per K from 25 to 40 °C, the cold band median -3.5800 from 10 to 25 °C), which is why s1 is expected inside the warm band. Against it, the paper also prints that lithium inventory loss, which tracks the capacity loss, about equals cathode loss at 32.5 °C (p. 11), which the paper puts at 6 to 11 % across the cells (pp. 11 and 12); read that way the 32.5 °C cells lose 7 to 8 %, s1 is +2.7 to +3.8 % per K and the clause on s1 fails. With the proxies (not blind) in place of the printed 5 and 13 %, s_b is +3.0 % per K.
Blindness: not blind for the 20 and 45 °C packs (D110 (1)); blind for the 32.5 °C pack.
Expectation: uncertain. The clauses on s2 are likely; the clause on s1 is the one at risk.

P2. Which cell reaches the common level first.
Pass rule (D109): in each of the three held-apart packs the warmer cell has the shorter L.
Central values: L_w / L_c about 0.38 in both 25 K packs (615 against 1600 cycles) and 0.62 in the 12.5 K pack (909 against 1455).
Reasons: from what the paper prints, the static loss deviates between the cells of a held-apart pack in proportion to the cell's temperature, whatever the gradient's direction (p. 5), and the cell capacities diverge with temperature (p. 11). From the study records, the pair noise of the floors (sd(e) 0.0445 Geslin, 0.1041 KIT in ln L) is far smaller than the expected differences (0.96 and 0.47 in ln L).
Blindness: not blind for P32.5/+25.0 (proxies 10.7 % for the warm B2 against 5.2 % for the cool B1); blind for the other two.
Expectation: likely.

P3. The recovery coefficient.
Pass rule (D109): 0.75 <= beta <= 1.33.
Central value: beta 1.0 (plausible range 0.85 to 1.2).
Reasons: from what the paper prints, each cell of a held-apart pack loses capacity in proportion to its own temperature (p. 5), which is beta = 1. The paper also prints two effects that would raise beta above 1: the warmer cell carries more of the current (pp. 6 to 9), and the cooler cell's larger state-of-charge deficit (p. 11) means shallower cycles. Because 26.3 and 38.8 °C sit symmetrically about 32.5 °C, the curvature of P1 changes the 12.5 K pack's expected difference by under 1 % (0.484 in ln L with s1 = 1.5 and s2 = 6.2 below and above 32.5 °C, against 0.481 with their mean), so beta near 1 does not depend on the lever's shape. From the A0 power (study records, D105), at s_b = 3.8 % per K the smallest beta told from zero is 0.18 under the Geslin floor and 0.41 under the KIT floor. The proxies for P32.5/+25.0 (not blind) give that pack's own ratio as 0.95.
Blindness: partly not blind (P32.5/+25.0).
Expectation: likely.

P4. Throughput.
Pass rule (D109): in each held-apart pack the warmer cell's share of throughput exceeds 0.5, the warmer cell reaches c first, and the warmer cell's L_Ah is also the shorter.
Central values: the warmer cell's share of total throughput about 0.57 (0.55 to 0.60) in each 25 K pack and 0.53 (0.52 to 0.55) in the 12.5 K pack; its L_Ah about 0.51 of the cooler cell's in the 25 K packs and 0.70 in the 12.5 K pack (L_w / L_c times the ratio of shares). The ageing difference therefore goes with throughput in all three packs.
Reasons: from what the paper prints, the high temperature cells are discharged preferentially (p. 9), the current starts higher in the warm cell (p. 6) and the warm branch's mean current rises over life (pp. 7 and 8), while the low temperature cells keep large state-of-charge deficits (pp. 9 and 11; 20 to 40 % in the uniform 20 °C pack). A cool cell left 30 to 40 % short each discharge and a warm cell left about 8 % short give a share of 0.57 to 0.61. No share is printed, so these values are reasoned, not read.
Blindness: the shares are blind; the ageing order of P32.5/+25.0 is not (P2).
Expectation: likely.

P5. The uniform pairs against the floor.
Pass rule (D109): each uniform pack's pair difference |L_B1 - L_B2| / mean(L_B1, L_B2) is at most 8.7176 % (the Geslin floor's 95th percentile).
Central values: P20.0/0.0 7.6 %, P45.0/0.0 4.9 %, P32.5/0.0 3.0 %.
Reasons: for the 20 and 45 °C pairs, the proxies (not blind) with L proportional to 1 / m: final losses 5.44 and 5.04 % give 7.6 %, 11.44 and 10.88 % give 4.9 %; the paper prints the 20 °C pair's static loss as consistent between cells (p. 4). For the 32.5 °C pair, from the study records, the Geslin floor's mean pair difference (2.99 %). The 20 °C pair is close to the limit: a common early loss in the first interval, which the proxies cannot show, would raise its difference toward 8.5 %.
Blindness: not blind for the 20 and 45 °C pairs.
Expectation: uncertain, because of the 20 °C pair.

P6. What one temperature per cell hides (Part B).
Pass rule (D109): the resolved within-cell difference (hottest minus coldest node) at h = 10 W/(m2 K) is between 0.9 and 1.4 times 0.471 °C.
Central value: 0.524 K, which is 1.11 times 0.471 °C and 2.31 times 0.227 °C.
Reasons: from the study records, Stage 4's resolved-cell rows at 1C and h = 10 (`results/stage4_resolved_cell.json`) give 0.78654 K per W at 35 °C and 0.78664 K per W at 10 °C, so the difference is proportional to the heat to within 1e-4; interpolated to 25 °C and multiplied by the heat of D106, (5 A)^2 x 0.026647 ohm = 0.666 W, it is 0.524 K. Nothing of the model paper enters it except its conditions (1C discharge, 25 °C ambient).
Blindness: not affected by D110.
Expectation: likely.

P7. Half a kelvin across a four-cell module (Part C).
Pass rule (D109): under the Geslin floor at 0.471 °C with the registered offsets, (a) the thermal share is below 5 % at both band medians, and the median gap with the thermal term exceeds the median without it by less than one percentage point at both; (b) the paired comparison of the two arrangements needs more than 1,000 pairs at both band medians; and (c) no lever of the band implies a relative change in the module's mean cell ageing rate of 0.1 % or more between 0.471 and 0.227 °C.
Central values, all from the study records: (a) thermal shares 0.52 % at the warm median (+1.3029 % per K) and 3.83 % at the cold median (-3.5800), from D107's formula with v_T = 0.030811 K^2 and sd(e) = 0.0445 (the share reaches 5 % at |s| = 4.12 and 10 % at |s| = 5.98 % per K); gap increases of about 0.02 and 0.17 percentage points in the mean, the median's expected to be of the same size. (b) About 390,000 pairs at the warm median and 6,900 at the cold median. (c) The largest lever of the band before Part A, -11.59 % per K (KIT, 10 to 25 °C), implies 0.016 %; 0.1 % would need |s| of about 29 % per K.
Reasons: the gap's increase and the pairs come from a second-order expansion: for four independent normal deviations of standard deviation sigma = sd(e) / sqrt(2), offsets t_i summing to zero raise the expected range by 0.343 times the sum of t_i^2 over sigma, and the range's standard deviation is 0.880 sigma; with the paired test's 2.80 standard errors, n follows. The registered noise has D61's log-normal shape, which may move (b) by a factor of about two; even so both medians stay above 1,000 pairs. At the predicted s2 of +6.2 % per K (Part A) the share would be about 11 % and about 770 pairs would be needed; these are unscored.
Blindness: not affected by D110.
Expectation: likely.

## Beside the 5.2 %

Not scored. For each lever of the band, D107 (4) sets beside the model paper's 5.2 % the change in the hottest-to-coolest ln-lifetime difference between the two arrangements (|s| x 0.244 K: 0.32 % at the warm median, 0.87 % at the cold median) and the relative change in the module's mean cell ageing rate (0.0002 % and 0.0015 %). The expectation is that temperature alone, through any measured lever, accounts for a change several times smaller than 5.2 % on the first measure and thousands of times smaller on the second; the compared quantities differ, since the paper's is the change in a simulated module's energy loss after a rearrangement that also changed its currents.

## Intervals (D103, restated)

The noise of the uniform pairs, sigma^2 = sum over the three uniform packs of (ln L_B1 - ln L_B2)^2 / 6, with sd(e)_u = sqrt(2) sigma. Registered: a parametric bootstrap of 100,000 draws, each with sigma*^2 = 3 sigma^2 / X (X chi-square with 3 degrees of freedom) and each cell's ln L* = ln L + sigma* z; every derived number is recomputed from the draws and its interval is the 2.5th and 97.5th percentiles. Beside: Stage 2's form, s ± 1.96 se and ± 3.182 se; the bootstrap at each floor's fixed cell scale (Geslin, KIT); a cell's own L times exp(±1.96 sigma); the warmer cell's share ± 1.96 times the spread of the uniform cells' shares about 0.5. With one pack per condition no significance is claimed.

## Unscored expectations

- The noise of the uniform pairs: sigma about 0.04 in ln L (sd(e)_u about 0.055), between the Geslin and KIT floors, from the proxies of the 20 and 45 °C pairs (not blind).
- Position: B1 shorter-lived than B2 in the 20 and 45 °C packs (pi_u < 0), from the paper's statement that B1 saw the higher peak currents and more cathode loss in every uniform pack (p. 11) and from the proxies (not blind).
- The first interval and the record without it (D104) change no verdict.
