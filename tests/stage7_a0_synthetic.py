"""Synthetic check of the Stage 7 A0 reader (DECISIONS.md D108, V4).

Builds MAT files with the dataset's names and layout, filled with a sentinel
value, and a plotting-code file with the authors' assignments; runs
src/stage7/a0_read.py on them; checks that the extracts hold no sentinel, no
per-cycle dimension, the right set points, and that a planted temperature
variable is found. Run: python3 tests/stage7_a0_synthetic.py
"""
import csv
import json
import os
import shutil
import sys
import tempfile

import numpy as np
import scipy.io as sio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src", "stage7"))
import a0_read  # noqa: E402

SENTINEL = 27182.8182846
PACKS = [r[1] for r in a0_read.TABLE1]

CODE = r"""
dir_pack = {'Pack_1_06_20', 'Pack_2_08_19', 'Pack_3_09_03',...
    'Pack_4_04_17', 'Pack_5_05_11', 'Pack_6_07_02'};
dir_conditions = {'20.0 ^{\circ}C}$', '20.0 ^{\circ}C}$', '45.0 ^{\circ}C}$', '45.0 ^{\circ}C}$',...
    '20.0 ^{\circ}C}$', '45.0 ^{\circ}C}$', '32.5 ^{\circ}C}$', '32.5 ^{\circ}C}$',...
    '45.0 ^{\circ}C}$', '20.0 ^{\circ}C}$', '38.8 ^{\circ}C}$', '26.3 ^{\circ}C}$'};
dir_cells = {'B1106', 'B1120',... % pack 1 cells
    'B1108', 'B1119',...  % pack 2 cells
    'B1109', 'B1103',...  % pack 3 cells
    'B1104', 'B1117',...  % pack 4 cells
    'B1105', 'B1111',...  % pack 5 cells
    'B1107', 'B1102'};    % pack 6 cells
"""


def full(*shape):
    return np.full(shape, SENTINEL)


def build(d, plant_temperature=False, bad_setpoint=False):
    per_pack = lambda f: {p: f() for p in PACKS}  # noqa: E731
    sio.savemat(os.path.join(d, "Ah_Break.mat"), {"Ah_Break": per_pack(lambda: full(17, 4))})
    sio.savemat(os.path.join(d, "Ah_Diff_Mean.mat"), {"Ah_Diff_Mean": per_pack(lambda: full(50, 2))})
    sio.savemat(os.path.join(d, "Ah_Median.mat"), {"Ah_Median": per_pack(lambda: full(50, 3))})
    thr = {k: full(60, 3) for k in ("throughput_dch", "throughput_chr")}
    thr.update({k: full(60, 4) for k in ("throughput_tot", "throughput_dch_cumsum",
                                         "throughput_chr_cumsum")})
    thr["throughput_tot_cumsum"] = full(2000, 4)
    sio.savemat(os.path.join(d, "Ah_Throughput.mat"), {"Ah_Throughput": {p: thr for p in PACKS}},
                do_compression=True)
    cl = {k: full(17, 3) for k in ("closs2C", "closs1C", "closs01C")}
    sio.savemat(os.path.join(d, "Cell_Capacity_Loss_Data.mat"), {"output_data_cell": {p: cl for p in PACKS}})
    sio.savemat(os.path.join(d, "Pack_Capacity_Loss_Data.mat"), {"output_data_pack": {p: cl for p in PACKS}})
    sio.savemat(os.path.join(d, "Cycle_Capacity.mat"), {"Cycle_Capacity": per_pack(lambda: {"cyc_cap": full(44, 3)})})
    hp = {"B1": {"soc_breakpoints": full(17, 9), "r_d_1": {"Rdc_0_05": full(17, 9)}},
          "B2": {"soc_breakpoints": full(17, 9), "r_d_1": {"Rdc_0_05": full(17, 9)}}}
    vars_hppc = {"HPPC_Out": {p: hp for p in PACKS}}
    if plant_temperature:
        vars_hppc["Plate_Temp"] = full(5, 1)
    sio.savemat(os.path.join(d, "HPPC_Cell.mat"), vars_hppc)
    disc = {}
    for p in PACKS:
        s = {"n_cycles": np.uint16(3), "I_1_R_full": full(3, 999), "I_2_R_full": full(3, 999),
             "Ah_1_R_full": full(3, 999), "Ah_2_R_full": full(3, 999)}
        for k, n in ((1, 874), (2, 717), (3, 719)):   # lengths that must not appear
            s["Cyc_%d" % k] = {f: full(n, 1) for f in ("t", "V", "I_B", "I_1", "I_2",
                                                         "Ah_T", "Ah_1", "Ah_2", "Ah_T_Norm")}
            s["Cyc_%d" % k]["cycle"] = np.float64(SENTINEL)
        disc[p] = s
    sio.savemat(os.path.join(d, "Heatmap_Data.mat"), {"cyc_data_disc": disc}, do_compression=True)
    code = CODE.replace("'26.3 ^", "'27.3 ^") if bad_setpoint else CODE
    cf = os.path.join(d, "Capacity_Loss_Plotting.m")
    with open(cf, "w") as f:
        f.write(code)
    return cf


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        raise SystemExit(1)


def main():
    base = tempfile.mkdtemp(prefix="s7a0_")
    try:
        d, out = os.path.join(base, "data"), os.path.join(base, "out")
        os.makedirs(d)
        cf = build(d)
        a0_read.main(d, cf, out)
        st = json.load(open(os.path.join(out, "structure.json")))
        hashes = [f["sha256"] for f in st["files"]] + [f["header"] or "" for f in st["files"]]
        texts = {}
        for n in os.listdir(out):
            t = open(os.path.join(out, n)).read()
            for h in hashes:
                t = t.replace(h, "")
            texts[n] = t
        check(all("27182" not in t for t in texts.values()), "no sentinel value in any extract")
        dims = [a.get("dims") or [] for f in st["files"] for a in f["arrays"]]
        check(not any(x in (874, 717, 719) for dd in dims for x in dd) and
              all("data_bytes" not in a for f in st["files"] for a in f["arrays"]),
              "no per-cycle length in structure.json")
        hm = [f for f in st["files"] if f["file"] == "Heatmap_Data.mat"][0]
        folded = [a for a in hm["arrays"] if a["class"] == "struct (per cycle)"]
        check(len(folded) == 6 and all(a["count"] == 3 for a in folded),
              "per-cycle structs folded to a count, one entry per pack")
        check(all("dims" not in a for a in folded), "folded entries carry no dimensions")
        check(set(folded[0]["fields"]) == {"t", "V", "I_B", "I_1", "I_2", "Ah_T", "Ah_1",
                                           "Ah_2", "Ah_T_Norm", "cycle"},
              "folded entries keep the field names")
        full_dims = [a for a in hm["arrays"] if a["path"].endswith("I_1_R_full")]
        check(len(full_dims) == 6 and full_dims[0]["dims"] == [3, 999],
              "resampled matrices keep their dimensions (the cycle count)")
        rows = list(csv.DictReader(open(os.path.join(out, "setpoints.csv"))))
        got = [(r["pack"], r["position"], r["cell"], float(r["set_point_C"]), r["role"]) for r in rows]
        check(got[4] == ("P32.5/+25.0", "B1", "B1109", 20.0, "cool") and
              got[5] == ("P32.5/+25.0", "B2", "B1103", 45.0, "warm") and
              got[10] == ("P32.5/-12.5", "B1", "B1107", 38.8, "warm") and
              got[11] == ("P32.5/-12.5", "B2", "B1102", 26.3, "cool") and
              got[0][4] == "uniform", "set points, cells and roles as Table 1 and the code")
        sched = list(csv.reader(open(os.path.join(out, "schedule.csv"))))
        check(len(sched) == 18 and sched[-1][1] == "2000" and "pause" in sched[2][3],
              "17 checks to cycle 2000, the pause after the check at 125")
        temp = json.load(open(os.path.join(out, "temperature.json")))
        check(temp["matches"] == [] and any(p.endswith(".t") for p in temp["fields_named_t"]),
              "no temperature variable; the time field listed apart")
        d2, out2 = os.path.join(base, "data2"), os.path.join(base, "out2")
        os.makedirs(d2)
        a0_read.main(d2, build(d2, plant_temperature=True), out2)
        temp2 = json.load(open(os.path.join(out2, "temperature.json")))
        check([m["path"] for m in temp2["matches"]] == ["Plate_Temp"], "a planted temperature variable is found")
        d3 = os.path.join(base, "data3")
        os.makedirs(d3)
        try:
            a0_read.main(d3, build(d3, bad_setpoint=True), os.path.join(base, "out3"))
            check(False, "a set point that differs from Table 1 stops the reader")
        except SystemExit as e:
            check("set point differs" in str(e), "a set point that differs from Table 1 stops the reader")
        print("ALL PASS")
    finally:
        shutil.rmtree(base)


if __name__ == "__main__":
    main()
