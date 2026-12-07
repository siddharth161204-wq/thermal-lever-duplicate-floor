# The pack dataset: what was taken

Source: Naylor Marlow, M. and Wu, B. Underlying dataset for battery pack degradation - Understanding aging in parallel-connected lithium-ion batteries under thermal gradients. Zenodo (2023), https://doi.org/10.5281/zenodo.10207731, the data of Naylor Marlow, Chen and Wu, Communications Engineering 3, 2 (2024), https://doi.org/10.1038/s44172-023-00153-5. Licence, as the record states it: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). What the record, the paper and the authors' code say is in `SOURCES.md`.

The files were downloaded through the author's browser to the author's laptop on 7 December 2026 and read there and, for the files under 400 MB, in the workspace (DECISIONS.md D99). They are not redistributed here. Each download's MD5 equals the checksum the Zenodo record gives for it; the SHA-256 was computed where the files are.

## Taken

| File | Address | Bytes | MD5 (equal to the record's) | SHA-256 |
|---|---|---|---|---|
| README.txt | https://zenodo.org/api/records/10207731/files/README.txt/content | 1,910 | eae01f915f6349a8b9a1eb80f955f2dd | 61530465a3555d334474206ed240e864694fab3ecc9b69d9c1f4cde7460a0d96 |
| Cycling_Characterisation.zip | https://zenodo.org/api/records/10207731/files/Cycling_Characterisation.zip/content | 817,615,953 | a3d66e6a1406bc52e00e090e5dd096f2 | 2d7335faab7c2b9baeeb89e7969b9411445105c5083680560b252689e5245466 |
| OCV_Fitting.zip | https://zenodo.org/api/records/10207731/files/OCV_Fitting.zip/content | 20,137,716 | fdfa4e401bef6bc800167dd7a3b82531 | 32929204f0e0f5b287d7557298be220f8aa7f03fa6c921d0219305a2c574aa78 |
| Raw_Data.zip | https://zenodo.org/api/records/10207731/files/Raw_Data.zip/content | 16,210,364,840 | 6418e91f6edcbc993dafdd6346fe5c7d | 1c2160047d04ffe9179372d4cf1e47b1ace7e6f560c330255be38a0fbb7a00ab |

The members of Cycling_Characterisation.zip that this stage reads, as extracted (the structure of all nine .mat files is in `a0/structure.json`):

| Member | Bytes | SHA-256 |
|---|---|---|
| Data/Ah_Break.mat | 2,598 | ff3c20e258179a71e16e7e2b6dadfcec8779d40d7a7afd9de3dfff839b04bf4d |
| Data/Ah_Diff_Mean.mat | 102,817 | 41e87fb1d3a575b3c4a27679d25987d44b28433fe4ae454b56302a2e69087bf6 |
| Data/Ah_Median.mat | 187,204 | a7df95a64fa75f25e02d26725c42ae524398886ab71cf7580615f9119bade2d0 |
| Data/Ah_Throughput.mat | 1,500,997 | 0063deeb224c52ebfd298c08939087ff07bf56e9a354d0c18a43e8ad6222ed09 |
| Data/Cell_Capacity_Loss_Data.mat | 5,092 | 6189fe6bc78b43e5f284960ca24037b2a8af7845cc5809c576b9d8fdaa65dc21 |
| Data/Cycle_Capacity.mat | 181,740 | fa23cc85b8b4f0bb3306eb5b1b43c0c4882e823ac7857a507f76557402ecd36a |
| Data/HPPC_Cell.mat | 491,817 | 2a0b366e32765d3b3144b0c8b41a23d5c4ad49ab5bbb6258fdab626306b4fe16 |
| Data/Heatmap_Data.mat | 810,411,054 | f560390fcdce1afdf751d277dba8f8af8b277220b3d6cac7ae858464f78d15a1 |
| Data/Pack_Capacity_Loss_Data.mat | 2,935 | 28352a3f00ba954520687bf60f7ae3ab40513fc5828e4e0ff18bfd168e1c13f0 |
| Codes/Capacity_Loss_Plotting.m | 13,430 | b6c3fb105024dd34a9a39ccd6ea0402b3449a51e613081667af854e793124f5e |
| Codes/Heatmap_Plotting.m | 10,162 | 9d693525a16a10ec2b33a50d3a5eb9214bd3825adbf79c6a09b3caed1f695b2d |
| Codes/HPPC_Plotting.m | 8,816 | ed9a7cbe11c19e6eb89deb740df5f2922359547ac97f191942629837da7ddcde |
| Codes/SoC_Deficit_Analysis_And_Plotting.m | 7,749 | 1dd9bedac70c892c10dce5a472546949ec5c654bc8224d8af702f5d5eb2e2315 |

OCV_Fitting.zip holds the authors' OCV-fitting code (`Codes/OCVFitting.m` was read), 0.1C discharge files per cell and check under `Data/Kokam_Data/ICA/P1` to `P6`, pseudo-OCV files under `Data/Kokam_Data/POCV/P1` to `P6`, simulated degradation curves, and figures; 307 files in all. No data file in it is read by this stage. Its member listing, with sizes, was printed once before the predictions; what that showed is disclosed in `predictions_stage7.md` and DECISIONS.md D110.

The archives' `Figures` folders were not opened.

Raw_Data.zip was asked for because the processed files hold each cell's current but no temperature (D101), and the author approved its download on 7 December 2026, for the logged plate temperatures, which enter beside the set points and never in a scored result (D102). It finished downloading at 11:23 UTC, after every outcome had been opened, and was read as DECISIONS.md D114 records, post hoc: its 2,447 member names, without sizes (`raw_archive_names.txt`); the code files `Codes/Functions/ReadPico.m`, `ReadBaSyTec.m` and `BaSyTec2TimeTable.m`, `Codes/Pack_Import_and_Synchronise.m` and `Codes/Cycling_Sorting.m`, with the other `Codes/*.m` searched for temperature; the header lines of `Data/Pack/Pico/01_1S2P_Deg_000_125_Cyc.csv` and of its older copy in `Pico/Old/000_Cyc/` (18 channels, all in mV; no value read); and, from each of the 96 pack-cycling exports `Data/Pack/<pack>/Cycling_Data/NN_*_Cycling_*.txt`, the header lines and, of each row, only the time and the channels named as temperatures, T1 and T_2 (`src/stage7/raw_temperature.py`, `verification/stage7/raw_temperature/`). Nothing else in it was opened: not the cells' or packs' characterisation exports, not the TC-08 files' values and not `Output_Data/`. The archive holds no log of the plates' thermocouples.

## Not taken

| File | Bytes | MD5 (the record's) | Why |
|---|---|---|---|
| EIS.zip | 257,439,139 | 61dcfb344922bde7615a1c8cb293fed8 | Impedance spectra at start and end of life; no quantity of this stage uses them. |

## Papers read, not redistributed

| File | Bytes | SHA-256 |
|---|---|---|
| naylor_marlow_2024_commseng.pdf (the paper) | 2,239,906 | 530e5463efac7865d357c33bc539e993d9ed68c5f8d987bb7dc9e5ff8e610bcf |
| naylor_marlow_2024_supplementary_MOESM2.pdf | 14,052,380 | f241be19c4354907ff082d1b4e68526cc05410ac7fdb399606f59579406c5bb5 |
| naylor_marlow_2024_peer_review_MOESM1.pdf | 3,376,074 | 2eca8c5ad299f43585399c006864a7a32e9bade29258c02ceaf7381c22346811 |
| fasolato_2025_jest_main.pdf (the model paper) | 5,548,852 | 880a1580f58b464eabe5cec9fd89080cc611fd8714a30c4ab122f452e5bcbf8c |
| fasolato_2025_jest_mmc1.pdf (its supplementary material) | 805,589 | cd5ba0ce3778b0028709f532eaa0ed94ec8d273e4678559fcac5c1ab2667b532 |

## Derived and committed

`a0/` (CC BY 4.0, with this attribution), written by `src/stage7/a0_read.py` where the files are: `structure.json` (every variable's path, class and dimensions, with the per-cycle structs summarised by count and field names only), `setpoints.csv` (each cell's pack, position, name and set point, from Table 1 and the authors' code), `schedule.csv` (the 17 checks and the pause) and `temperature.json` (the search for a temperature variable and its result).
