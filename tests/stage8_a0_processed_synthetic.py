"""Check src/stage8/a0_processed.py, the raw reader a0_read.py on the header the structure listing found, and
a0_compare.py, on a made-up archive.

The made-up processed files follow the layout the structure listing found in the real ones (DECISIONS, D124): a
struct `Data_processed` whose fields `Data` and `Cells_name` are tables, kept in the file's subsystem as a
FileWrapper__ cell in which a table's columns are one cell of arrays and its variable names another cell, five
places further on. Planted values stand in every cell-temperature and cell-current column, and one such column
carries a payload of the wrong size, so that code which unpacked it would stop: the checks are that the run ends
well and that no planted value reaches any output.

Usage:  python3 -I tests/stage8_a0_processed_synthetic.py
"""
import csv
import gzip
import json
import os
import struct
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src", "stage8")
sys.path.insert(0, HERE)
sys.path.insert(0, SRC)
import stage8_a0_synthetic as SY           # noqa: E402  (the small MAT and .xlsx writers and the planted values)
import a0_read as RD                       # noqa: E402
import a0_processed as PR                  # noqa: E402

ok = True
LONG = "Full factorial design of experiments dataset/"
COLS = ["Test_Times", "Step_Times", "Step_Index", "Cycle_Index", "VoltageV", "CurrentA",
        "TemperatureC_Cell_1", "TemperatureC_Cell_2", "TemperatureC_Cell_3", "TemperatureC_Cell_4",
        "Ambient_TemperatureC", "CurrentA_Cell_1", "CurrentA_Cell_2", "CurrentA_Cell_3", "CurrentA_Cell_4"]
RAW_HEAD = ["Date_Time", "Test_Time(s)", "Step_Time(s)", "Step_Index", "Cycle_Index", "Voltage(V)", "Current(A)",
            "Charge_Capacity(Ah)", "Discharge_Capacity(Ah)", "Charge_Energy(Wh)", "Discharge_Energy(Wh)",
            "Internal Resistance(Ohm)", "dV/dt(V/s)", "Aux_Voltage(V)_1", "Aux_Voltage(V)_2", "Aux_Voltage(V)_3",
            "Aux_Voltage(V)_4", "Aux_Voltage(V)_5", "Aux_Temperature(¡æ)_1", "Aux_Temperature(¡æ)_2",
            "Aux_Temperature(¡æ)_3", "Aux_Temperature(¡æ)_4", "Aux_Temperature(¡æ)_5"]
STEPS = [(1, 5, 0.0), (2, 4, 6.4), (3, 3, 0.0), (4, 6, -14.55)]      # (step index, samples, module current)


def check(name, good, detail=""):
    global ok
    ok &= bool(good)
    print("%-5s %s %s" % ("ok" if good else "FAIL", name, detail))


def series():
    """The kept columns of the made-up test: time, step time, step, cycle, voltage, current, ambient."""
    out, t = [], 0.0
    for step, n, cur in STEPS:
        for k in range(n):
            out.append((t, float(k), float(step), 1.0, 3.5 + 0.01 * t, cur, 25.0 + 0.001 * t))
            t += 1.0
    return out


def processed(shift=5, bad_names=False, v_add=0.0):
    """A processed file. shift: how far the names' cell lies after the columns' cell (5 in the real files)."""
    S = series()
    n = len(S)
    cols = []
    for c in COLS:
        if c == "TemperatureC_Cell_3":          # a payload of the wrong size: unpacking it would stop the run
            cols.append(SY.matrix(6, "", [n, 1], SY.el(9, struct.pack("<3d", *[SY.T_SENT[2]] * 3))))
        elif "TemperatureC_Cell" in c:
            cols.append(SY.dbl("", n, 1, [SY.T_SENT[int(c[-1]) - 1]] * n))
        elif "CurrentA_Cell" in c:
            cols.append(SY.dbl("", n, 1, [SY.I_SENT[int(c[-1]) - 1]] * n))
        elif c == "Step_Index":                  # MATLAB stores whole numbers in the smallest type that holds them
            cols.append(SY.matrix(6, "", [n, 1], SY.el(2, bytes(int(r[2]) for r in S))))
        elif c == "Cycle_Index":
            cols.append(SY.matrix(6, "", [n, 1], SY.el(4, struct.pack("<%dH" % n, *[int(r[3]) for r in S]))))
        else:
            j = {"Test_Times": 0, "Step_Times": 1, "VoltageV": 4, "CurrentA": 5, "Ambient_TemperatureC": 6}[c]
            add = v_add if c == "VoltageV" else 0.0
            cols.append(SY.dbl("", n, 1, [r[j] + (add if i == 7 else 0.0) for i, r in enumerate(S)]))
    names = SY.cell("", [1, 15], [SY.char("", ("X" + c) if bad_names and c == "Test_Times" else c) for c in COLS])
    one = SY.dbl("", 1, 1, [1.0])
    filler = [one] * (shift - 1)
    items = [SY.u8("", b"\0" * 16), SY.matrix(6, "", [0, 0], SY.el(9, b"")), SY.cell("", [1, 15], cols)] + filler + \
            [names, SY.struct_("", {"Description": SY.char("", "x")}),
             SY.cell("", [1, 4], [SY.char("", "Position_%d" % i) for i in (1, 2, 3, 4)])]
    fw = SY.opaque("", "FileWrapper__", SY.cell("", [len(items), 1], items))
    top = SY.struct_("Data_processed", {"Data": SY.ref("", 1), "Cells_name": SY.ref("", 2)})
    return SY.mat_file([top], SY.struct_("", {"MCOS": fw}))


def raw(empty_at=None):
    S = series()
    rows = [list(RAW_HEAD)]
    for i, r in enumerate(S):
        v = {"Date_Time": 45000.0 + i / 86400.0, "Test_Time(s)": r[0], "Step_Time(s)": r[1], "Step_Index": r[2],
             "Cycle_Index": r[3], "Voltage(V)": r[4], "Current(A)": r[5], "Aux_Voltage(V)_5": 5.0,
             "Aux_Temperature(¡æ)_5": r[6]}
        for k in range(4):
            v["Aux_Temperature(¡æ)_%d" % (k + 1)] = SY.T_SENT[k]
            v["Aux_Voltage(V)_%d" % (k + 1)] = SY.I_SENT[k]
        row = [v.get(h, 1.0) for h in RAW_HEAD]
        if empty_at == i:
            row[RAW_HEAD.index("Voltage(V)")] = None
        rows.append(row)
    return SY.xlsx([("Global_Info", [["TEST REPORT"], ["Planted", SY.T_SENT[0]]]), ("Data", rows)])


def archive(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files:
            zf.writestr(LONG + name, data)


def read_series(path):
    with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def main():
    P = "3_Module_level_experiments/Processed_data/"
    R = "3_Module_level_experiments/Raw_data/"
    S = series()

    # 1 the processed table, read in memory
    names, rows, info = PR.read_file(processed(), "M1_NMC_Unaged_R0_T25")
    check("1 the kept columns, in the reader's order", names == ["test_time_s", "step_time_s", "step_index", "cycle_index",
                                                               "voltage_V", "current_A", "ambient_C"], str(names))
    check("1 their values as the file holds them", [tuple(r) for r in rows] == S, str(rows[:2]))
    check("1 whole numbers stored as bytes and as 16-bit words are read", [r[2] for r in rows] == [x[2] for x in S] and
          {r[3] for r in rows} == {1.0})
    check("1 the eight columns of the cells are named as not kept",
          info["columns_not_kept"] == [c for c in COLS if "Cell" in c], str(info["columns_not_kept"]))
    check("1 the table's layout is recorded", info["table"]["rows"] == len(S) and info["table"]["variables"] == 15 and
          info["table"]["names_after_columns"] == 5, str(info["table"]))
    for what, data in (("the names five places on, not four", processed(shift=4)), ("no variable Test_Times", processed(bad_names=True))):
        try:
            PR.read_file(data, "x")
            check("1 stop: " + what, False, "no stop")
        except RD.Stop as err:
            check("1 stop: " + what, True, str(err)[:90])
    try:
        PR.read_file(b"MATLAB 7.3 MAT-file".ljust(200, b" "), "x")
        check("1 stop: a file of version 7.3", False)
    except RD.Stop:
        check("1 stop: a file of version 7.3", True)

    with tempfile.TemporaryDirectory() as d:
        z = os.path.join(d, "a.zip")
        archive(z, [(P + "M1_NMC_Unaged_R0_T25.mat", processed()), (P + "M2_NCA_Aged_R3_T40.mat", processed(v_add=0.5)),
                    (R + "M1_NMC_Unaged_R0_T25.xlsx", raw()), (R + "M2_NCA_Aged_R3_T40.xlsx", raw()),
                    ("1_Single_cell_characterisation/OCVDis_P14.mat", SY.mat_file([SY.dbl("OCV", 3, 1, [SY.T_SENT[0]] * 3)]))])
        # 2 the processed pass, run as on the laptop
        outp = os.path.join(d, "processed")
        r = SY.run(os.path.join(SRC, "a0_processed.py"), z, outp)
        check("2 the pass runs and ends with exit code 0", r.returncode == 0, r.stderr[-300:] + r.stdout[-200:])
        J = json.load(open(os.path.join(outp, "tests.json")))
        check("2 only the processed module files are opened", sorted(J["tests"]) == ["M1_NMC_Unaged_R0_T25", "M2_NCA_Aged_R3_T40"])
        t = J["tests"]["M1_NMC_Unaged_R0_T25"]
        check("2 the factors from the name, the rows and the sampling", t["factors"] == {"module": 1, "chemistry": "NMC",
              "ageing": "Unaged", "r_int_mohm": 0, "temp_c": 25} and t["rows"] == 18 and t["sampling_s"]["median"] == 1.0, str(t["factors"]))
        st = t["steps"]
        check("2 four steps with their samples, times and module current",
              [(s["step_index"], s["samples"], s["t_start_s"], s["t_end_s"]) for s in st] ==
              [(1, 5, 0.0, 4.0), (2, 4, 5.0, 8.0), (3, 3, 9.0, 11.0), (4, 6, 12.0, 17.0)] and
              abs(st[3]["current_mean_A"] + 14.55) < 1e-12 and abs(st[0]["ambient_mean_C"] - 25.002) < 1e-12 and
              st[0]["ambient_min_C"] == 25.0 and abs(st[0]["ambient_max_C"] - 25.004) < 1e-12, json.dumps(st[0])[:200])
        head, body = read_series(os.path.join(outp, "series", "M1_NMC_Unaged_R0_T25.csv.gz"))
        check("2 the series file holds the kept columns and no other", head == names and len(body) == 18 and
              [float(x) for x in body[7]] == list(S[7]), str(head))
        sc = list(csv.DictReader(open(os.path.join(outp, "steps.csv"), newline="")))
        check("2 steps.csv: one line a step and a test", len(sc) == 8 and sc[3]["label"] == "M1_NMC_Unaged_R0_T25" and
              sc[3]["step_index"] == "4" and float(sc[3]["current_mean_A"]) == -14.55 and float(sc[3]["t_end_s"]) == 17.0, str(sc[3]))
        tc = list(csv.DictReader(open(os.path.join(outp, "tests.csv"), newline="")))
        check("2 tests.csv: one line a test", len(tc) == 2 and tc[0]["rows"] == "18" and tc[0]["steps"] == "4", str(tc[0]))
        check("2 no planted value in any output", SY.no_sentinel(outp) == [], str(SY.no_sentinel(outp)[:3]))

        # 3 the raw reader on the header the listing found
        r_ = RD.roles(RAW_HEAD)
        check("3 the ambient thermocouple is the fifth, under the unit as the files spell it",
              r_.get(22) == "ambient_C" and sorted(r_.values()) == sorted(["date_time", "test_time_s", "step_time_s",
              "step_index", "cycle_index", "voltage_V", "current_A", "ambient_C"]), str(r_))
        outr = os.path.join(d, "raw")
        r = SY.run(os.path.join(SRC, "a0_read.py"), z, outr)
        check("3 the raw pass runs and ends with exit code 0", r.returncode == 0, r.stderr[-300:] + r.stdout[-200:])
        JR = json.load(open(os.path.join(outr, "tests.json")))
        tr = JR["tests"]["M1_NMC_Unaged_R0_T25"]
        check("3 the raw sheet Data is used, fifteen columns left unread by name",
              tr["sheets"] == ["Data"] and len(tr["columns_not_kept"]) == 15 and
              all(("Aux_Voltage" in c or "_1" in c or "_2" in c or "_3" in c or "_4" in c or "Capacity" in c or "Energy" in c
                   or "Resistance" in c or "dV/dt" in c) for c in tr["columns_not_kept"]), str(tr["columns_not_kept"]))
        check("3 the same steps as the processed file", [(s["step_index"], s["samples"]) for s in tr["steps"]] ==
              [(s["step_index"], s["samples"]) for s in st])
        check("3 no planted value in any output of the raw pass", SY.no_sentinel(outr) == [], str(SY.no_sentinel(outr)[:3]))

        # 4 the comparison of the two
        outc = os.path.join(d, "compare.csv")
        r = SY.run(os.path.join(SRC, "a0_compare.py"), outp, outr, outc)
        check("4 the comparison runs and ends with exit code 0", r.returncode == 0, r.stderr[-300:] + r.stdout[-200:])
        C = {x["label"]: x for x in csv.DictReader(open(outc, newline=""))}
        a, b = C["M1_NMC_Unaged_R0_T25"], C["M2_NCA_Aged_R3_T40"]
        check("4 a test whose two files agree: equal rows, every largest difference zero",
              a["rows_processed"] == "18" and a["rows_raw"] == "18" and
              all(float(a[k]) == 0.0 for k in a if k.startswith("max_abs_diff_")), str(a))
        check("4 a test whose voltage differs in one row by 0.5 V: found, the other columns at zero",
              abs(float(b["max_abs_diff_voltage_V"]) - 0.5) < 1e-12 and float(b["max_abs_diff_current_A"]) == 0.0 and
              b["rows_that_differ_voltage_V"] == "1", str(b))

        # 5 stops of the raw reader
        z2 = os.path.join(d, "b.zip")
        archive(z2, [(R + "M1_NMC_Unaged_R0_T25.xlsx", raw(empty_at=6))])
        r = SY.run(os.path.join(SRC, "a0_read.py"), z2, os.path.join(d, "raw2"))
        check("5 a kept cell that is empty: exit code 2, the test, the row and the column named",
              r.returncode == 2 and "M1_NMC_Unaged_R0_T25" in r.stderr and "voltage_V" in r.stderr and "row 8" in r.stderr, r.stderr[-200:])
        # 6 a processed file of another layout stops the processed pass with exit code 2
        z3 = os.path.join(d, "c.zip")
        archive(z3, [(P + "M1_NMC_Unaged_R0_T25.mat", processed(shift=4))])
        r = SY.run(os.path.join(SRC, "a0_processed.py"), z3, os.path.join(d, "p3"))
        check("6 a table laid out otherwise: exit code 2, the test named", r.returncode == 2 and "M1_NMC_Unaged_R0_T25" in r.stderr, r.stderr[-200:])
    print("ALL OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
