# The module dataset: what was taken

Source: Piombo, G., Fasolato, S., Heymer, R., Hidalgo, M. F., Faraji Niri, M., Raimondo, D. M., Marco, J. and Onori, S. Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation. Mendeley Data, Version 2 (2024), https://doi.org/10.17632/zh58byr53c.2, the data of Piombo et al., Data in Brief 53, 110227 (2024), https://doi.org/10.1016/j.dib.2024.110227. Licence, as the record states it: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). What the record, the data article and the two papers on the same experiments say is in `SOURCES.md`.

The record's page is https://data.mendeley.com/datasets/zh58byr53c/2. Version 2 was published on 19 April 2024 and Version 1 on 20 December 2023. The record's own comparison of the two versions, as far as it was read on 12 December 2026 (every file of the calibration folder and 28 of the 108 module files side by side), shows no file added, removed or changed in size; the two versions differ in the references given in the record's text. The data article cites Version 1; this stage uses Version 2, which the brief names.

## Taken

The record's "Download All" archive was downloaded through the author's browser to the author's laptop on 12 December 2026. It is not redistributed here, and no file of it is committed.

| File | Bytes | SHA-256 |
|---|---|---|
| Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation.zip | 758,227,888 | 1a2b578859bc83bf71a32f5ad0df8841001ec8cb5c2b2c810818cbe746c20fa1 |

The SHA-256 was computed where the file is and equals the checksum the record's page shows for the archive ("Zip details"). The page gives the archive as 723 MB, which is 758,227,888 bytes in units of 1,048,576.

The archive holds 194 files, 762,469,662 bytes uncompressed, and no README. Each file's path, size and SHA-256 are in `manifest_files.csv` (194 rows; the file's own SHA-256 is 22e80d919602b963e300c07d8a9be99e78892a40ef07999c9332700f0e87596a). They were computed on the laptop by streaming each entry out of the archive: nothing was extracted and no entry was parsed. The 194 hashes are all different.

| Folder | Files | Bytes |
|---|---|---|
| 1_Single_cell_characterisation/Aged_cells | 4 | 1,238,726 |
| 1_Single_cell_characterisation/NCA_cells | 36 | 11,049,753 |
| 1_Single_cell_characterisation/NMC_cells | 38 | 11,624,106 |
| 2_Hall_sensors_calibration | 8 | 387,149 |
| 3_Module_level_experiments/Processed_data | 54 | 161,102,891 |
| 3_Module_level_experiments/Raw_data | 54 | 577,067,037 |
| All | 194 | 762,469,662 |

Inside the archive every path starts with the archive's own name and then `Parallel-connected module experimental campaign/`. The single-cell folders each hold `HPPC_MS/HPPC_MultiSine_<cell>.mat` and `Pseudo_OCV/OCVDis_<cell>.mat`; the calibration folder holds `H1_Calibration.mat` to `H8_Calibration.mat`; the module folders hold one file per test under `<Mixed_cells|NCA_cells|NMC_cells>/<Aged|Unaged>/<R_0|R_1|R_3>/<T_10|T_25|T_40>/`, named `M<1|2>_<Mixed|NCA|NMC>_<Aged|Unaged>_R<0|1|3>_T<10|25|40>`, as `.mat` under `Processed_data` and as `.xlsx` under `Raw_data`. 140 files are `.mat` and 54 are `.xlsx`.

The longest path inside the archive has 267 characters. Extracted under the laptop's download folder it would pass the 260 characters that Windows allows by default, so the files are read straight from the archive.

## Checked

The list was checked in the workspace on 12 December 2026 against what was read at the sources, before anything rests on it.

1. Against the record's page. The 114 files whose names and sizes the page was read for (all 78 single-cell files, the 8 calibration files and 28 module files) are all in the list, and each size agrees with the size the page displays, to the page's rounding (largest difference 0.5 %).
2. Against the data article's Table 5 (`table5_test_matrix.csv`). The 54 processed and the 54 raw module files have the same 54 names. Each name agrees with its own folders. Each of the 54 rows of Table 5 has exactly one file with the same chemistry, ageing level, interconnection resistance and temperature, and the file carries the module number the table gives. The table writes its links in another form (`M1_NCA_UNAGED_0_25` for the file `M1_NCA_Unaged_R0_T25`), so the two are matched by their factors, not by the label.
3. Against the cells. The single-cell files cover exactly the 39 cells that Table 5 places in the modules (F1 to F18, P2 to P20, GS3 and Y1), each with both of its files.

## Not opened

At this commit no file of the dataset has been opened, in the workspace or on the laptop: the sizes, names and hashes above are all that was taken. What the file sizes may give away is recorded in DECISIONS.md with everything else that was seen before the predictions.

Before the predictions are pushed, the reader of Part A0 opens of a module test only the structure of its file, the names of its cells, the steps and their times, the module's voltage and total current and the ambient thermocouple. The single-cell files may be opened whole. This file is extended, in a later commit, by the list of what was opened and when.
