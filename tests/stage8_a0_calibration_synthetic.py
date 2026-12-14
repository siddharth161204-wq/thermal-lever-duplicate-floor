"""Check src/stage8/a0_calibration.py on a made-up archive of Hall-sensor calibration files.

The made-up files follow the layout the structure listing found in the real ones (DECISIONS, D124): a top-level
table `Data` kept in the file's subsystem as a FileWrapper__ cell in which the nine columns are one cell of arrays
and their names another cell, five places further on. Each sensor's supplied current is an exact straight line of
its output plus a known disturbance, so the fitted line and the scatter about it are known in advance.

Usage:  python3 -I tests/stage8_a0_calibration_synthetic.py
"""
import csv
import json
import math
import os
import struct
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src", "stage8")
sys.path.insert(0, HERE)
sys.path.insert(0, SRC)
import stage8_a0_synthetic as SY           # noqa: E402  (the small MAT writer)
import a0_read as RD                       # noqa: E402
import a0_calibration as CA                # noqa: E402

ok = True
LONG = "Full factorial design of experiments dataset/"
FOLDER = "Parallel-connected module experimental campaign/2_Hall_sensors_calibration/"
COLS = ["Test_Times", "Step_Times", "Step_Index", "Cycle_Index", "CurrentA", "HallVoltage", "PowerSupplyVoltage",
        "CellTempData", "AmbientTempData"]


def check(name, good, detail=""):
    global ok
    ok &= bool(good)
    print("%-5s %s %s" % ("ok" if good else "FAIL", name, detail))


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def rows_of(k, n=40, ripple=0.0):
    """Sensor k: output v from 2.0 to 3.0 V; current = (10 + k) (v - 2.5) + 0.01 k, disturbed by d = 0.001 k as
    +d, -d, -d, +d in turn, which sums to zero and has no trend, so the fitted line is the exact one. With ripple, the supply moves and the output with it, so that only the output over the supply is a line."""
    out = []
    d = 0.001 * k
    for i in range(n):
        v0 = 2.0 + i / (n - 1.0)
        cur = (10.0 + k) * (v0 - 2.5) + 0.01 * k + (d if i % 4 in (0, 3) else -d)
        vs = 5.0 * (1.0 + ripple * math.sin(1.7 * i))
        out.append((0.1 * i, 0.1 * (i % 10), 1 + i // 10, 1, cur, v0 * vs / 5.0, vs, 23.0 + 0.01 * i, 22.5))
    return out


def cal_file(rows, shift=5, drop=None):
    n = len(rows)
    names = [c for c in COLS if c != drop]
    cols = []
    for c in names:
        j = COLS.index(c)
        if c == "Step_Index":                    # MATLAB stores whole numbers in the smallest type that holds them
            cols.append(SY.matrix(6, "", [n, 1], SY.el(2, bytes(int(r[j]) for r in rows))))
        else:
            cols.append(SY.dbl("", n, 1, [float(r[j]) for r in rows]))
    one = SY.dbl("", 1, 1, [1.0])
    items = [SY.u8("", b"\0" * 16), SY.matrix(6, "", [0, 0], SY.el(9, b"")), SY.cell("", [1, len(names)], cols)] + \
            [one] * (shift - 1) + [SY.cell("", [1, len(names)], [SY.char("", c) for c in names]),
                                   SY.struct_("", {"Description": SY.char("", "x")})]
    fw = SY.opaque("", "FileWrapper__", SY.cell("", [len(items), 1], items))
    return SY.mat_file([SY.ref("Data", 1)], SY.struct_("", {"MCOS": fw}))


def archive(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files:
            zf.writestr(LONG + name, data)


def main():
    # 1 one file, read in memory
    R = rows_of(3)
    got = CA.read_file(cal_file(R), "H3_Calibration")
    check("1 the nine columns by name, each as the file holds it", sorted(got) == sorted(COLS) and
          got["CurrentA"] == [r[4] for r in R] and got["HallVoltage"] == [r[5] for r in R] and
          got["Step_Index"] == [float(r[2]) for r in R], str(sorted(got)))
    for what, data in (("the names five places on, not four", cal_file(R, shift=4)), ("no column HallVoltage", cal_file(R, drop="HallVoltage"))):
        try:
            CA.one("H3_Calibration", CA.read_file(data, "H3_Calibration"))
            check("1 stop: " + what, False, "no stop")
        except RD.Stop as err:
            check("1 stop: " + what, True, str(err)[:90])

    # 2 the line and the scatter of one sensor, known in advance
    s = CA.one("H3_Calibration", got)
    check("2 the sensor's number from the file's name, its module and its position", s["sensor"] == 3 and s["module"] == 1 and
          s["position"] == 3 and CA.one("H7_Calibration", got)["module"] == 2 and CA.one("H7_Calibration", got)["position"] == 3,
          str((s["sensor"], s["module"], s["position"])))
    f = s["current_on_output"]
    check("2 the supplied current on the output: slope and intercept", close(f["slope"], 13.0, 1e-6) and
          close(f["intercept"], -13.0 * 2.5 + 0.03, 1e-6), "%r %r" % (f["slope"], f["intercept"]))
    check("2 the scatter about that line is the disturbance's, 0.003 A", close(f["rms_A"], 0.003, 1e-6) and
          close(f["largest_abs_A"], 0.003, 1e-6), "%r %r" % (f["rms_A"], f["largest_abs_A"]))
    check("2 the rows, the ranges and the steps", s["rows"] == 40 and close(s["current_A"]["smallest"], min(r[4] for r in R)) and
          close(s["output_V"]["largest"], 3.0) and close(s["supply_V"]["mean"], 5.0) and s["supply_V"]["sd"] == 0.0 and
          s["steps"] == 4 and close(s["test_time_s"]["last"], 3.9) and close(s["cell_C"]["largest"], 23.39) and
          close(s["ambient_C"]["mean"], 22.5), str(s["supply_V"]))
    g = s["current_on_output_over_supply"]
    check("2 with a steady supply the second form is the same line, its slope five times larger",
          close(g["slope"], 65.0, 1e-6) and close(g["rms_A"], f["rms_A"], 1e-6), "%r" % g["slope"])
    s2 = CA.one("H3_Calibration", CA.read_file(cal_file(rows_of(3, ripple=0.02)), "H3_Calibration"))
    check("2 with a supply that moves, only the output over the supply stays on the line",
          close(s2["current_on_output_over_supply"]["rms_A"], 0.003, 1e-3) and s2["current_on_output"]["rms_A"] > 0.05,
          "%r %r" % (s2["current_on_output"]["rms_A"], s2["current_on_output_over_supply"]["rms_A"]))

    # 3 the archive: the eight calibration files and no other, the table and the record
    with tempfile.TemporaryDirectory() as t:
        z = os.path.join(t, "a.zip")
        files = [(FOLDER + "H%d_Calibration.mat" % k, cal_file(rows_of(k))) for k in range(8, 0, -1)]
        files.append(("Parallel-connected module experimental campaign/3_Module_level_experiments/Processed_data/x/M1_NMC_Unaged_R0_T25.mat", b"not a MAT-file"))
        files.append(("Parallel-connected module experimental campaign/1_Single_cell_characterisation/NMC_cells/OCVDis_P2.mat", b"not a MAT-file"))
        archive(z, files)
        out = os.path.join(t, "out")
        rc = CA.main(z, out)
        rows = list(csv.DictReader(open(os.path.join(out, "calibration.csv"), newline="", encoding="utf-8")))
        check("3 the run ends well and reads the eight calibration files only", rc == 0 and [r["file"] for r in rows] ==
              ["H%d_Calibration" % k for k in range(1, 9)], str([r["file"] for r in rows]))
        check("3 the table: sensor, module, position, rows and the first line", [r["module"] for r in rows] == list("11112222") and
              [r["position"] for r in rows] == list("12341234") and rows[4]["rows"] == "40" and
              close(float(rows[4]["slope_A_per_V"]), 15.0, 1e-6) and close(float(rows[4]["rms_A"]), 0.005, 1e-6) and
              close(float(rows[4]["ratio_slope_A"]), 75.0, 1e-6), str(rows[4]))
        j = json.load(open(os.path.join(out, "calibration.json"), encoding="utf-8"))
        check("3 the record holds each sensor's two lines and where it was read", len(j["sensors"]) == 8 and
              j["sensors"][0]["member"].endswith("H1_Calibration.mat") and "current_on_output" in j["sensors"][0], str(list(j)))
        m = j["modules"]
        want = 3.0 * math.sqrt(sum((0.001 * k) ** 2 for k in (5, 6, 7, 8)))
        check("3 a module's tolerance: three times the root sum of squares of its four sensors' scatter",
              sorted(m) == ["1", "2"] and m["2"]["sensors"] == [5, 6, 7, 8] and close(m["2"]["tolerance_A"], want, 1e-6),
              "%r against %r" % (m["2"]["tolerance_A"], want))
        z2 = os.path.join(t, "b.zip")
        archive(z2, files[1:])
        try:
            CA.main(z2, os.path.join(t, "out2"))
            check("3 stop: seven calibration files where eight are expected", False, "no stop")
        except RD.Stop as err:
            check("3 stop: seven calibration files where eight are expected", True, str(err)[:90])
    print("ALL OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
