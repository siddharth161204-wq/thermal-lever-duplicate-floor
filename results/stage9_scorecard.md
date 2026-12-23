| Prediction | Rule (D159) | Predicted | Found | Verdict | Independent |
|--|--|--|--|--|--|
| P1 | (a) the loaded part's v_T between the cycle's and the discharge's in 6 of the nine and 36 of the 54; (b) the repeated cycle's in 8 and 45 | both in nearly every test; 65 % | (a) 7 of 9 and 48 of 54; (b) 9 of 9 and 52 of 54 | holds | holds |
| P2 | (a) median v_T of the charge after the discharge over the discharge's below 0.15; (b) the same warmest cell in 27 of the 54 | 0.045; about 33; 65 % | (a) 0.0582; (b) 47 of 54 | holds | holds |
| P3 | (a) median v_T weighted by the cell's own current over the cycle's between 1.3 and 3.5; (b) above the cycle's in 7 of the nine | 2.2 or somewhat lower; 60 % | (a) 2.31; (b) 9 of 9 | holds | holds |
| P4 | (a) share below 5 % in all nine over both charge windows, the loaded part and the repeated cycle, and in 8 by own current; (b) Stage 8's three clauses in all nine over those four | nine of nine; largest 3.6 %; 65 % | (a) cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 8; (b) cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 8 | holds | holds |
| P5 | resolved of the nine: charge after at most 1, both charges at most 1, loaded at most 2, repeated 1 to 4, own current 2 to 5 | 0, 0, 0, 2 and 3; 65 % | cycle 0, discharge 6, charge_after 0, charges 0, loaded 2, repeated 2, throughput_own 3 | holds | holds |
| P6 | counts below 5 %: (a) at the floor's lower end lower in the repeated cycle, unchanged in the charges and the loaded part; (b) at its upper end none lower; (c) under KIT nine in every window but the discharge | 8 of nine in the repeated cycle at the lower end; 60 % | point: cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 8; lo: cycle 9, discharge 5, charge_after 9, charges 9, loaded 8, repeated 8, throughput_own 8; hi: cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 9; KIT: cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 9 | fails | fails |
| P7 | largest share at the lever from packs: (a) both charge windows below 5 %; (b) loaded 2.5 to 8 %; (c) repeated 4 to 14 %; (d) own current 5 to 18 % | 2.4 and 2.3, 4.8, 7.6, up to 11.7 %; 50 % | cycle 4.32 %, discharge 47.2 %, charge_after 2.92 %, charges 2.7 %, loaded 5.87 %, repeated 6.39 %, throughput_own 13.6 % | holds | holds |
| P8 | (a) simulated power 0.75 to 0.85 where 113, 17,270 and 644 modules are needed and 0.80 to 0.90 where 6 are; (b) repeated cycle, 10 C and 3 mOhm: 15 to 120 modules, and at least 50 times fewer than the pair design in each of the nine | 0.80 to 0.81, about 0.86; 53 modules; 75 % | (a) 113 modules 0.8047, 6 modules 0.8504, 17270 modules 0.7952, 644 modules 0.8016; (b) 67 modules, smallest ratio 248 | holds | holds |
| P9 | (a) the widest share stays the discharge's 28.72 % and the largest unseen is 3 to 12 %; (b) the narrowest below 0.02 %, at 25 C and 1 mOhm or at 40 C | 3.6 to 5.6 %; below 0.01 %; 60 % | widest 28.7 % (M1_NMC_Unaged_R3_T10, discharge); widest_unseen 6.61 % (M1_NMC_Unaged_R3_T10, throughput_own); narrowest 0.00408 % (M2_NMC_Unaged_R1_T25, charge_after) | holds | holds |

Beside, unscored:

| Variant | Prediction | Found | Verdict |
|--|--|--|--|
| uncorrected | P1 | (a) 7 of 9 and 40 of 54; (b) 8 of 9 and 45 of 54 | holds |
| uncorrected | P2 | (a) 0.205; (b) 33 of 54 | fails |
| uncorrected | P3 | (a) 1.49; (b) 8 of 9 | holds |
| uncorrected | P4 | (a) cycle 9, discharge 7, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 9; (b) cycle 9, discharge 7, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 9 | holds |
| uncorrected | P5 | cycle 0, discharge 4, charge_after 0, charges 0, loaded 0, repeated 0, throughput_own 0 | fails |
| uncorrected | P6 | point: cycle 9, discharge 7, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 9; lo: cycle 8, discharge 7, charge_after 8, charges 8, loaded 8, repeated 8, throughput_own 8; hi: cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 9; KIT: cycle 9, discharge 9, charge_after 9, charges 9, loaded 9, repeated 9, throughput_own 9 | fails |
| uncorrected | P7 | cycle 11.1 %, discharge 28.1 %, charge_after 9.72 %, charges 8.48 %, loaded 11.8 %, repeated 14.1 %, throughput_own 14.8 % | fails |
| uncorrected | P8 | (a) 205 modules 0.8020, 12 modules 0.8153, 509 modules 0.8045, 287 modules 0.7978; (b) 437 modules, smallest ratio 192 | fails |
| uncorrected | P9 | widest 14.9 % (M1_NMC_Unaged_R3_T10, discharge); widest_unseen 3.79 % (M1_NMC_Unaged_R0_T10, repeated); narrowest 0.0394 % (M1_NMC_Unaged_R3_T25, loaded) | fails |
| module_weight | P1 | (a) 7 of 9 and 48 of 54; (b) 9 of 9 and 52 of 54 | holds |
| module_weight | P2 | (a) 0.0582; (b) 47 of 54 | holds |
| module_weight | P3 | (a) 2.25; (b) 9 of 9 | holds |
| module_weight | P4 | (a) cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_module 8; (b) cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_module 8 | holds |
| module_weight | P5 | cycle 0, discharge 6, charge_after 0, charges 0, loaded 2, repeated 2, throughput_module 3 | holds |
| module_weight | P6 | point: cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_module 8; lo: cycle 9, discharge 5, charge_after 9, charges 9, loaded 8, repeated 8, throughput_module 8; hi: cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_module 9; KIT: cycle 9, discharge 8, charge_after 9, charges 9, loaded 9, repeated 9, throughput_module 9 | fails |
| module_weight | P7 | cycle 4.32 %, discharge 47.2 %, charge_after 2.92 %, charges 2.7 %, loaded 5.87 %, repeated 6.39 %, throughput_module 14.9 % | holds |
| module_weight | P9 | widest 28.7 % (M1_NMC_Unaged_R3_T10, discharge); widest_unseen 7.3 % (M1_NMC_Unaged_R3_T10, throughput_module); narrowest 0.00408 % (M2_NMC_Unaged_R1_T25, charge_after) | holds |
| settled | P1 | (a) 3 of 3 and 22 of 24; (b) 3 of 3 and 23 of 24 | none given |
| settled | P2 | (a) 0.0752; (b) 23 of 24 | none given |
| settled | P3 | (a) 2.15; (b) 3 of 3 | none given |
| settled | P4 | (a) cycle 3, discharge 3, charge_after 3, charges 3, loaded 3, repeated 3, throughput_own 3; (b) cycle 3, discharge 3, charge_after 3, charges 3, loaded 3, repeated 3, throughput_own 3 | none given |
| settled | P5 | cycle 0, discharge 3, charge_after 0, charges 0, loaded 0, repeated 0, throughput_own 0 | none given |
| settled | P6 | point: cycle 3, discharge 3, charge_after 3, charges 3, loaded 3, repeated 3, throughput_own 3; lo: cycle 3, discharge 2, charge_after 3, charges 3, loaded 3, repeated 3, throughput_own 3; hi: cycle 3, discharge 3, charge_after 3, charges 3, loaded 3, repeated 3, throughput_own 3; KIT: cycle 3, discharge 3, charge_after 3, charges 3, loaded 3, repeated 3, throughput_own 3 | none given |
| settled | P7 | cycle 1.31 %, discharge 9.03 %, charge_after 0.82 %, charges 0.729 %, loaded 1.64 %, repeated 1.94 %, throughput_own 2.81 % | none given |
| settled | P8 | (a) 113 modules none, 6 modules none, 17270 modules none, 644 modules none; (b) None modules, smallest ratio 953 | none given |
| settled | P9 | widest 2.53 % (M1_NMC_Unaged_R0_T10, discharge); widest_unseen 0.853 % (M1_NMC_Unaged_R0_T10, throughput_own); narrowest 0.0416 % (M1_NMC_Unaged_R0_T40, charge_after) | none given |
