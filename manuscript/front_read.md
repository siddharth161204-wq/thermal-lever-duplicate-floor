# Cold front reads (Brief 39, Part M7 (3))

Each read was made by a separate agent, started fresh, that saw only the title, the highlights, the abstract and the
last paragraph of the introduction as printed below, used no tools and read no file, and answered as the handling editor
of an applied energy journal on a desk read. The brief allowed a rewrite and one repeat; both reads said the editor would
send the paper to review, with changes to the front matter, so neither read failed, and the front matter was rewritten
after each. The words of each read are kept as the agent returned them. Written 21 December 2026 (UTC).

The numbers in the front matter below are the printed values of the manuscript's \val keys at the time of each read.

## Read 1

### What the editor saw

    TITLE
    Temperature accounts for little of the lifetime divergence between parallel lithium-ion cells, except in cold, resistive modules

    HIGHLIGHTS
    Duplicate cells under one protocol differ in lifetime by 3.0 % on average
    The lifetime cost of a kelvin changes sign: warm median +1.30, cold −3.58 % per K
    Inside packs held apart, the warmer cell aged first, at +5.34 % per K
    Four parallel cells sit 0.47 to 1.64 K apart, set mostly by resistance between them
    In nine modules temperature carries 0.011 to 1.73 % of the variance of lifetime

    ABSTRACT
    This study sets three measured quantities against each other on public data from several laboratories, with every prediction registered before its analysis: the scatter between identical cells, the lifetime cost of a kelvin, and the kelvin a parallel-connected module offers. Duplicate cells under one protocol differ in lifetime by 3.0 % on average and 8.7 % at the 95th percentile; a second laboratory's replicates differ by more. Between conditions the lever has no single value or sign: a warm band has a median of +1.30 % per K and a cold band −3.58 % per K. Inside packs whose two cells were held 12.5 or 25 K apart, the warmer cell lost capacity first, at +5.34 % per K against +5.15 % per K between packs. Four parallel cells sit 0.47 to 1.64 K apart on average, set mostly by the resistance between cells. At the median levers this spread carries 0.011 to 1.73 % of the variance of lifetime within a module. Temperature can matter in cold, resistive modules under steep levers, and a few duplicate pairs held a few kelvin apart would measure it. Each module condition was run once, on surface temperatures. Of 64 registered predictions, 20 failed and 2 could not be scored.

    LAST PARAGRAPH OF THE INTRODUCTION
    This paper sets the floor, the lever and the availability against each other on six public datasets. We find that duplicate cells under one protocol differ in lifetime by 3.0 % on average and 8.7 % at the 95th percentile, and that a second laboratory's replicate sets differ by more (7.3 % and 20.5 %). The lever between conditions has no single value and no single sign: of 40 levers, a warm band has a median of +1.30 % per K and a cold band of −3.58 % per K, the sign near 35 °C set by the charge rate. Inside packs whose two cells were held 12.5 or 25 K apart, the warmer cell lost capacity first in every pack, and the lever within a pack, +5.34 % per K, follows the lever between packs, +5.15 % per K: each cell ages by its own temperature. Four cells in parallel sit 0.47 to 1.64 K apart on average over a discharge, the spread set mostly by the resistance between cells and falling as the ambient warms, and a surface thermocouple understates a cell's mean temperature by about 0.27 K while changing the spread between cells by about 2 %. At the median levers the measured spread carries 0.011 to 1.73 % of the variance of lifetime within the nine registered modules, past 5 % only under the cold band's largest lever, and at most 5.9 % in any of the 54; detecting it by comparing modules would take from 22,920 to 644,410,725 pairs. Where temperature can account for divergence between parallel cells is in the cold, at high interconnection resistance and under the steepest levers, and the experiment that would measure the thermal share directly is small: 3 duplicate pairs held 5 K apart in a 10 °C chamber. Each module condition was run once, the temperatures are surface readings, and the levers come from other cells and from differences held for a whole life. Of the 64 registered predictions, 42 held, 20 failed and 2 could not be scored.

### What the editor said

    1. The paper re-analyses six public cycling datasets, with its predictions registered before analysis, to ask how much of the lifetime spread between cells wired in parallel comes from the temperature differences between them. It compares three things: the scatter between identical cells (about 3 % in lifetime), how much lifetime changes per kelvin (its sign depends on the temperature band), and the measured temperature spread across four parallel cells (0.5 to 1.6 K). It concludes that temperature explains at most about 2 % of lifetime variance within a module. A pack designer would care because this suggests that tighter thermal uniformity across parallel cells buys little life compared with cell matching, except perhaps in the cold. What I cannot say is which chemistries and cell formats are covered, so I cannot tell which packs the result applies to.

    2. The claim can be worked out but is not clear on first reading, and the title goes further than the abstract. The title states "except in cold, resistive modules" as a finding. The abstract only says temperature "can matter" there, and the introduction shows it passes 5 % only "under the cold band's largest lever", "at most 5.9 %". That is a projection, not an observed divergence. I had to read these twice: "the kelvin a parallel-connected module offers"; "the lever has no single value or sign" (the abstract uses "lever" without defining it and never gives the sign convention, so I could not tell whether +1.30 means warmth shortens or lengthens life); "warm band" and "cold band", which have no temperatures; "Inside packs held apart"; "the floor, the lever and the availability"; and "nine registered modules" against "any of the 54".

    3. Yes, several things. The order buries the result: the share of variance, which is what the title is about, arrives in the sixth sentence. Some numbers have no context. "Differ in lifetime by 3.0 %" does not say difference relative to what. "0.47 to 1.64 K apart" does not give the rate or ambient temperature. "22,920 to 644,410,725 pairs" gives nine significant figures over a range of four orders of magnitude. The limit the conclusion rests on, "the levers come from other cells and from differences held for a whole life", is only in the introduction and not in the abstract. Ending the abstract on "20 failed and 2 could not be scored", without saying that 42 held or where the predictions were registered, reads as an afterthought.

    4. Yes with changes to the front matter. The question is useful and the registered predictions are rare and to its credit, but reviewers would spend the first page decoding terms and could read the title as overclaiming the cold case.

    5. Edits:
    (a) Replace the title with "Temperature spread explains under 2 % of lifetime variance between parallel lithium-ion cells at median sensitivities: a preregistered re-analysis of public data".
    (b) Replace the first abstract sentence with: "Pack designers limit temperature differences between parallel cells to limit divergent ageing. Using six public datasets [chemistry, format] and 64 predictions registered before analysis [registry ID], we compare the lifetime scatter between identical cells, the lifetime change per kelvin (state the sign convention), and the temperature spread measured between four parallel cells."
    (c) Move "At the median levers this spread carries 0.011 to 1.73 % of the variance of lifetime within a module" to just after that sentence. Reword it as "explains 0.011 to 1.73 % of lifetime variance within a module, while identical cells already differ by 3.0 %".
    (d) Replace "a warm band has a median of +1.30 % per K and a cold band −3.58 % per K" with the temperature range of each band and what the sign means. In the highlights, replace "Inside packs held apart" with "In two-cell packs held 12.5 or 25 K apart".
    (e) Replace the last two abstract sentences with: "Each module condition was run once, temperatures are surface readings, and the levers come from other cells aged at fixed temperatures. Of 64 registered predictions, 42 held, 20 failed and 2 could not be scored." In the introduction, replace "22,920 to 644,410,725 pairs" with "about 2 × 10^4 to 6 × 10^8 pairs".

### What changed after read 1

- Title: the claim "except in cold, resistive modules", which the editor read as an overclaim of a projection, was
  removed; the new title stated the finding without the exception and named the analysis.
- Abstract: the lever was defined with its sign convention; the bands were given their temperatures; "two-cell packs"
  replaced "packs held apart"; "42 held" joined the registration clause; the limits stayed in one sentence. The order of
  the claims (what the paper does, floor, lever, availability, product, what follows, limits, registration) was kept
  as the brief fixes it (M2), so the product was not moved before the floor, as the editor suggested.
- Highlights: "of their mean" added to the floor; "In two-cell packs held 12.5 or 25 K apart" for the packs.
- Last paragraph of the introduction: an opening sentence on what the paper does; the bands given temperatures and the
  sign convention; the pairs written to one significant figure; the registration clause added.
- Not taken: a registry identifier (the registration is the repository's commit history, which the Limits now say),
  chemistry and format in the first sentence (the dataset paragraph and Table 1 give them).

## Read 2

### What the editor saw

The second front matter was passed to the agent in its prompt and was not kept as a separate file, so it is not
reproduced word for word here. It was the read-1 front matter with the changes listed under "What changed after
read 1". Its title was "Temperature explains little of the lifetime divergence between parallel lithium-ion cells: a
registered analysis of six public datasets". Its abstract opened "On six public datasets, with 64 predictions
registered before analysis, this study sets against each other the lifetime scatter between identical cells (the
floor), lifetime change per kelvin (the lever, positive when the warmer cell lives shorter) and the temperature spread
between parallel cells", and its numbers were those of read 1. The editor's reply below quotes the parts it objected to.

### What the editor said

    1. The paper pools six public ageing datasets and compares three quantities. The first is how far identical cells on one protocol drift apart in lifetime. The second is how much lifetime changes per kelvin. The third is how far apart in temperature parallel cells actually run. It combines the measured spread of 0.47 to 1.64 K with the median sensitivity, and concludes that temperature accounts for about 0.01 to 1.7 % of the lifetime variance within a module. That is well below the 3 % intrinsic scatter, except in cold, high-resistance modules. I had to infer why a pack designer should care: tight thermal uniformity buys little lifetime balance in a parallel group, and interconnect resistance matters more. The front matter never says this. It also never says what "lifetime" means (which end-of-life criterion) or which chemistries the datasets cover.

    2. The claim is clear in spirit, but the title goes further than the abstract supports. These terms made me read twice:
    - "the floor", "the lever", and in the introduction "the availability", which is never defined there.
    - "positive when the warmer cell lives shorter" sent me back to recheck both median signs.
    - I could not decode "the sign near 35 °C set by the charge rate".
    - Nor "the levers come from other cells and from differences held for a whole life".
    - Nor "at most 5.9 % in any of the 54": 54 of what?
    - "temperature carries 0.011 to 1.73 % of the variance" uses "carries" vaguely.

    3. Several things risk a send-back:
    - The title says "Temperature explains little" with no conditions. Yet the abstract admits "Each module condition was run once, on surface temperatures, and the levers come from other cells" and "Temperature can matter in cold, resistive modules under steep levers."
    - The variance figure has no bridge. A reader's quick check gives 1.30 % per K times 1.64 K, about 2.1 %. Against a 3.0 % floor, that suggests a share near a third, not "1.73 %". The abstract has to say which spread statistic and which averaging produce the small number.
    - The lever measured inside packs, "+5.34 % per K", is four times the median warm lever. The headline still uses "the median levers". A reviewer will ask why the lever measured in packs is not the one applied to packs.
    - "64 predictions registered before analysis" does not say where or when. On public datasets, readers will want to know whether registration came before the authors had access to the data.
    - The abstract closes on "42 held, 20 failed and 2 could not be scored", a 31 % failure rate, without saying whether any failure bears on the main claim.
    - The order buries the result. The headline number arrives in sentence six of nine, after coined terms the reader has not been given a reason to learn.

    4. Yes, with changes to the front matter. The question is useful and the limits are stated honestly. But the title, the variance sentence and the choice of lever must agree before reviewers see them.

    5. Edits:
    - Replace the title with "How much of the lifetime divergence between parallel lithium-ion cells does temperature spread explain? A preregistered analysis of six public datasets". Or keep a claim, but state its condition: "...explains under 2 % except in cold, high-resistance modules".
    - Replace the first abstract sentence with a plain statement of the problem and the answer. For example: "Pack designers equalise temperature across parallel cells on the assumption that temperature gaps drive their lifetimes apart. Combining six public datasets, we find that measured gaps of 0.5 to 1.6 K account for 0.01 to 1.7 % of lifetime variance within a module, below the 3 % scatter between identical cells." Define the floor and the lever after that.
    - Replace "At the median levers this spread carries" with "Applying the median lever of each band to the time-averaged spread, temperature accounts for". Then add the share obtained with the in-pack lever of +5.34 % per K, as an upper case.
    - Replace "with 64 predictions registered before analysis" with "with 64 predictions registered at [registry, date] before the datasets were analysed". Then move "42 held, 20 failed" to sit just after it, with one clause on whether any failure touches the main claim.
    - Move highlight 5 to first place, reworded as "Measured temperature spreads explain 0.01 to 1.7 % of lifetime variance in nine modules". In the introduction, replace "availability" with "temperature spread".

### What changed after read 2 (together with the referee read, `referee_report.md`)

- Title: the question form, "How much of the lifetime divergence between parallel lithium-ion cells can temperature
  explain? A registered analysis of six public datasets", so that the title claims nothing the conditions limit; the
  claim form stays second in `titles.md`, now qualified to the spreads measured in four-cell modules.
- Abstract: the warm band described by its median magnitude and as taking both signs, and the cold band by the colder
  cell living shorter, so no reader takes "+1.30" to mean that warmth shortens life between 25 and 40 C; the offsets'
  standard deviations given as the bridge between the spread and the small share; "committed to a public repository"
  for where the predictions are registered.
- Introduction: "the availability, the temperature spread between parallel cells"; "the 54 module tests"; the share
  under the lever measured inside packs given beside the median-lever share.
- Highlights: the product first; the lever as a median magnitude of either sign.
- Not taken: moving the product before the floor (the brief's order, M2); naming a registry and date (there is none
  beyond the repository); a clause on whether any failed prediction touches the main claim (the Results' section on
  the failed predictions says which stage each failure changed).

## The front matter as it stands after the revisions

    TITLE
    How much of the lifetime divergence between parallel lithium-ion cells can temperature explain? A registered analysis of six public datasets

    HIGHLIGHTS
    In nine modules temperature carries 0.011 to 1.73 % of the variance of lifetime
    Duplicate cells on one protocol differ in lifetime by 3.0 % of their mean on average
    Lifetime per kelvin: median 1.30 % of either sign at 25-40 °C, 3.58 % at 10-25 °C
    In two-cell packs held 12.5 or 25 K apart, the warmer cell aged first
    Four parallel cells sit 0.47 to 1.64 K apart, set mostly by resistance between them

    ABSTRACT
    On six public datasets, with 64 predictions committed to a public repository before analysis, this study compares the lifetime scatter between identical cells (the floor), the lifetime change per kelvin (the lever) and the measured temperature spread between parallel cells. Duplicate cells under one protocol differ in lifetime by 3.0 % on average and 8.7 % at the 95th percentile. Between 25 and 40 °C the levers take both signs, with a median magnitude of 1.30 % per K; between 10 and 25 °C colder cells mostly live shorter, at a median 3.58 % per K. Inside two-cell packs held 12.5 or 25 K apart, the warmer cell lost low-rate capacity first, its life shorter by 5.34 % per K. Four parallel 21700 cells sit 0.47 to 1.64 K apart on average over a discharge, and their offsets from the module mean have standard deviations of 0.026 to 0.125 K. At the median levers these offsets carry 0.011 to 1.73 % of the variance of lifetime within a module, more only in cold, resistive modules or under steeper levers. Each condition ran once, on surface temperatures, with levers from other cells. Of the 64 predictions, 42 held, 20 failed and 2 could not be scored.

    LAST PARAGRAPH OF THE INTRODUCTION
    This paper sets the floor, the lever and the availability, the temperature spread between parallel cells, against each other on six public datasets. We find that duplicate cells under one protocol differ in lifetime by 3.0 % on average and 8.7 % at the 95th percentile, and that a second laboratory's replicate sets differ by more (7.3 % and 20.5 %). The lever between conditions has no single value and no single sign: of 40 levers, those of a warm band between 25 and 40 °C take both signs, with a median magnitude of 1.30 % per K, and those of a cold band between 10 and 25 °C mostly shorten the colder cell's life, at a median 3.58 % per K, the sign near 35 °C set by the charge rate. Inside two-cell packs held 12.5 or 25 K apart, the warmer cell lost capacity first in every pack, and the lever within a pack, +5.34 % per K, follows the lever between packs, +5.15 % per K: each cell ages by its own temperature. Four cells in parallel sit 0.47 to 1.64 K apart on average over a discharge, the spread set mostly by the resistance between cells and falling as the ambient warms, and a surface thermocouple understates a cell's mean temperature by about 0.27 K while changing the spread between cells by about 2 %. At the median levers the measured spread carries 0.011 to 1.73 % of the variance of lifetime within the nine registered modules, past 5 % only under the cold band's largest lever, and at most 5.9 % in any of the 54 module tests; under the lever measured inside packs they would be 0.19 to 4.32 %. Detecting the thermal term by comparing modules' first-to-last gaps would take about 2 × 10^4 to 6 × 10^8 pairs. Where temperature can account for divergence between parallel cells is in the cold, at high interconnection resistance and under the steepest levers, and the experiment that would measure the thermal share directly is small: 3 duplicate pairs held 5 K apart in a 10 °C chamber. Each module condition was run once, the temperatures are surface readings, and the levers come from other cells and from differences held for a whole life. Of the 64 registered predictions, 42 held, 20 failed and 2 could not be scored.

## Cold front read after Stage 9, 23 December 2026

A fresh agent that had seen no drafting read only the title, the highlights, the abstract and the last paragraph of the Introduction (rendered from the build of that day). Its read, in short, with what changed:

1. What it took the paper to find: temperature explains a few per cent of the within-module spread of log-lifetime, at most 2.89 % on the window named in advance, rising to 28.72 % over the discharge in one cold, high-resistance module. It also took the 3.0 % floor as directly comparable with the 2.89 % share, which it is not (a mean pair difference against a share of variance).
2. Could not follow: "lever" undefined on the front page; "floor, lever and availability" undefined at the paragraph's start (they are defined in the paragraph before it, which it did not see); "repeated cycle" undefined; "registered" modules; "held apart"; whether 3 mOhm is a cell or interconnection resistance; the compressed limits sentence; "one band"; a missing verb in "duplicate pairs held 5 K apart in a 10 °C chamber 3 pairs to measure the lever". Its "stray 78" and "trailing 2." are the PDF's line numbers in the extracted text.
3. Claims stronger than the numbers: "a small share" rests on the named window and the median lever, while the lever band (0.40 to 23.76 %) was in the paragraph but not the abstract; the warm lever's sign; "warmer cell aged first" beside "colder cells live shorter"; precision of the shares; "67 to 8,997 modules" without what sets the ends; the highlights state no verdict.
4. Order: answer first in the abstract works; the third sentence is the hardest on the page.
5. Suggestions: verdict in highlight 1; define the lever; move the lever band into the abstract; make the pack statement agree; fix the verb and round the shares.

Changed: the abstract defines the lever and the repeated cycle, gives the lever band and drops the module count; "upper estimates" is replaced by "biased high"; the floor highlight is replaced by the lever band; the missing verb is fixed; the 3 mOhm is named as the resistance between cells. Not changed: the shares keep the digits their results files print, because every number is traced to the printed value; the order of the three defining quantities stays in the paragraph before.

## Cold reader of the author's front, 23 December 2026 (D140)

A separate agent that had seen nothing else read only the title, the abstract and the highlights and answered in three lines, word for word; nothing was changed on their account:

1. The paper estimates, using six public datasets and 73 pre-registered predictions, that measured temperature differences explain only a small part of the lifetime divergence between parallel lithium-ion cells.
2. The share is under 3 % in eight of nine four-cell modules, whatever the averaging window, but in the ninth, a cold, resistive module, it ranges from 0.8 % to 28.7 % depending on the window, and the authors cannot say which window ageing actually follows.
3. Yes: the question matters for pack design, and the pre-registration and plain reporting of failed predictions are good reasons to review it, although the single runs per condition and the borrowed levers will draw hard questions from referees.
