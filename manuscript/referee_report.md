# Referee reads (Brief 39, Part M7 (4))

Two referee reads were made, each by a separate agent started fresh, which read the compiled manuscript, the
supplement and the eight figures, used no web and no other file, and wrote as a referee for an applied energy journal.
Written 21 December 2026 (UTC). The record in `DECISIONS.md` is D136.

## Read 1: on the first complete draft

Recommendation: major revision.

The text of this report was not kept as a file, so it is not reproduced here. Its points, as noted while the changes
were made, and what was done with each:

Changed in the manuscript:

- The LFP lever's sign was described the wrong way in two places (Results and the section on failed predictions):
  corrected to "lives shorter when warmer from 15 to 25 C".
- "Median lever" of the warm band read as a signed value: now described as the lever at the median magnitude, with the
  band's levers taking both signs and its signed median given (Methods, Table 2 note, Fig. 3 caption, abstract).
- Test 32 is labelled unaged while its file lists the aged cell: stated in the Methods, the Limits, the Fig. 7 caption
  and the supplement's product table, with the post hoc check of Section S6.
- Comparison with Fasolato et al.: set maximum against maximum (1.99 K measured at 25 C and 0 mOhm against the
  0.471 K simulated at 1C).
- Devie et al. read as C/5 capacity; Gogoana et al. given their 4.5C condition; Naylor Marlow et al. given the
  difference between accessible and low-rate capacity; Klein et al. given as pulse currents up to 1.4 (LFP) and 1.8
  (NMC) times the average.
- Units (C, K, mOhm) and symbols in the figures.

Disclosed in the Limits or Results, without new analysis:

- the offsets' standard deviations lie below every test's rest floor; four of the nine registered modules resolve their
  spread and three had settled;
- the offsets are treated as thermal alone, though current imbalance ages a cell by itself;
- the shares carry no interval; the floor's own bootstrap interval is given;
- the registration is the repository's commit history, not a third-party record;
- the share under the lever measured inside packs, 0.19 to 4.32 % in the nine modules, from the registered results;
- comparing modules' first-to-last gaps is a weak design, and a regression within modules was not computed.

Not done, because each needs new analysis: propagation of uncertainty into the shares; the share as a function of the
temperature variance; a regression design for modules; calibration by resampling; a throughput lever; Monte Carlo
standard errors; the module tests' duty cycle in the Methods; why KIT has 47 registered pairs; archiving version 1.7.0.

## Read 2: on the revised manuscript

Because the first report's text was not kept, a third agent read the revised manuscript as a referee. Its report
follows as it was returned.

    Referee report

    Manuscript: "How much of the lifetime divergence between parallel lithium-ion cells can temperature explain? A registered analysis of six public datasets"

    1. Summary of the claims

    The paper sets three quantities against each other, using six public datasets:
    - the "floor": lifetime scatter between duplicate cells under one protocol;
    - the "lever": s = -d ln L/dT, the change in lifetime per kelvin;
    - the "availability": the temperature spread between four cells in parallel.

    From their product it computes the "thermal share" of the variance of lifetime within a parallel module, the rise of the first-to-last gap, and the sample sizes an experiment would need. The headline claims are:
    - duplicate cells differ by 3.0 % on average and 8.7 % at the 95th percentile;
    - levers between 25 and 40 °C take both signs, median magnitude 1.30 %/K;
    - between 10 and 25 °C, colder cells mostly live shorter, median 3.58 %/K;
    - inside two-cell packs held 12.5 or 25 K apart, the warmer cell ages faster at +5.34 %/K, matching +5.15 %/K between uniform packs;
    - four parallel 21700 cells sit 0.47 to 1.64 K apart over a discharge;
    - at the median levers, temperature carries 0.011 to 1.73 % of the within-module lifetime variance in nine registered modules, and at most 5.9 % in any of 54 tests;
    - 3 duplicate pairs held 5 K apart in a 10 °C chamber would measure the effect.

    The paper also states that its 64 predictions were registered, of which 42 held, 20 failed and 2 could not be scored.

    The bookkeeping is unusually transparent. I re-derived many of the numbers from the tables and they are internally consistent (details below). However, the central answer comes from a non-interacting surrogate model, not from lifetimes measured in parallel modules, and that surrogate is fed with:
    - temperature offsets below the measurement's own resolution;
    - levers taken from other cells, other formats and secants over 15 K;
    - the smallest available floor, taken from a third cell.

    The title, abstract and conclusions present this as an empirical answer. Several comparisons with the literature do not compare like with like, and a number of statements are inconsistent with each other or with the tables.

    2. Recommendation

    Major revision.

    3. Major points

    M1. The title question is answered by a model, not by measurement. Section 2.6 computes the share from ln Li = ln L0 - s ti + ei, with independent cells, constant offsets and no electrical coupling. No lifetime of a cell inside a parallel module of the 21700 type was measured: the module dataset has "no lifetime" (Table 1). The only parallel-pack lifetimes are three Kokam pouch packs with gradients of 12.5 to 25 K imposed by plates.

    The Introduction motivates the study with the coupling itself: "a cell that loses capacity or gains resistance faster than its neighbours shifts current onto them", and a 20 % resistance mismatch costing about 40 % of cycle life [1]. Yet the product leaves out exactly this feedback. A warmer cell carries more current, ages faster, gains resistance and sheds current, so the thermal term may amplify or damp over life. The Limits concede part of this ("It treats each offset as thermal alone ... the levers between chambers hold no throughput term") but not the closed-loop dynamics.

    Fix:
    - Reframe the title, abstract and conclusions as "an estimate under an open-loop, independent-cell model".
    - Or add at least a coupled electro-thermal-ageing simulation of the four-cell module (e.g. the published model of [4] or [5]) to bound how much the feedback changes the share.

    M2. The temperature offsets that enter the product are below the measurement's resolution, and the choice of averaging window is not justified. These are the offsets behind the abstract's "0.026 to 0.125 K" (Section 3.4, Table S3).
    - Resolution: the Limits state that these standard deviations lie "below the rest floor of every test" (rest floor 0.14 to 0.27 K). Of the nine modules, only 4 resolve their spread and the rises had settled in only 3.
    - Size of the sensor correction: Table S4 shows that the rest-offset correction alone moves the mean spread by several tenths of a kelvin. For example, test 7 Smean 0.266 against Umean 0.615, and test 9 1.522 against 1.065. That is larger than the offsets themselves.
    - Averaging window: the offsets are cycle means, including the rests, while the spread reported in the abstract is a discharge mean. At 10 °C and 3 mΩ (test 13), Smean is 1.722 K but the offset standard deviation is about 0.12 K. The product therefore uses a quantity roughly an order of magnitude smaller than the headline spread.
    - The largest warm-band offset sits in an unexpected module: 0.13 K at 25 °C and 0 mΩ (test 53), larger than at 25 °C and 3 mΩ (0.09 K). Fig. 5b shows position 2 of what appears to be this module reading about 0.3 to 0.4 K below the others through charge and rest. That pattern looks more like a sensor or contact offset than like heat generation.

    Fix:
    - Justify the averaging window physically, i.e. what temperature the lever refers to.
    - Give the share under discharge-only offsets and under the rest-uncorrected offsets as a sensitivity range.
    - Propagate the thermocouple offset uncertainty into an interval on the share.
    - State plainly in the abstract that the offsets are not resolved by the data.

    M3. Transferring the levers is the dominant uncertainty, and the abstract does not convey it.
    - Origin of the levers: they are secants over 15 K (KIT, 18650 HG2) or 10 K (Sandia), each held for a whole life. They are applied as local derivatives to sub-kelvin offsets in LG M50T 21700 modules whose duty cycle is not stated (see M8).
    - Spread within one cell family: inside one cell family the sign flips with charge rate (Section 3.2). The steepest cold lever (-11.59 %/K) comes from a 1.67C charge, a lithium-plating regime.
    - Effect on the share: because the share scales with s², the band spans more than three orders of magnitude in share (Fig. 7a). Reporting "the median" as the headline hides this.
    - Choice of median lever: the only lever measured for the quantity actually at issue, a differential inside a parallel pack, is +5.34 %/K. The paper sets it aside as one "which neither band holds". The reason for preferring the band medians as the headline is not argued.

    Fix:
    - Report the share range across each band (or a credible interval over the band) in the abstract next to the median.
    - Justify why chamber secants of other cells are the right lever for M50T offsets.
    - Discuss the plating regime explicitly.
    - Consider making the within-pack lever a co-primary case.

    M4. The floor used in the product is the smallest available, from a different cell at a different temperature, and its σ is not clearly derived.
    - Where it comes from: the dynamic-cycling floor (NCA/SiOx-graphite, 35 °C) is "copied, not recomputed" from the author's own unreviewed Zenodo record [15] (S1).
    - How it is used: it is applied to M50T modules at 10, 25 and 40 °C, and to a 10 °C experiment (Section 3.5), even though Nikolov et al. [28], cited in Section 4.3, show that between-cell variance depends on temperature.
    - Comparison with other data: the KIT floor (7.3 %, 20.5 %) and the uniform packs (7.28 to 11.00 %) are two to three times larger.
    - The σ: "σe = 0.045 the floor's root mean square pair difference" matches the 95th percentile under a half-normal (8.7/1.96 = 4.4 %). The mean would give about 3.8 % (3.0/0.798), and the KIT 0.104 likewise follows from 20.5/1.96. Section 2.3 says the symmetric log-normal shape has "the floor's mean and 95th percentile", which over-determines a one-parameter shape. The choice changes every share by a factor of about (0.045/0.0376)² ≈ 1.4.
    - Inconsistent gap: under Gaussian per-cell noise with pair RMS 0.045, the median range of four cells would be about 6.3 % of mean life, not the reported "4.8 % of the mean lifetime from the floor alone" (Section 3.4).

    Fix:
    - Recompute the floor in this paper rather than copying it.
    - State exactly how σe and the simulated noise distribution are derived.
    - Explain the 4.8 % gap.
    - Give the shares with an interval over the floor's bootstrap (2.1 to 3.9 % for the mean, Section 4.4).
    - State in the abstract that 3.0 % is the smallest of three measured floors. The abstract currently says "Duplicate cells under one protocol differ in lifetime by 3.0 % on average" as if this were general.

    M5. The proposed experiment measures the lever, not the thermal share, and its size is overclaimed.
    - The text contradicts itself on what the experiment measures. Section 2.6 says "the experiment that would measure the lever directly". The abstract-like summary (line 77 to 78: "the experiment that would measure the thermal share directly is small: 3 duplicate pairs held 5 K apart") and the Conclusions ("the experiment that would measure its share directly is small") say otherwise. Section 4.2 also says it "can" measure the thermal share.
    - "3 pairs" rests on every favourable assumption at once: the smallest floor, the cold median lever from other cells, a floor measured at 35 °C used at 10 °C, and power computed for a known σ with 2 degrees of freedom.
    - Against the KIT floor the same design needs 5 pairs. The warm band at 2 K needs up to 1,042.

    Fix:
    - Correct the wording everywhere.
    - Present the sample size as a range over floor and lever.
    - Add the uncertainty of σ at n = 3, plus a pilot or adaptive design.

    M6. The module-pair "detection" numbers come from a deliberately weak design.
    The Introduction and Section 3.4 state "2 × 10^4 to 6 × 10^8 pairs", and Section 4.1 says "would need millions of them". Section 3.5 itself concedes that "A regression of each cell's lifetime on its own offset within modules would use more of the data and need fewer modules; it is not computed here."

    Also, "millions" is wrong for the warm modules: Table S3 gives 905,431 pairs at 25 °C and 0 mΩ.

    Fix: compute the within-module regression design, or remove the module-pair numbers from the Introduction and Discussion.

    M7. The like-for-like comparisons with published work fail in several places.

    (a) Fasolato et al. [5], 0.471 °C:
    - Section 3.4 says "The measured spread does less than the spread a published model simulated ... 0.471 °C".
    - Section 4.3 says the measured maximum spread at 25 °C and 0 mΩ is 1.99 K, "above the 0.471 °C maximum".
    - The first sentence compares the model's maximum instantaneous spread, converted somehow into offsets, with cycle-mean offsets.
    - The second compares two maxima.
    - The conversion of 0.471 into a share (0.52 % and 3.83 %) is not described.
    - Fix: compare like quantities, explain the conversion, and use K for temperature differences.

    (b) Rüwald et al. [10]: "That halving and the shares found here differ by an order of magnitude." A halved standard deviation corresponds to a thermal share of variance of about 75 % under independence, against at most 5.9 % here. That is more than an order of magnitude, and it compares a standard-deviation ratio with a variance share. Fix: convert both to the same measure.

    (c) Gogoana et al. [1]: Section 4.3 calls the measured spread "close to" their 0.7 °C between two cells under an 11 % current imbalance. The cells, the cell count, the rate and the spread definition all differ. Fix: soften the wording or match the definitions.

    (d) Baumhöfer et al. [8] and Devie et al. [9]: these are said to "bracket" the floor. The worst-to-best ratio of 48 cells (about 0.75) is a range over 48 cells, not a pair statistic. Under the dynamic-cycling floor, the expected range of 48 cells would be about 14 %, so [8] in fact points to a floor about twice as large. Fix: compute the comparable statistic.

    M8. The module test protocol is not described. Sections 2.1 and 2.4 give neither the charge and discharge currents, their duration and profile, nor the rest schedule of the module tests. Fig. 5 shows a cycle of about 8.5 h with charge and discharge phases, but no C-rates. Without the protocol, the reader cannot judge whether the KIT and Sandia levers, which are rate-dependent by the paper's own account, apply. Fix: add the protocol, and say which KIT protocols are closest to it.

    M9. Some claims about the thermocouple and the interior of the cell are modelled but presented as measured.
    - The abstract-like summary ("a surface thermocouple understates a cell's mean temperature by about 0.27 K while changing the spread between cells by about 2 %"), contribution 3 ("with what a surface thermocouple understates"), the Conclusions and Section 4.1 ("a median 0.64 K inside each cell lies out of any surface sensor's sight") all rest on a resolved-cell model.
    - That model uses a fitted loss coefficient whose fits "disagree beyond their intervals in 50 of 63 cells" (Section 4.4).
    - The range "−0.059 to 0.411 K" includes cells where the surface reads warmer than the mean.

    Fix:
    - Label these results as model estimates.
    - Explain why a single-exponential cooling fit is adequate when 50 of 63 cells fail it.
    - Give the sensitivity to h.

    M10. Several conclusions from three packs and from underpowered replicates overreach.
    - (a) "each cell ages by its own temperature" (abstract-like summary, Section 3.2, Conclusions) rests on three packs, each run once, at 2C, with plate set points as the temperature. The bootstrap intervals (for example β = 1.04, 0.82 to 1.31) come from resampling within three packs. Their coverage is "not measured" (Section 2.7), and what is resampled is not stated. Fix: state what is resampled, and qualify the claim.
    - (b) Section 4.1 warns a BMS against reading a temperature difference as a state-of-health difference, on the evidence that "in the KIT data it reached end of life first in 40 % of pairs". These replicates were in separate oil pools, not in a pack. Section 3.2 shows the test could not detect a lever below 6.56 %/K. Absence of detection is not evidence of absence. Section 4.3's "we find none between a replicate's temperature and its lifetime at KIT" has the same problem. Fix: rewrite both as "could not be detected".
    - (c) "in a cold module the warmer cell is the one that lasts" (Section 4.1) generalises from 18650 secants with one opposite-sign chemistry (LFP, +3.37 %/K) to modules of another cell. Fix: qualify it.

    M11. The statements about where the share passes 5 % contradict each other.
    - Lines 70 to 73: "past 5 % only under the cold band's largest lever, and at most 5.9 % in any of the 54 module tests".
    - Section 3.4 states the 5.9 % occurs "at the band's median", in a mixed-chemistry module at 10 °C and 3 mΩ. So the share does pass 5 % under a median lever, in one of the 54 tests.
    - The 54-test product also applies NMC-cell levers to NCA and mixed modules. It also treats the aged-cell offsets as thermal, though Section 3.3 shows the aged cell adds 0.141 K to the spread.

    Fix:
    - Scope the first sentence to the nine registered modules.
    - Discuss whether the 54-test maximum is meaningful given chemistry and ageing.

    M12. The registration claim needs qualifying, and the registration has internal problems.
    - (a) The registration is the author's own Git history, and version 1.7.0, which holds Stage 8, is "on GitHub only" (Data availability). A Git history can be rewritten. Fix: archive version 1.7.0 with a DOI before acceptance, and consider qualifying "registered" in the title.
    - (b) Three of the 20 failures were "expected by its own predictions" (Section 3.6). Registering predictions that are expected to fail inflates the "failed" count and blurs what the record means. Fix: report them separately.
    - (c) Stage 2 P6, scored "held", reads "No protocol's s exceeds 7.7 % per K, so at every protocol Stage 1's largest module offer of 0.391 K implies a divergence below the 3.0 % mean floor." The cold-band KIT lever is −11.59 %/K, and 0.1159 × 0.391 ≈ 4.5 %, above the 3.0 % floor. The verdict holds only under a signed reading that defeats the stated purpose. Fix: rescore or explain.
    - (d) The analysis plan itself changed in response to failures: "These failures are why the product is computed over bands of levers" (Section 3.6). That is legitimate, but the band construction and its median rule are then not confirmatory in the sense the title implies. Fix: say so.
    - (e) Section 2.8 says "Every verdict agreed in every stage", and the next sentence reports a comparison that "failed twice under its registered rule". Fix: separate verdict agreement from numerical agreement.

    M13. The interval calibration shows under-coverage, which is not acknowledged. Section 2.7 reports that the lever intervals held the planted lever "in 65 of 72 cases". That is 90.3 % for nominal 95 % intervals, and the binomial probability of 65 or fewer is about 0.06. These intervals carry the "both signs" claim. Fix: acknowledge the under-coverage, widen the intervals or justify them, and recheck which warm-band levers exclude zero.

    4. Minor points

    m1. Contribution 2 (lines 42 to 44) says "40 levers measured between test conditions". Table 2 and Table S1 include five levers that are not between conditions: three fast-charge within-policy levers, the inside-pack s_w and the position-free s_pf. Several of the 40 are also not independent:
    - s_b (20 to 45 °C) combines s1 and s2;
    - s_pf is a subset of s_w;
    - the pooled fast-charge levers repeat the per-dataset ones.
    Fix: correct the wording, and state the number of independent levers.

    m2. Abstract: "Between 25 and 40 °C the levers take both signs" includes the Sandia NMC lever from 25 to 35 °C. "Between 10 and 25 °C colder cells mostly live shorter" includes the three Sandia levers from 15 to 25 °C. The cold median is quoted without its sign ("a median 3.58 % per K"), while Table 2 gives −3.58. Fix: state the signs and the temperature windows.

    m3. The two ranges in the abstract refer to different sets and windows, and nothing says so.
    - "sit 0.47 to 1.64 K apart on average over a discharge" is the range of Table 3 cell means over all 54 tests, discharge only.
    - "offsets ... standard deviations of 0.026 to 0.125 K" covers the nine registered modules and is a cycle mean.
    Fix: say so. Also, Table S3 gives the standard deviations to two decimals (0.03 to 0.13). Give three decimals to match the text.

    m4. Section 3.3, "mixing the chemistries adds 0.238 K, and the aged cell 0.141 K": I could not reproduce either from Table S4.
    - Ageing, simple contrast: Aged minus Unaged is 0.147 K under the labels and 0.121 K if test 32 counts as aged.
    - Mixed against NMC is 0.224 K, against NCA 0.295 K, and against their mean 0.260 K.
    - The mixing effect has no interval, unlike the others.
    I did reproduce the other two effects: 3 against 0 mΩ, 0.868 K, and 40 against 10 °C, 0.226 K.
    Fix: state the contrasts and coding used, and give the interval for mixing.

    m5. Stage 8 P7 (Table S2) refers to "the 19 tests with one aged cell". Table S4 lists 27 tests labelled aged, and Section 2.1 describes ageing as "one aged cell in position 4" for half of a full factorial. Fix: reconcile the two.

    m6. The lower end of the headline share range (0.011 %, at 25 °C and 1 mΩ) is test 32, whose ageing status is undecided (Section S6). Fix: say so where 0.011 % is quoted, and give the share under the other reading.

    m7. Section 3.3 says the spread falls "as the ambient warms". At 0 mΩ, Table 3 gives 0.47 K at 10 °C and 0.53 K at 25 °C, so the pattern is not monotone. Fix: qualify the statement.

    m8. Section 3.2, "the lever within a policy carries 0.6 % of the variance between policies", is unclear. The interval of s_b (+0.88 to +17.63 %/K, Table S1) is not given in the text, though it is far wider than that of s_w. Fix: define the 0.6 %, and give the interval.

    m9. Section 2.7 lacks two things. It does not state over which pairs the split-pair calibration was run at 3 pairs, the case behind the headline. It does not state the module-pair calibration range at the largest sample sizes (up to 6 × 10^8). Fix: add both.

    m10. Section 2.5 and Fig. 6 do not add up on cell and test counts. The loss coefficient is given "over 63 cells", while 18 NMC tests have 72 M50T cells. Fig. 6 uses "15 tests", but only 14 markers are distinguishable in Fig. 6a. Fix: state which cells and tests are excluded and why.

    m11. Several Stage 7 and Stage 8 predictions scored as held are not reported in the main text: Stage 7 P6 ("What one temperature per cell hides") and Stage 8 P6 (inner against outer cells). Stage 7 Part B ("end-corrected field") is not described anywhere in the Methods. Fix: report the values or point to them.

    m12. Mixed terminology:
    - "Thermal share" means a divergence compared with the floor in Stage 4 (Table S2: "a thermal share above the 3.0 % mean floor", "detectable one (above 8.7 %)"), but a fraction of variance in Stages 7 and 8.
    - The coined terms "floor", "lever" and "availability" are idiosyncratic.
    Fix:
    - Use one definition of the thermal share throughout.
    - Introduce the coined terms alongside the standard ones (cell-to-cell lifetime variability, temperature sensitivity of lifetime, inter-cell temperature spread).
    - Reduce the process narrative (stage numbers, D-entries) in the main text.

    m13. Units: use K for temperature differences throughout, for example "0.471 °C" (Sections 3.4 and 4.3, Stage 8 P1c) and "0.7 °C" (Section 4.3). In the text, "β =- 0.09" (Section 3.2) and "β =-0.09" (Fig. 4 caption) are mis-typeset. In Fig. 4a, the axis label "dT" should be ΔT.

    m14. Fig. 2:
    - The caption says "Diamonds: the two cells of each uniform pack", but each diamond is one pack's pair difference.
    - The diamonds and the dynamic-cycling markers are placed at arbitrary heights (y = 2 and y = 20) on a "Pairs" axis.
    - The three datasets use different lifetime definitions (EFC to 90 % SOH; cycles to 4 % low-rate capacity loss), and the shared x-axis does not say so.

    m15. Fig. 3: the grey "Packs held apart" group mixes three between-pack levers and two inside-pack levers that are not independent (see m1). Mark them differently. Also, the two band-median lines run across groups they do not apply to.

    m16. Fig. 4b:
    - The legend shows only the square marker for "packs held apart", while the plot uses square, diamond and triangle.
    - The labels "B1" and "B2" are not defined in the text, which says "one position" and "the other".
    - The x-axis runs to 65 °C with no data above 45 °C.

    m17. Fig. 5:
    - The caption does not identify the tests shown in panels (a) to (c). I infer tests 5, 53 and 30.
    - The rises include negative values down to about −0.55 K, and spikes at about 1.7 h and 7.8 h that appear in all four positions at once. These are consistent with artefacts in the ambient channel. Explain them, and state whether they enter Smean and the cycle-mean offsets.
    - The y-label "Rise above the ambient" omits that the values are rest-corrected.
    - "Time from the charge" should read "time from start of charge".

    m18. Fig. 6b: the x quantity "Spread of the surface rises" reaches only about 0.97 K, while Smean in Fig. 6a reaches 1.72 K for the same tests. So it is a different quantity, possibly the range of the discharge-mean rises. That range is in turn inconsistent with the offset standard deviations of Table S3: a range of 0.97 K among four values implies a standard deviation of at least about 0.34 K. Fix: define it, and reconcile it with the offsets used in the product (see M2).

    m19. Fig. 8: the legend overlaps the "35 °C chamber, KIT floor" curve. The curves run to 10 K, beyond the range where a linear local lever is defensible. The flat lower limit at n = 3 is a property of the test, not of the physics, and the caption should say so.

    m20. Fig. 7: the legend's colour patches do not indicate that dashes show each lever of the band and dots the median. A short key per panel would help. Panel (c) spans 10^2 to 10^12; consider noting which designs are practical.

    m21. The Gogoana et al. figure in the Introduction ("a 20 % difference in internal resistance cut the pair's usable cycle life by about 40 %") should give the conditions, as it is the paper's main motivation.

    m22. The manuscript is incomplete for submission. The corresponding e-mail, the AI declaration and the CRediT statement are marked "[GAP]". The Sandia data were "shared by Battery Archive on request"; say how a reader obtains the same files. The paper relies on three of the author's own unreviewed Zenodo records [15, 26, 27] for inputs that enter the headline numbers. The derivation of at least the floor should appear in this paper or its supplement.

    m23. Section 3.1 gives the KIT floor over "47 registered pairs" and "all 142", while 12 protocols × 4 temperatures × 3 cells implies 144 pairs. Say which two are missing. Also, the KIT floor pools sets from 0 to 40 °C, unlike the single-temperature dynamic-cycling floor; state this.

    m24. Section 4.1 claims that busbars and contacts of low and equal resistance "remove most of the thermal term". This was not tested: the 0 mΩ condition still has the holder's own resistance. Fix: phrase it as an inference.

    5. Numbers I checked and found consistent

    These need no change:
    - Table 4 totals against Table S2: 64 registered, 42 held, 20 failed, 2 unscored, per stage.
    - The four failure groups of Section 3.6: 8 + 4 + 4 + 4 = 20.
    - Band memberships, and the medians +1.30, −0.42 and −3.58 %/K, from Table S1.
    - Table 3 cell means, rest floors and counts above 3F against Table S4. Also from Table S4: 35 of 54 tests exceed 3F; Smean range 0.250 to 2.255 K, median 0.782 K; warmest cell in position 1 in 16 of 18 tests at 3 mΩ.
    - Shares at the medians, at +5.34 %/K and at −11.59 %/K, against the Table S3 standard deviations.
    - The inside-pack lever +5.34 and the position-free lever +5.28 %/K, from the cycle counts in Section 3.2.
    - The duplicate-pair sample sizes of Section 3.5 (3, 6, 6, 25; 5, 19, 23, 128; 6 to 1,042) under a paired test with pair RMS 0.045 and 0.104.
    - The 28 error degrees of freedom of the factorial.
    - The ratio 6.56/1.30 = 5.0.

### What changed after read 2

Wording only; no number, analysis, prediction or verdict changed.

- M1: the Limits now say the share comes from a model of independent cells with constant offsets, without the feedback
  by which a warmer cell carries more current, ages faster, gains resistance and sheds current.
- M5: the experiment is described as measuring the lever over a module's range of temperatures, and so the share; its
  size of 3 pairs is said to rest on the most favourable floor and lever, larger against the KIT floor or the warm
  levers, with the floor's scatter taken as known (introduction, Discussion, Conclusions).
- M6: "millions" removed from the Discussion; the regression within modules is named as needing fewer modules and not
  computed.
- M7: Fasolato et al. (the 0.471 K given as evenly spread offsets, and K for differences), Gogoana et al. ("of the
  same order", cells of another type), Devie and Baumhöfer et al. ("cannot be compared directly"); Rüwald et al.
  ("not the same measure ... and far larger").
- M9: statements about the thermocouple's understatement and the inside of a cell labelled as the cell model's.
- M10: "each cell ages by its own temperature" limited to the three packs; the KIT replicate result given with its
  detection limit and the separate baths; "we find none" replaced by "we could not detect one"; the cold-module
  statement made conditional on the levers carrying over.
- M11: the 5 % statement scoped to the nine registered modules, and the largest share over the 54 tests stated as at
  the median levers.
- M12 (d) and (e): the bands and their median rule stated as chosen after the earlier failures and registered before
  the stages that use them; agreement of the two codes stated as agreement of verdicts.
- M13: the coverage of the lever intervals stated as below nominal.
- m1: the 40 levers described as mostly between conditions and not all independent.
- m7: the spread described as lower in warmer air in most conditions.
- m13: beta typeset; Fig. 4a axis label uses Delta T.
- m14: Fig. 2 caption says what each diamond is and that its height is arbitrary, and points to the lifetime
  definitions.
- m17: Fig. 5 axis reads "time from the start of charge".
- m24: the busbar statement made an inference.

Not done, each because it needs new analysis, a check against the raw data, or the author's decision, and listed for
him in the state document: M1 coupled simulation; M2 shares under other averaging windows, without the rest
correction, or with thermocouple intervals; M3 the share range across each band in the abstract (the abstract is at
its word limit), a discussion of plating, the inside-pack lever as a co-primary case; M4 recomputing the floor here,
the derivation of sigma_e, the 4.8 % gap; M6 the within-module regression; M8 the module tests' protocol; M12 (a)
archiving v1.7.0 with a DOI, (b) separate reporting of the three expected failures, (c) Stage 2 P6 under the cold
band; m2 and m3 signs and windows in the abstract; m4 the factorial contrasts; m5 the count of tests with one aged
cell; m6 the share of test 32 under the other reading; m8, m9, m10, m11, m12 (one definition of the thermal share),
m15, m16, m17 (panel tests, negative rises and spikes), m18, m19, m20, m21, m22 (the three marked gaps are the
author's), m23.

## After the author's answers of 22 December 2026

The author set which of the second read's points to take up now, from existing results; which to leave to a registered
Stage 9 (M2, the share's range over the bands and the floor, the floor recomputed, the within-module regression); which
to state as limits (M1, M9's sensitivity, M13's recheck); and kept archiving v1.7.0 (M12 (a)) as his own decision. What
was done with every point is listed in `STATE.md`, and the record is DECISIONS D137.

## Read 3: after Stage 9, 23 December 2026

A fresh agent that had seen no drafting read the rebuilt main text, supplement and figures (text extracted from the PDFs of that day) and wrote a report. Its recommendation was major revision: "The arithmetic and internal consistency are exemplary", but the headline rests on a window the paper cannot fix, a lever assignment at 25 °C, an error model whose bands are not ordinary confidence intervals, and a rest correction whose premise holds in few modules. It recomputed every share of Table S3, the floor's shape, the band ends, N and the 248 ratio, the pair counts and Table 3 against Table S4, and found them consistent. Its points, in short, and what was done (no new analysis was allowed in this pass):

- M1 (the answer depends on the window): done in wording. "A small share that varies with the window" in the abstract and Introduction; the Conclusions add that 11 of 54 tests reach 5 % over the discharge, all at 10 °C; "the exception" is said of the nine registered modules only.
- M2 (blindness of the window choice): done. The Methods now say the ninth stage was registered before any cell's mean over a charge or a rest was computed, and that the eighth stage had plotted the four rises through the whole cycle of three of the nine modules (Fig. 5). The registered window stays the registered case.
- M3 (window definitions; rests dilute v_T): done. Each window's start and end are stated (the registered cycle leaves out the first rest; the repeated cycle leaves out the rest after the charge; the weight is the magnitude of the cell's own current), and the Limits say part of the difference between windows is the weight of the rests.
- M4 (error model): partly done. The threshold is now described as the 95th percentile of the standard deviation of four offsets made of error alone; the range beside a share is described as what it is (every set of true offsets within the 95 % region of the errors); "upper estimate" is replaced by "biased high", since the true share can lie above the point. Open, needs analysis: a proper interval for the share, the share less the error's mean contribution in the text, and whether u is too large (the referee's Fig. S1c argument).
- M5 (rest correction; "settled"): partly done. "Settled" is defined in the Methods (every cell's reading changes by less than 0.05 K over the last ten minutes of the rest). Open, needs analysis: F against the residual decay from the fitted h; the shares in the settled subset and with other baseline windows.
- M6 (one thermocouple in the module at 25 °C and 0 mOhm): open, needs analysis.
- M7 (lever assignment at 25 °C; chemistry rule; local versus secant lever): partly done; the Limits say the 25 °C modules take the warm band as registered though the cold band's steeper levers bound them too. The shares under the cold band at 25 °C are not in the results.
- M8 (joint envelope; protocol-matched levers as the main case): open; the Limits say there is no joint interval. Not in the results.
- M9 (end-of-life thresholds differ): done as a limit.
- M10 (which floors; thermal part of the floor; 45 of 47 pairs; KIT interpolation): open; not changed in this pass.
- M11 (test 32 sets range ends; cross-reference): done. Test 32 is named as the least favourable module of the design; the Limits now say the registered analysis gives the ageing factor's effect under both readings and that test 32's share under the other reading is not computed.
- M12 (independence of the factorial's intervals; model-adjusted effects): the effects are already called differences of the model's level means; the reuse of cells is stated. A model with a cell effect is new analysis, open.
- M13 (prediction reporting): partly done. "with its rule and value in Table S2" corrected to "as registered", since Table S2 gives no values; "each changed what the next analysis asked" limited to the stages before the last; the disclosure now names the chat application; the power that decided P8 is printed to four decimals (0.8504). Open: values in Table S2; a third-party deposit per stage (the author's decision).
- M14 (overstated cell-model and experiment claims): done. "within a median 2 %"; the 35 °C design settles the warm sign only if its lever is as large as the band's median; the split pairs measure the lever and the regression the share; the module counts carry their conditions in the Introduction and highlights, and left the abstract.
- Minor: m1 one name (the registered cycle is also called the whole test, said once in the Methods); m3 the two cross-references now resolve (Section S1 gives the data article's printed protocol and the network's resistance and convection coefficients); m6 the missing verb fixed; m8 Table 1 now says the spread inside a cell is modelled; m10 Fig. 2's caption points to Sections 2.1 and 2.2; m16 position 1 named; m19 the 142 cases defined; m22 "low and equal" now "low"; m23 the archive reference no longer implies a DOI for 1.8.0. The others (m2, m4, m5, m7, m9, m11 to m15, m17, m18, m20, m21, m24, m25) are left as they are in this pass: some are figure work (m11 to m13, m25), some ask for new numbers (m14's per-test shares, m17, m18), and m24 asks for a restructuring that the word limit does not allow.

To keep the main text within 7,500 words, two side results moved to Section S4 (the resolved cell at the published model's heat, and the inner cells' excess over the outer ones), and these were cut in the brief's order: the Stage 6 interval detail and its policy share, the Sandia check-spacing count, the Stage 1 network's brackets (now in Section S1), then shorter Limits, literature and calibration paragraphs.
