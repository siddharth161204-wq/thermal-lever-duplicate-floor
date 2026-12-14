"""Check src/stage8/a0_ambient_check.py on made-up tables of the calibration and ambient pass.

Usage:  python3 -I tests/stage8_a0_ambient_check_synthetic.py
"""
import csv
import hashlib
import math
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "src", "stage8"))
import a0_ambient as AM                    # noqa: E402  (the tests table's header)
import a0_calibration as CA                # noqa: E402
import a0_ambient_check as AC              # noqa: E402
import stage8_a0_calibration_synthetic as TC   # noqa: E402  (its made-up calibration files)
import stage8_a0_ambient_synthetic as TA       # noqa: E402  (its made-up series)

ok = True
CAL_HEAD = ["file", "sensor", "module", "position", "rows", "steps", "test_time_last_s", "current_min_A", "current_max_A",
            "output_min_V", "output_max_V", "supply_mean_V", "supply_sd_V", "cell_mean_C", "ambient_mean_C",
            "slope_A_per_V", "intercept_A", "rms_A", "largest_abs_A",
            "ratio_slope_A", "ratio_intercept_A", "ratio_rms_A", "ratio_largest_abs_A"]


def check(name, good, detail=""):
    global ok
    ok &= bool(good)
    print("%-5s %s %s" % ("ok" if good else "FAIL", name, detail))


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def write(path, head, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def folder(d, sensors=8, with_steps=False):
    cal = []
    for k in range(1, sensors + 1):
        cal.append(["H%d_Calibration" % k, k, 1 if k <= 4 else 2, k if k <= 4 else k - 4, 2463, 30, 246.2, -9.7, 9.7, 1.5, 3.5,
                    5.0, 0.001, 23.0, 23.0, 10.0 + k, -25.0, 0.01 * k, 0.05, 50.0, -25.0, 0.02 if k == 2 else 0.005 * k, 0.04])
    write(os.path.join(d, "calibration.csv"), CAL_HEAD, cal)
    rows = []
    for label, shift, sd, cyc in (("M1_NMC_Unaged_R0_T10", 0.02, 0.5, 9), ("M2_NCA_Aged_R3_T10", -0.2, 0.7, 11),
                                  ("M1_NMC_Aged_R0_T25", 0.05, 0.1, "")):
        r = {k: 0.25 for k in AM.TEST_HEAD}
        r.update({"r1_last600_mean_C": 10.0 + shift, "r1_before600_mean_C": 10.0, "dis_sd_about_line_K": sd, "dis_cycles": cyc,
                  "dis_period_s": (4500.0 / cyc if cyc else ""), "r1_resolution_K": ""})
        rows.append([label] + [r[k] for k in AM.TEST_HEAD])
    write(os.path.join(d, "ambient_tests.csv"), ["label"] + AM.TEST_HEAD, rows)
    if with_steps:
        write(os.path.join(d, "ambient_steps.csv"), ["label", "order"], [["x", 1]])
    return d


def main():
    with tempfile.TemporaryDirectory() as t:
        d = folder(os.path.join(t, "a"))
        r = AC.check(d)
        raw = open(os.path.join(d, "calibration.csv"), "rb").read()
        check("1 the files that are there, each by size and SHA-256; the steps table may be absent",
              sorted(r["files"]) == ["ambient_tests.csv", "calibration.csv"] and
              r["files"]["calibration.csv"] == {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}, str(sorted(r["files"])))
        check("1 with the steps table there, it is named too", "ambient_steps.csv" in AC.check(folder(os.path.join(t, "b"), with_steps=True))["files"])
        c = r["calibration"]
        check("2 the sensors: eight, each with its module, position, line and scatter", c["sensors"] == 8 and
              c["by_sensor"]["5"] == {"module": 2, "position": 1, "rows": 2463, "slope_A_per_V": 15.0, "intercept_A": -25.0, "rms_A": 0.05,
                                      "largest_abs_A": 0.05, "ratio_rms_A": 0.025, "supply_mean_V": 5.0, "supply_sd_V": 0.001,
                                      "current_min_A": -9.7, "current_max_A": 9.7}, str(c["by_sensor"]["5"]))
        check("2 a module's tolerance, three times the root sum of squares of its four sensors' scatter about the first line",
              close(c["modules"]["1"]["tolerance_A"], 3 * math.sqrt(0.01 ** 2 * (1 + 4 + 9 + 16))) and c["modules"]["2"]["sensors"] == [5, 6, 7, 8]
              and close(c["modules"]["2"]["root_sum_of_squares_A"], 0.01 * math.sqrt(25 + 36 + 49 + 64)), str(c["modules"]))
        check("2 which form leaves the smaller scatter, sensor by sensor", c["sensors_with_smaller_scatter"] ==
              {"current_on_output": [2], "current_on_output_over_supply": [1, 3, 4, 5, 6, 7, 8]}, str(c["sensors_with_smaller_scatter"]))
        a = r["ambient"]
        check("3 the tests and their ambients", a["tests"] == 3 and a["tests_by_ambient"] == {"10": 2, "25": 1}, str(a["tests_by_ambient"]))
        x = a["by_ambient"]["10"]["dis_sd_about_line_K"]
        check("3 a measure across the tests of one ambient: how many have it, smallest, median, largest, and in which tests",
              x == {"tests": 2, "smallest": 0.5, "median": 0.6, "largest": 0.7, "above_zero": 2, "below_zero": 0,
                    "smallest_in": "M1_NMC_Unaged_R0_T10", "largest_in": "M2_NCA_Aged_R3_T10"} and
              a["all"]["dis_sd_about_line_K"] == {"tests": 3, "smallest": 0.1, "median": 0.5, "largest": 0.7, "above_zero": 3,
                                                  "below_zero": 0, "smallest_in": "M1_NMC_Aged_R0_T25",
                                                  "largest_in": "M2_NCA_Aged_R3_T10"}, str(x))
        check("3 an empty cell is left out and counted as absent", a["all"]["dis_period_s"]["tests"] == 2 and
              a["all"]["r1_resolution_K"] == {"tests": 0} and a["by_ambient"]["25"]["dis_cycles"] == {"tests": 0}, str(a["all"]["dis_period_s"]))
        s = a["first_rest_last_ten_minutes_less_the_ten_before_K"]
        check("3 the first rest: the ambient's last ten minutes less the ten before, and the tests beyond 0.05 K in size",
              close(s["smallest"], -0.2) and close(s["largest"], 0.05) and s["tolerance_K"] == 0.05 and
              s["tests_beyond_the_tolerance"] == ["M2_NCA_Aged_R3_T10"] and s["above_zero"] == 2 and s["below_zero"] == 1 and
              s["smallest_in"] == "M2_NCA_Aged_R3_T10" and s["tests_beyond_the_tolerance_by_ambient"] == {"10": 1, "25": 0}, str(s))
        try:
            AC.check(folder(os.path.join(t, "c"), sensors=7))
            check("4 stop: seven sensors", False, "no stop")
        except SystemExit as err:
            check("4 stop: seven sensors", True, str(err)[:80])
        # 5 the two passes' own tables, written by the passes from made-up inputs, go through the check
        z = os.path.join(t, "a.zip")
        TC.archive(z, [(TC.FOLDER + "H%d_Calibration.mat" % k, TC.cal_file(TC.rows_of(k))) for k in range(1, 9)])
        S = os.path.join(t, "series")
        TA.write_series(S, "M1_NMC_Unaged_R0_T25")
        TA.write_series(S, "M2_NCA_Aged_R3_T25", kind="steady")
        e = os.path.join(t, "e")
        os.makedirs(e)
        rc = (CA.main(z, os.path.join(t, "cal")), AM.main(S, os.path.join(t, "amb")))
        shutil.copy(os.path.join(t, "cal", "calibration.csv"), e)
        for name in ("ambient_tests.csv", "ambient_steps.csv"):
            shutil.copy(os.path.join(t, "amb", name), e)
        r = AC.check(e)
        c, a = r["calibration"], r["ambient"]
        check("5 the passes' own tables: three files named, eight sensors, each sensor's scatter and its module's tolerance",
              rc == (0, 0) and len(r["files"]) == 3 and c["sensors"] == 8 and
              all(close(c["by_sensor"][str(k)]["rms_A"], 0.001 * k, 1e-6) for k in range(1, 9)) and
              close(c["modules"]["1"]["tolerance_A"], 0.003 * math.sqrt(30.0), 1e-6) and
              close(c["modules"]["2"]["tolerance_A"], 0.003 * math.sqrt(174.0), 1e-6), str(c["modules"]))
        check("5 the passes' own tables: the tests, the drift over the discharge and the cycles of the third rest",
              a["tests"] == 2 and a["tests_by_ambient"] == {"25": 2} and
              close(a["all"]["dis_line_change_K"]["largest"], 1.199, 1e-6) and a["all"]["dis_line_change_K"]["smallest"] == 0.0 and
              a["all"]["r3_cycles"]["largest"] == 9.0 and
              a["first_rest_last_ten_minutes_less_the_ten_before_K"]["tests_beyond_the_tolerance"] == [],
              str((a["all"]["dis_line_change_K"], a["all"]["r3_cycles"])))
    print("ALL OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
