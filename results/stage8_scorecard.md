| Prediction | Rule | Predicted | Found | Verdict |
|---|---|---|---|---|
| P1 | (a) S_mean below 2.043, 1.063 and 0.584 K at 10, 25 and 40 C in M1_NMC_Unaged_R0_T10, _T25, _T40; (b) at 10 C below 0.947 K; (c) at 25 C S_max above 0.471 C | 1.16, 0.63 and 0.35 K (forecast with the approach at h = 10); about 0.38 to 0.54 K (sources); about 40 % | S_mean 0.3798, 0.8183, 0.4976 K; S_max at 25 C 1.9949 K | holds |
| P2 | (a) mean S_mean largest at 10 C and smallest at 40 C over 18 tests each; (b) 1 < mean(10 C) / mean(40 C) < 2.65 | factor 1.6; about 60 % | means 1.0108, 0.8832, 0.7849 K; factor 1.2879 | holds |
| P3 | (a) mean S_mean smallest at 0 and largest at 3 mOhm over 18 tests each; (b) mean(3) >= 1.5 mean(0) | ratio about 2.5; about 70 % | means 0.4962, 0.8183, 1.3644 K; ratio 2.7497 | holds |
| P4 | S_mean > 3 F in at least 27 of the 54 tests | about 32 of 54 (10 to 50); about 55 % | 35 of 54 (threshold 27) | holds |
| P5 | (a) the cell with the largest heat has the largest mean rise over the cycle in at least the chance count of tests; (b) rise per kJ of own heat (position and test as factors) positive and below 0.89 K per kJ | count about 21 of 54; 0.31 to 0.54 K per kJ (0.20 to 0.89); about 40 % | (a) 22 of 54 (chance 20); (b) 0.1548 K per kJ [0.0927, 0.2168] | holds |
| P6 | d = mean rise of cells 2 and 3 less cells 1 and 4: (a) mean d over 0 mOhm tests > 0; (b) mean d at 3 mOhm < mean d at 0 mOhm | d 0.36, 0.21 and 0.12 K at 10, 25 and 40 C (equal currents); about 40 % | (a) 0.0318 K; (b) -0.0137 K | holds |
| P7 | the aged cell in position 4 is the warmest in fewer than 9 of the 19 tests with one aged cell | 5 or 6 of 19; about 55 % | 3 of 19 (chance 9); mixed, unscored: 5 of 9 (chance 8) | holds |
| P8 | the cell with the largest share of throughput is the warmest in at least the chance count of tests | about 19 of 54; about 45 % | 20 of 54 (chance 20) | holds |
| P9 | median loss coefficient over the LG M50T cells of the 18 NMC tests between 5 and 25 W/(m2 K) | about 15 W/(m2 K); about 65 % | median 15.75 W/(m2 K) over 63 cells; 9 cells without a positive time constant | holds |
| P10 | (a) median ratio 1 below 1; (b) median ratio 2 between 0.95 and 1.10, over the NMC tests with heats | ratio 1 about 0.7, ratio 2 about 1.02; about 55 % | ratio 1 median 0.7613 (15 of 18 tests); ratio 2 median 1.0198 | holds |
| P11 | in each of the nine NMC unaged modules at its band's median lever: (a) thermal share below 5 %; (b) median gap raised by less than 1 point; (c) more than 1,000 pairs | share 4.1 % at 10 C, 0.2 % at 25 C, 0.06 % at 40 C; about 4,000 pairs at 10 C; about 60 % | (a) 9 of 9, (b) 9 of 9, (c) 9 of 9 modules; by ambient 3/3, 3/3, 3/3 | holds |

Beside, unscored (SPEC 11.18):

| Variant | Prediction | Found | Verdict |
|---|---|---|---|
| discharge | P5 | (a) 25 of 54 (chance 20); (b) 0.1548 K per kJ [0.0927, 0.2168] | holds |
| discharge | P7 | 5 of 19 (chance 9); mixed, unscored: 4 of 9 (chance 8) | holds |
| discharge | P8 | 23 of 54 (chance 20) | holds |
| settled | P1 | S_mean 0.3798, 0.8183, 0.4976 K; S_max at 25 C 1.9949 K | holds |
| settled | P2 | means 1.0277, 0.8891, 0.7892 K; factor 1.3023 | holds |
| settled | P3 | means 0.5074, 0.8403, 1.3549 K; ratio 2.6703 | holds |
| settled | P4 | 31 of 46 (threshold 27) | holds |
| settled | P5 | (a) 14 of 24 (chance 11); (b) 0.1666 K per kJ [0.0490, 0.2842] | holds |
| settled | P6 | (a) 0.0305 K; (b) -0.0204 K | holds |
| settled | P7 | 3 of 9 (chance 5); mixed, unscored: 3 of 3 (chance None) | holds |
| settled | P8 | 8 of 24 (chance 11) | fails |
| settled | P9 | median 15.06 W/(m2 K) over 31 cells; 5 cells without a positive time constant | holds |
| settled | P10 | ratio 1 median 0.7613 (7 of 9 tests); ratio 2 median 1.0217 | holds |
| settled | P11 | (a) 3 of 3, (b) 3 of 3, (c) 3 of 3 modules; by ambient 1/1, 0/0, 2/2 | holds |
| test32_unaged | P7 | 3 of 18 (chance 9); mixed, unscored: 5 of 9 (chance 8) | holds |
| tol_1pct | P5 | (a) 22 of 54 (chance 20); (b) 0.1548 K per kJ [0.0927, 0.2168] | holds |
| tol_1pct | P8 | 20 of 54 (chance 20) | holds |
| tol_1pct | P10 | ratio 1 median 0.7613 (15 of 18 tests); ratio 2 median 1.0198 | holds |
| unflagged | P8 | 20 of 54 (chance 20) | holds |
