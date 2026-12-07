#!/bin/sh
# Stage 7 in order (DECISIONS.md D99 to D114). DATA_DIR is the extracted Cycling_Characterisation/Data folder of the
# pack dataset (doi.org/10.5281/zenodo.10207731, CC BY 4.0; inputs/naylor2024/MANIFEST.md gives every file's size and
# SHA-256). Where the files were first read (the author's laptop, Python 3.10 without numpy), Part A0 ran as:
#   python3 -I src/stage7/a0_matlist.py FILE.mat [FILE.mat ...] > structure.json    (names and shapes only)
#   python3 -I src/stage7/a0_read.py DATA_DIR CODE_FILE inputs/naylor2024/a0         (set points, schedule, no outcome)
# and its outputs are committed in inputs/naylor2024/a0/. Part B needs the radial study at v1.4.0 in external/:
#   git clone --branch v1.4.0 https://github.com/siddharth161204-wq/m50-radial-vs-resolved-field \
#       external/m50-radial-vs-resolved-field
set -e
cd "$(dirname "$0")/../.."
: "${DATA_DIR:?set DATA_DIR to the extracted Cycling_Characterisation/Data folder}"
# before the predictions (Part A0.6, no outcome):
python3 -I src/stage7/a0_power.py
# before any outcome was opened (V4 and the code tests):
python3 -I tests/stage7_a0_synthetic.py
python3 -I tests/stage7_matlist_synthetic.py
python3 -I tests/stage7_synthetic.py
python3 -I tests/stage7_score_synthetic.py
python3 -I src/stage7/s7_partB.py --test
python3 -I src/stage7/s7_partC.py --test
# the outcomes:
python3 -I src/stage7/s7_analysis.py "$DATA_DIR"            # Part A with V1 and V5: results/stage7_partA.json, stage7_cells.csv
python3 -I src/stage7/s7_partB.py                         # Part B with V6
python3 -I src/stage7/s7_partC.py                         # Part C with V7 (about 20 minutes on 4 cores)
python3 -I src/stage7/s7_score.py                         # the scorecard
python3 -I verification/stage7/v3_hand.py "$DATA_DIR"      # V3
# V2: the frozen checker (verification/stage7/independent/), then the comparison and its replicate runs (D112)
python3 -I verification/stage7/independent/ind7.py --data "$DATA_DIR" --out verification/stage7/independent/ind7_results.json
python3 -I verification/stage7/v2_compare.py               # attempt 1 (20 batches)
python3 -I verification/stage7/v2_replicates.py "$DATA_DIR" --reps 100 --workers 4
python3 -I verification/stage7/v2_compare.py --replicates  # attempt 2 (100 replicate runs of each code)
# post hoc, the raw archive (D114), where Raw_Data.zip is (Python 3.10 standard library and Info-ZIP unzip):
#   python3 -I src/stage7/hash_file.py Raw_Data.zip raw_archive_hash.json
#   python3 -I src/stage7/raw_temperature.py extract Raw_Data.zip verification/stage7/raw_temperature
python3 -I src/stage7/raw_temperature.py collect verification/stage7/raw_temperature inputs/naylor2024/a0/setpoints.csv \
    results/stage7_logged_temperature.csv results/stage7_logged_temperature.json
# after the results:
python3 -I src/stage7/s7_figure.py
python3 -I verification/stage7/push_times.py               # commit and push times (needs gh and the network)
python3 -I src/stage7/s7_paper.py --check                 # the quoted numbers and the trace of the README and the note
