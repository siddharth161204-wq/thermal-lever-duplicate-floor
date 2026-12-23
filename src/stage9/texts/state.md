# Stage 9: state

Branch `stage9`, built on `main` at `8e1a9e8` (v1.7.0). Predictions `e5dfc79`, pushed at [[push/commits/predictions/pushed_utc|time]] UTC on 22 December 2026 before any new cell temperature was opened; both codes frozen at `381b5c4`, pushed at [[push/commits/freeze/pushed_utc|time]] UTC the same day; the archive read once more, on the author's laptop, on 23 December 2026. No difference between the two codes in [[compare/total|n]] numbers, and no strike. Nothing is merged, tagged, released or archived, and no registered number or verdict of an earlier stage is changed.

## Results

Share of the variance of ln lifetime within a module that the measured offsets can carry, at the band's median lever and the registered floor, unless said otherwise. u: the offsets are not resolved by the thermocouples, so the share is an upper estimate. Each condition ran once; the levers come from other cells and from differences held for life, the offsets from one cycle on cells early in life.

[[table:state]]

The discharge column was computed from Stage 8's tables before the predictions and is not blind. In the module at 10 C and 3 mOhm the share is [[m/T10R3/charge_after/share|sh]] % over the charge after the discharge, [[m/T10R3/charges/share|sh]] % over both charges, [[m/T10R3/loaded/share|sh]] % over the loaded part and [[m/T10R3/throughput_own/share|sh]] % by the cell's own current. Of the 54 tests, [[w/cycle/atleast5_54|n]], [[w/repeated/atleast5_54|n]], [[w/throughput_own/atleast5_54|n]] and [[w/discharge/atleast5_54|n]] are at or above 5 % over the registered cycle, over the repeated cycle, by own current and over the discharge, all at 10 C. The floor returns from its record to the last digit, with a root mean square of [[floor/point/rms|p2]] % ([[floor/bootstrap/ci95/rms/0|p2]] to [[floor/bootstrap/ci95/rms/1|p2]] %).

## Predictions

| | Verdict | Found |
|--|--|--|
| P1 | [[verdict/P1|s]] | the loaded part's v_T between the cycle's and the discharge's in [[P/1.a_nine.count|n]] of 9 and [[P/1.a_54.count|n]] of 54; the repeated cycle's in [[P/1.b_nine.count|n]] and [[P/1.b_54.count|n]] |
| P2 | [[verdict/P2|s]] | the charge after the discharge has [[P/2.a.value|d3]] of the discharge's v_T; the same warmest cell in [[P/2.b.count|n]] of 54 |
| P3 | [[verdict/P3|s]] | by own current [[P/3.a.value|d2]] times the cycle's v_T; above it in [[P/3.b.count|n]] of 9 |
| P4 | [[verdict/P4|s]] | all [[P/4.a.repeated.count|n]] below 5 % over the charges, the loaded part and the repeated cycle, [[P/4.a.throughput_own.count|n]] by own current |
| P5 | [[verdict/P5|s]] | resolved: [[P/5.charge_after.count|n]], [[P/5.charges.count|n]], [[P/5.loaded.count|n]], [[P/5.repeated.count|n]] and [[P/5.throughput_own.count|n]] of 9 |
| P6 | [[verdict/P6|s]] | at the floor's lower end the loaded part also passes 5 % in one module ([[m/T10R3/loaded/lo|sh]] %), which the prediction said it would not |
| P7 | [[verdict/P7|s]] | largest at the lever from packs: [[P/7.charge_after.value|sh]], [[P/7.charges.value|sh]], [[P/7.loaded.value|sh]], [[P/7.repeated.value|sh]] and [[P/7.throughput_own.value|sh]] % |
| P8 | [[verdict/P8|s]] | power [[P/8.a.M1_NMC_Unaged_R3_T10.cycle.value|d3]], [[P/8.a.M2_NMC_Unaged_R1_T25.cycle.value|d3]], [[P/8.a.M2_NMC_Unaged_R1_T40.discharge.value|d3]] and, with 6 modules, [[P/8.a.M1_NMC_Unaged_R3_T10.discharge.value|d4]]; [[P/8.b.N.value|n]] modules; at least [[P/8.b.smallest_ratio.value|n]] times fewer than the pair design |
| P9 | [[verdict/P9|s]] | widest [[P/9.widest.value|sh]] %, largest unseen [[P/9.widest_unseen.value|sh]] %, narrowest [[P/9.narrowest.value|sh]] % |

P8 held under the rule changed before the push for the case that needs 6 modules (D159); under the brief's rule, 0.75 to 0.85 in every case, it would have failed. Without the rest correction P2, P5, P6, P7, P8 and P9 fail (beside, unscored).

## Three sentences

At each band's median lever the largest share in the nine registered modules runs from [[w/charges/share_max|sh]] % over the charges through [[w/cycle/share_max|sh]] % over the registered cycle and [[w/repeated/share_max|sh]] % over the repeated cycle to [[w/discharge/share_max|sh]] % over the discharge, and the thermocouples resolve the offsets of [[w/cycle/resolved_nine|n]], [[w/repeated/resolved_nine|n]] and [[w/discharge/resolved_nine|n]] of the nine over the last three, leaving the repeated cycle's largest share anywhere from [[m/T10R3/repeated/tc_lo|sh]] to [[m/T10R3/repeated/tc_hi|sh]] %. Over the repeated cycle that largest share, [[w/repeated/share_max|sh]] %, is [[w/repeated/lo_max|sh]] and [[w/repeated/hi_max|sh]] % at the two ends of the floor's interval and [[w/repeated/KIT_max|sh]] % under the KIT floor, and it runs from [[w/repeated/small_max|sh]] to [[w/repeated/large_max|sh]] % over the levers of the band and is [[w/repeated/pack_max|sh]] % at the lever measured inside packs, then in the module at 25 C and 0 mOhm. A regression of each cell's lifetime on its own offset within modules would see it at 5 % and power 0.80 with [[w/repeated/median_/N_min|n]] modules in the most favourable registered module and [[w/repeated/median_/N_max|n]] in the least over the repeated cycle ([[w/discharge/median_/N_min|n]] and [[w/discharge/median_/N_max|n]] over the discharge), where comparing gaps between pairs of modules needs [[w/repeated/median_/pair_modules_min|n]] and [[w/repeated/median_/pair_modules_max|n]].

## Limits

Nothing here says which window ageing follows; the repeated cycle was named beforehand as the most defensible reading, and no window is called the right one. Each condition ran once and the 54 tests hold [[cells/cells|n]] cells, so no significance is claimed. The resolution rests on one rest floor a test, and its rule was fixed after the values over the cycle and the discharge had been seen (D152 (7)). The levers come from other cells and from differences held for a cell's whole life, and the lever from packs is a pouch cell's; the offsets are one cycle's on cells early in life. The design assumes the lifetime of every cell of every module, offsets that are known and hold for life, and cells that do not change each other's ageing through the current they share; with offsets that are not resolved its numbers of modules are lower estimates. Before the frozen codes read the laptop's ten files, the contents of eight were displayed to the session that passed them on, after the predictions and both codes had been pushed; nothing was computed from them there (D161).

## What remains for the author

Reading the branch, and deciding whether it merges, whether a version is tagged and released and whether it is archived; none of these has been done. Whether the manuscript should give the share as a function of the window is for that work: over the discharge one registered module passes 5 % at the band's median, and Stage 8's nine shares are upper estimates. The note's Stage 9 lines are in `note/thermal_lever_note.md`, but its PDF was not rendered again, since the workspace has no Chromium: `note/thermal_lever_note.pdf` still holds Stages 1 to 8, and `./render_note.sh` in `note/` renders it with Stage 9. The archive line, the version and the citation files are as they were.
