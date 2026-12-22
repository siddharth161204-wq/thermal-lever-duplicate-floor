# Prior work: searches, comparators and what the manuscript may claim

Brief 39, Part M6. Written 21 December 2026 (UTC), before the manuscript's comparison paragraphs were final, and kept
with it. The searches were run by a separate search agent on 21 December 2026 through web search and single-record
lookups (Crossref, OpenAlex, Semantic Scholar where the session could reach them, all through the fetch tool); its raw
record is kept in the project folder as `prior_work_raw.md`. Every number the manuscript takes from another paper was
then read again by the writing session at the publisher's page, or at an open copy of the published version where the
publisher's page refused, and is listed below with where it was read. A paper whose number could not be confirmed that
way is not cited. No shadow library and no paywall workaround was used; where a page refused, nothing else was tried for
it.

Only accepted, peer-reviewed papers are comparators. Preprints and theses found are listed and not used. The author's
own archived studies are cited only as the source of data or method (the floor; the resolved cell), never as
comparators, and no unpublished manuscript of the author's is cited.

## 1. Searches (log)

| # | Date (UTC) | Engine/DB | Query | Results looked at | Relevant |
|---|---|---|---|---|---|
| 1 | 2026-12-21 | Crossref API (query.bibliographic) | Production caused variation in capacity aging trend and correlation to initial cell performance | 5 | 1: Baumhöfer et al. 2014 (10.1016/j.jpowsour.2013.08.108); 2: Makan et al. 2024 Energy Reports (10.1016/j.egyr.2024.01.067) noted |
| 2 | 2026-12-21 | OpenAlex API (works/doi) | doi:10.1016/j.jpowsour.2013.08.108 | 1 | metadata only, abstract null, closed access |
| 3 | 2026-12-21 | Semantic Scholar API | DOI:10.1016/j.jpowsour.2013.08.108 | 1 | metadata only, abstract elided by publisher |
| 4 | 2026-12-21 | WebSearch (standard) | Baumhöfer "Production caused variation in capacity aging trend" 48 cells | 10 | FAU CRIS record; Dechent et al. 2021 (ORA, arXiv 2107.07881); Schindler et al. 2021 eTransportation (TUM) |
| 5 | 2026-12-21 | Crossref API | Estimation of Li-ion degradation test sample sizes required to understand cell-to-cell variability | 3 | Dechent et al. 2021 Batteries & Supercaps (10.1002/batt.202100148); Strange et al. 2022 Energy and AI (10.1016/j.egyai.2022.100174) |
| 6 | 2026-12-21 | Crossref API | Failure statistics for commercial lithium ion batteries A study of 24 pouch cells | 3 | Harris et al. 2017 (10.1016/j.jpowsour.2016.12.083) |
| 7 | 2026-12-21 | WebSearch (standard) | Dechent 2020 Samsung INR18650-35E 22 cells cell-to-cell variation ageing Energy Technology | 10 | only Dechent 2021 copies (ORA, arXiv, DOAJ); Dechent-2020 source paper not surfaced |
| 8 | 2026-12-21 | Crossref API (query.author=Dechent + bibliographic "lithium-ion cells ageing cell-to-cell") | none | 10 | Beck et al. 2021 Energies review (10.3390/en14113276); ENPOLITE (ACS Energy Lett. 2021, 10.1021/acsenergylett.1c00743; not a cell-to-cell study); Dechent 2021; Strange 2022. No paper titled "ENTRY" |
| 9 | 2026-12-21 | WebSearch (standard) | parallel-connected lithium-ion cells temperature difference between cells unbalanced discharging aging | 10 | Yang et al. 2016 JPS; Naylor Marlow et al. 2024; Garg et al. (INL/OSTI conference record) |
| 10 | 2026-12-21 | Crossref API | Temperature control to reduce capacity mismatch in parallel-connected lithium ion cells | 4 | Garg et al. 2019 ASME DSCC (10.1115/dscc2019-9151, conference); Fill & Birke 2022 MELECON (conference, not read); Song et al. 2021 eTransportation |
| 11 | 2026-12-21 | Crossref API | Surface cooling causes accelerated degradation compared to tab cooling for lithium-ion pouch cells | 3 | Hunt et al. 2016 JES (10.1149/2.0361609jes) |
| 12-14 | 2026-12-21 | Crossref API | titles of Gogoana 2014, Bruen & Marco 2016, Pastor-Fernández 2016 | 3 each | 0: the fetch service returned an unrelated stored result for these three queries; papers then found by WebSearch (rows 15-17) |
| 15 | 2026-12-21 | WebSearch (standard) | Gogoana Pinson Bazant Sarma "Internal resistance matching for parallel-connected lithium-ion cells" cycle life 40% | 10 | author-hosted published PDF (mit.edu) |
| 16 | 2026-12-21 | WebSearch (standard) | Bruen Marco "Modelling and experimental evaluation of parallel connected lithium ion cells for an electric vehicle battery system" | 10 | CORE copy of the published CC-BY version |
| 17 | 2026-12-21 | WebSearch (standard) | Pastor-Fernández Bruen Marco "cell-to-cell interactions and degradation in parallel strings" | 10 | WRAP record of Pastor-Fernández et al. 2016 (published CC-BY) |
| 18 | 2026-12-21 | WebSearch (standard) | Liu Ai Naylor Marlow Patel Wu "The effect of cell-to-cell variations and thermal gradients on the performance and degradation of lithium-ion battery packs" | 10 | Liu et al. 2019 (CORE copy, RePEc record); Li et al. 2023 Commun. Eng. (PMC) |
| 19 | 2026-12-21 | WebSearch (standard) | Klein Park "Current distribution measurements in parallel-connected lithium-ion cylindrical cells under non-uniform temperature conditions" | 10 | UC Davis ITS copy of the published version |
| 20 | 2026-12-21 | WebSearch (standard) | Shi "Effects of imbalanced currents on large-format LiFePO4/graphite batteries systems connected in parallel" temperature | 10 | Shi et al. 2016 itself not found; Ross et al. arXiv 2601.08459 (preprint); Rumpf et al. 2018 JES |
| 21 | 2026-12-21 | WebSearch (standard) | Werner Paarmann Wetzel "Inhomogeneous temperature distribution affecting the cyclic aging of Li-ion cells" Batteries 2020 | 10 | Werner et al. 2020 Part I (MDPI, CC-BY) |
| 22 | 2026-12-21 | WebSearch (standard) | Cavalheiro Iriyama Nelson Huang Zhang "Effects of nonuniform temperature distribution on degradation of lithium-ion batteries" | 10 | Lacap 2021 PhD thesis (eScholarship; not peer-reviewed); Li et al. 2023 |
| 23 | 2026-12-21 | Crossref API | Quantifying cell-to-cell variations of a parallel battery module for different pack configurations | 2 | Hosseinzadeh et al. 2021 Appl. Energy (10.1016/j.apenergy.2020.115859) |
| 24 | 2026-12-21 | Crossref API | Shi Effects of imbalanced currents ... connected in parallel | 2 | 0 (unrelated stored result) |
| 25 | 2026-12-21 | Crossref API | Current and temperature imbalances in parallel-connected grid storage battery modules | 3 | Ross et al. SSRN posted-content 2026 (preprint); Ross et al. ECS Meeting Abstract 2025; Diao et al. 2019 J. Energy Storage (not read) |
| 26 | 2026-12-21 | WebSearch (standard) | Hosseinzadeh Arias Krishna Worwood Barai Widanalage Marco "Quantifying cell-to-cell variations of a parallel battery module" wrap.warwick | 10 | CORE copy of the accepted manuscript; Fasolato et al. (arXiv / J. Energy Storage) |
| 27 | 2026-12-21 | WebSearch (standard) | Devie Dubarry "Intrinsic variability in the degradation of a batch of commercial 18650 lithium-ion cells" Energies | 10 | Devie et al. 2018 Energies (MDPI, CC-BY) |
| 28 | 2026-12-21 | WebSearch (standard) | Zilberman Ludwig Jossen "Cell-to-cell variation of calendar aging and reversible self-discharge" 18650 nickel-rich silicon-graphite | 10 | TUM FIS record of Zilberman et al. 2019 J. Energy Storage |
| 29 | 2026-12-21 | WebSearch (standard) | review cell-to-cell variation lithium-ion battery packs causes thermal gradients inhomogeneity review article | 10 | Beck et al. 2021; Rumpf et al. 2018; Fasolato et al. 2025 |
| 30 | 2026-12-21 | WebSearch (standard) | Wildfeuer Lienkamp "Quantifiability of inherent cell-to-cell variations of commercial lithium-ion batteries" | 10 | TWAICE summary page of Wildfeuer & Lienkamp 2021; Schindler et al. 2021 (not opened) |
| 31 | 2026-12-21 | WebSearch (standard) | Piombo Onori parallel-connected 21700 M50T module dataset ageing temperature thermocouple | 10 | Piombo et al. 2024 Data in Brief (PMC) |
| 32 | 2026-12-21 | WebSearch (standard) | Leng Tan Pecht "Effect of Temperature on the Aging rate of Li Ion Battery Operating above Room Temperature" Scientific Reports activation energy | 10 | Leng et al. 2015 (PMC) |
| 33 | 2026-12-21 | WebSearch (standard) | Waldmann "Temperature dependent ageing mechanisms in Lithium-ion batteries – A Post-Mortem study" Arrhenius activation energy 25 °C | 10 | Waldmann et al. 2014 (ADS abstract); Kucinskis et al. 2022; Feinauer et al. 2024 (KIT repository) |
| 34 | 2026-12-21 | Crossref API | Arrhenius plots for Li-ion battery ageing as a function of temperature, C-rate, and ageing state | 2 | Kucinskis et al. 2022 JPS (CC-BY) |
| 35 | 2026-12-21 | WebSearch (standard) | Wang Liu Hicks-Garner "Cycle-life model for graphite-LiFePO4 cells" Journal of Power Sources 2011 activation energy 31500 | 10 | Wang et al. 2011 metadata only (publisher page refused; not used) |
| 36 | 2026-12-21 | WebSearch (standard) | Preger "Degradation of Commercial Lithium-Ion Cells as a Function of Chemistry and Cycling Conditions" Journal of The Electrochemical Society 2020 temperature 15 25 35 | 10 | Preger et al. 2020 (OSTI accepted manuscript) |
| 37 | 2026-12-21 | WebSearch (standard) | activation energy cycle ageing commercial NMC 21700 cells 25 °C 45 °C Arrhenius kJ/mol capacity fade experimental | 10 | Kirkaldy et al. 2022 ACS AEM (PMC) |
| 38 | 2026-12-21 | WebSearch (standard) GAP | measured temperature spread parallel module lifetime divergence replicate cells lithium-ion | 10 | Naylor Marlow 2024; Ross preprint; Fasolato arXiv; OSTI 2573246 (could not be read: robots.txt unreachable) |
| 39 | 2026-12-21 | WebSearch (standard) GAP | thermal gradient share of cell-to-cell ageing variation lithium-ion battery pack | 10 | nothing new beyond rows 9-29; Paarmann 2021 KIT PhD thesis |
| 40 | 2026-12-21 | WebSearch (standard) GAP | pre-registered study lithium-ion battery degradation preregistration | 10 | 0 pre-registered battery studies; Preprints.org 202609.0787 opened: a non-peer-reviewed narrative review, not pre-registered |
| 41 | 2026-12-21 | WebSearch (standard) GAP | duplicate cells lifetime scatter temperature sensitivity sample size lithium-ion battery | 10 | Frenander & Thiringer 2024 J. Energy Storage; Dechent 2021; Strange et al. 2022 (DOAJ) |
| 42 | 2026-12-21 | Crossref API (works/DOI) | 10.1016/j.est.2024.114014 | 1 | Frenander & Thiringer 2024 metadata |
| 43 | 2026-12-21 | WebSearch (standard) | "Analysis of the number of replicates required for Li-ion battery degradation testing" Frenander Thiringer fulltext pdf | 10 | Frenander 2025 PhD thesis (Chalmers), which contains the paper as "Paper D" (thesis not peer-reviewed) |
| 44 | 2026-12-21 | WebSearch (extended) GAP | fraction of cell-to-cell capacity fade variance explained by temperature differences in parallel-connected cells experimental module ageing | 9 | **Rüwald et al. 2024 J. Energy Storage** (new, closest experimental comparator); Song et al. 2021; Pastor-Fernández 2016; Garg 2019; Ross preprint |
| 45 | 2026-12-21 | WebSearch (standard) | Rüwald Marongiu Figgemeier "parallel-connected cells under different temperature distributions" immersion cooling 25 cells | 10 | no open copy of Rüwald 2024; **Iriyama et al. 2024 Batteries** (new) |
| 46 | 2026-12-21 | Crossref API | Quantifiability of inherent cell-to-cell variations of commercial lithium-ion batteries | 2 | Wildfeuer & Lienkamp 2021 eTransportation (10.1016/j.etran.2021.100129) |
| 47 | 2026-12-21 | Crossref API | Effects of nonuniform temperature distribution on degradation of lithium-ion batteries Cavalheiro | 2 | Cavalheiro et al. 2019 JEECS (10.1115/1.4045205; publisher page refused); Iriyama 2024 |
| 48 | 2026-12-21 | Crossref API GAP | preregistration preregistered lithium-ion battery | 10 | 0 (book chapters, components, a standard; none pre-registered). First try hit the fetch service's rate limit; second try succeeded |
| 49 | 2026-12-21 | Crossref API GAP | cell-to-cell variation ageing temperature contribution variance parallel module lithium-ion | 15 | **Nikolov et al. 2024 JPS** (new); Numerical investigation ... Commun. Eng. 2024 (10.1038/s44172-024-00222-3; page refused, not read); SSRN 10.2139/ssrn.7764219 "Cell Reuse and Fixture Noise Limit Capacity-Variation Estimation in Parallel Lithium-Ion Modules" (preprint; not read, fetch rate-limited twice); Appl. Energy 2023 121888 and Energies 2022 15:8054 (titles only, not opened); Song 2021 |
| 50 | 2026-12-21 | WebSearch (standard) | Paarmann parallel-connected cells temperature difference current distribution lithium-ion "the same temperature difference" | 10 | Paarmann et al. 2021 Energy Technology (KIT repository); Paarmann 2021 PhD thesis; Fill et al. 2020 Batteries (not opened) |
| 51 | 2026-12-21 | Crossref API | Fleckenstein current density and state of charge inhomogeneities LiFePO4 temperature gradients | 3 | Fleckenstein et al. 2011 JPS (metadata only) |
| 52 | 2026-12-21 | Crossref API (works/DOI) | 10.1016/j.jpowsour.2012.01.087 | 1 | Offer et al. 2012 JPS metadata only |
| 53 | 2026-12-21 | WebSearch (extended) GAP | small temperature differences of about 1 K between parallel-connected cells contribution to ageing divergence compared with manufacturing variability | 9 | Song et al. 2022 Appl. Energy (new, modelled); ResearchGate titles "Analysing unbalanced ageing in EV battery Packs using the ... LSPM: the impact of temperature gradients among parallel-connected cells" and "Heterogeneous aging in a multi-cell lithium-ion battery system driven by manufacturing-induced variability ..." (venue not confirmed, not read; Crossref check failed); Ross preprint |
| 54 | 2026-12-21 | WebSearch (extended) GAP | preregistered OR pre-registered hypothesis battery cell ageing experiment registered report electrochemistry | 8 | **Zhong & Rogge, SSRN preprint posted 9 Oct 2026 (abstract_id 7589132): "test preregistered hypotheses on 637 public cells"** (preprint; topic: history/rest effects, not temperature or cell-to-cell variation). Rest of the results were general pages about preregistration |
| 55 | 2026-12-21 | WebSearch (standard) | "Cell Reuse and Fixture Noise Limit Capacity-Variation Estimation in Parallel Lithium-Ion Modules" | 10 | not found (results: Fasolato; arXiv 2602.02866 "Estimation of Cell-to-Cell Variation and State of Health for Battery Modules with Parallel-Connected Cells", preprint, not opened) |

### 1b. Single-record lookups (bibliographic confirmation)

All lookups were made on 2026-12-21 through WebFetch.

- **Crossref works/DOI:** 10.1149/1945-7111/abae37 (Preger), 10.1016/j.jpowsour.2010.11.134 (Wang), 10.1016/j.jpowsour.2014.03.112 (Waldmann), 10.1016/j.est.2024.114014 (Frenander), 10.1016/j.jpowsour.2012.01.087 (Offer).
- **OpenAlex works/doi:** 10.1016/j.jpowsour.2013.08.108 (Baumhöfer: abstract null, closed access) and 10.1016/j.jpowsour.2024.235334 (Nikolov: full abstract reconstructed; OA, hybrid CC-BY).
- **Semantic Scholar paper/DOI:** Baumhöfer (abstract elided by the publisher).
- **doi.org resolutions:** used to obtain the publisher PII or landing URL for Baumhöfer, Harris, Yang, Liu, Hunt, Kucinskis, Wang, Waldmann, Frenander and Cavalheiro.
- **Publisher pages refused** (client_error; no workaround tried):
  - ScienceDirect: Liu 2019 (Appl. Energy), Wang 2011, Waldmann 2014, Frenander 2024, Wildfeuer 2021. The first ScienceDirect attempt for Baumhöfer also failed; a second address for the same record later returned the abstract page.
  - Wiley: Dechent 2021. Read instead from the OA published version in Oxford ORA.
  - IOP: Klein 2017. Read instead from the published version hosted by UC Davis ITS.
  - ASME: Cavalheiro 2019.
  - Nature: s44172-024-00222-3.
- **Other pages not read:**
  - dspace.lu.lv: a security check was shown, and I stopped.
  - osti.gov/pages/servlets/purl/2573246: the site's robots.txt could not be read.


## 2. Comparators used in the manuscript, number beside number

Each line: the paper; where the writing session read it; the number or finding the manuscript uses; the manuscript's
number set beside it.

| Paper | Read at | What the manuscript takes | Set beside |
|--|--|--|--|
| Gogoana, Pinson, Bazant, Sarma 2014, J. Power Sources 252, 8-13 | published PDF hosted by an author (full text) | in two cells cycled in parallel at 4.5C, a 20 % difference in internal resistance cut the pair's usable cycle life by about 40 % (Abstract; cycling at 4.5C charge and discharge, Sec. 2); an 11 % difference in current led to a 0.7 C difference in temperature between the two cells (Sec. 4); no significant correlation of casing temperature with fade | Introduction (why divergence matters); Discussion: measured mean spread at 25 C, 0.53 K with no added resistance to 1.31 K at 3 mOhm |
| Fasolato, Allam, Onori, Raimondo 2025, J. Energy Storage 129, 116942 | open published PDF (full text) | simulated maximum spread between four LG M50T cells in parallel, 0.471 C at 25 C, in a simulated discharge at 1C | Results 3.4 (share at 0.471 C: 0.52 % warm, 3.83 % cold); Discussion |
| Devie, Baure, Dubarry 2018, Energies 11, 1031 | publisher (MDPI, CC BY, full text) | 15 LG C2 18650 cells cycled together at 25 C; C/5 capacity standard deviation 2.8 % after 1,000 cycles; fastest cell lost capacity about 25 % faster than the slowest | Discussion: floors 3.0 % mean, 8.7 % 95th percentile |
| Baumhöfer, Brühl, Rothgang, Sauer 2014, J. Power Sources 247, 332-338 | ScienceDirect abstract page | 48 cells; "The worst cell showed a cycle lifetime just three quarters as high as the cycle lifetime of the best cell" | Discussion, as above |
| Dechent, Greenbank, Hildenbrand, Jbabdi, Sauer, Howey 2021, Batteries & Supercaps 4, 1821-1829 | open published version (Oxford ORA); Wiley page refused | mean sub-sample sizes of 9, 11 and 13 cells for the three model forms (Sec. 4) | Discussion: experiment sized in pairs held apart |
| Nikolov, Chahbaz, Hildenbrand, Kateri, Sauer 2024, J. Power Sources 623, 235334 | ScienceDirect (open access, abstract and text) | 48 NCA/Gr-SiOx cells at six temperatures, 25 to 55 C; mean capacity and cell-to-cell variance both depend on temperature, balance at 35 to 40 C | Discussion: each floor here is at one temperature |
| Klein, Park 2017, J. Electrochem. Soc. 164, A1893-A1906 | IOPscience page (abstract and body as served) | five cells in parallel, imposed gradients of 0, 5, 10 and 20 K; the hottest cell carried up to 40 % (LFP) and 80 % (NMC) more current than the average in pulses (1.4 and 1.8 times); no ageing measured | Discussion: spreads of 0.47 to 1.64 K measured here |
| Naylor Marlow, Chen, Wu 2024, Commun. Eng. 3, 2 | PMC (CC BY, full text) | static capacity loss deviations proportional to the cell's temperature; colder cells left with a deficit of state of charge at 2C; between the uniform packs the accessible capacity at 2C fell faster in the 20 C pack (about 25 %) than in the 45 C pack (about 11 %), while the static (0.1C) loss was about 5 % against about 13 % (read again on PMC, 21 December 2026); one pack per condition | Results 3.2 (lever inside packs, +5.34 % per K) |
| Rüwald, Marongiu, Chahardahcherik, van Faassen, Ditler, Schulte, Figgemeier 2024, J. Energy Storage 104, 114427 | ScienceDirect abstract and highlights | two 25-cell parallel packs, immersion-cooled against air-cooled with a strong gradient; standard deviation of capacity loss halved, of resistance increase cut by three | Discussion: shares of 0.011 to 1.73 % here; conditions differ |
| Liu, Ai, Naylor Marlow, Patel, Wu 2019, Appl. Energy 248, 489-499 | CORE copy of the text and RePEc record; ScienceDirect refused | modelled six cells in parallel; thermal gradients raise the pack's degradation rate by 5.2 % (-7.71 to -8.11 mWh per cycle) | Discussion |
| Preger et al. 2020, J. Electrochem. Soc. 167, 120532; Kucinskis et al. 2022, J. Power Sources 549, 232129 | IOPscience (CC BY-NC-ND) and ScienceDirect (CC BY), as read for the stages | opposite temperature dependences near room temperature for different chemistries and rates | Results 3.2 (the lever's sign) |

## 3. Found and not used, and why

- Harris, Harris, Li 2017 (J. Power Sources 342, 589-597): the address tried for its page returned another paper, and the
  numbers wanted (lifetime scatter) are in the closed full text; not cited.
- Bruen, Marco 2016 (J. Power Sources 310, 91-101): read by the search agent in an open copy; the writing session did not
  read it again, and its temperatures are given only in a figure; not cited.
- Pastor-Fernández et al. 2016; Hosseinzadeh et al. 2021; Song et al. 2021 and 2022; Yang et al. 2016; Iriyama et al.
  2024; Werner et al. 2020; Hunt et al. 2016; Paarmann et al. 2021; Li et al. 2023: relevant, read in part by the search
  agent; not needed for a number in the manuscript, and not confirmed again; not cited. Yang et al. 2016 and Iriyama et
  al. 2024 would be the next to read if a referee asks for more gradient studies.
- Reviews (Beck et al. 2021; Rumpf et al. 2018; Wildfeuer and Lienkamp 2021): found; no number from them is used.
- Offer et al. 2012 and the Offer group's other work: metadata only; not used.
- Wang et al. 2011: the publisher's page refused; not used.
- Garg et al. 2019: a conference paper, not a journal comparator.
- Preprints (not comparators): Ross et al. 2026 (arXiv 2601.08459); Zhong and Rogge 2026 (SSRN, pre-registered hypotheses
  on public cells, a different question); SSRN 10.2139/ssrn.7764219, "Cell Reuse and Fixture Noise Limit Capacity-Variation
  Estimation in Parallel Lithium-Ion Modules" (see the decision below); arXiv 2602.02866 (not opened).
- Decision on SSRN 10.2139/ssrn.7764219 (the author, 22 December 2026). Its record page was read by the main chat on
  22 December 2026; the file itself was not opened. It is S. Majumder, "Cell Reuse and Fixture Noise Limit
  Capacity-Variation Estimation in Parallel Lithium-Ion Modules", posted 8 December 2026 and revised 18 December 2026,
  a preprint that has not been peer reviewed. By its abstract it concerns methods that estimate capacity variation in
  parallel modules and were developed on datasets in which the same cells are reused across module assemblies, and how
  that reuse and the measurement setup bear on the accuracy such methods report. It is left out of the reference list
  and out of the comparisons, because it is unreviewed and was read only by its abstract. The point it raises, that
  the same cells recur across module tests, is stated in the manuscript on this study's own evidence (counts from
  `results/stage8_tests.csv` and the data article's Table 5, by `manuscript/trace_numbers.py`; DECISIONS D137).
- Theses (not comparators): Lacap 2021; Paarmann 2021; Frenander 2025.

## 4. What the manuscript may claim

- "first" and "novel" are not used anywhere. The searches do not support either: Rüwald et al. 2024 compared a uniform
  and a graded pack by experiment, and a preprint tests pre-registered hypotheses on battery data.
- The Introduction says "We found no study that measures all three and sets them against each other". Searches 38, 39,
  44, 49 and 53 were aimed at that; the nearest are Rüwald et al. 2024 (experiment, no lever or floor in K), Nikolov et
  al. 2024 (floor and lever on one population, no module) and Fasolato et al. 2025 and Liu et al. 2019 (models, no
  variance partition). The claim is stated as what was found, not as what exists.
- No claim is made that this is the first pre-registered battery study, or the first measured spread in a parallel
  module.

## 5. Limits of these searches

Web search and single-record lookups only; Scopus and Web of Science could not be run. Several publisher pages refused
(listed in 1b); for those, only what an open copy or abstract page showed was used.
