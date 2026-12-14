"""Check src/stage8/a0_columns_check.py on made-up tables of the columns pass (tests.csv and steps.csv of each source,
compare.csv).

Usage:  python3 -I tests/stage8_a0_columns_check_synthetic.py
"""
import csv
import hashlib
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "stage8"))
import a0_columns_check as CC              # noqa: E402

ok = True
T_HEAD = ["label", "rows", "steps", "test_time_first_s", "test_time_last_s", "sampling_smallest_s", "sampling_median_s",
          "sampling_largest_s", "columns_not_kept"]
S_HEAD = ["label", "order", "cycle_index", "step_index", "samples", "t_start_s", "t_end_s", "current_mean_A", "current_first_A",
          "current_last_A", "voltage_start_V", "voltage_end_V", "ambient_mean_C", "ambient_min_C", "ambient_max_C"]
C_COLS = ("test_time_s", "step_index", "cycle_index", "voltage_V", "current_A", "ambient_C")
C_HEAD = ["label", "rows_processed", "rows_raw", "rows_compared"] + [p + c for c in C_COLS for p in ("max_abs_diff_", "rows_that_differ_")]


def check(name, good, detail=""):
    global ok
    ok &= bool(good)
    print("%-5s %s %s" % ("ok" if good else "FAIL", name, detail))


def write(path, head, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def steps_of(label, rest1, amb, n=3):
    """A made-up test's steps: a rest of rest1 seconds, a discharge of 100 s at 14.5 A to 2.5 V, a rest of 2,699 s."""
    out, t = [], 1.0
    plan = [(rest1, 0, 0, 3.5, 3.6), (100.0, -14.5, -14.6, 4.1, 2.5), (2699.0, 0, 0, 2.5, 3.3)]
    for k, (dur, cur, last, v0, v1) in enumerate(plan[:n], 1):
        out.append([label, k, 1, k, int(dur) + 1, t, t + dur, cur, cur, last, v0, v1, amb + 0.5 * k, amb, amb + k])
        t += dur + 1
    return out


def folder(d, raw_rows=None, diff=0.0, drop_compare=False, raw_step_end=None, drop_step=False):
    A = ["M1_NMC_Unaged_R0_T10", 100, 3, 1, 99.5, 0.0008, 1, 1.17, 8]
    B = ["M2_NCA_Aged_R3_T25", 120, 3, 1, 121, 0.0001, 1, 2, 8]
    C = ["M1_NMC_Aged_R0_T25", 90, 2, 1.0005, 90, 1, 1, 1, 8]
    S = steps_of(A[0], 14399.0, 10.0) + steps_of(B[0], 1799.0, 25.0) + steps_of(C[0], 14399.0, 25.0, n=2)
    if drop_step:
        S = S[:-1]
    write(os.path.join(d, "processed", "steps.csv"), S_HEAD, S)
    if raw_step_end is not None:
        S = [list(x) for x in S]
        S[1][6] = raw_step_end
    write(os.path.join(d, "raw", "steps.csv"), S_HEAD, S)
    write(os.path.join(d, "processed", "tests.csv"), T_HEAD, [A, B, C])
    R = [x[:8] + [15] for x in (A, B, C)]
    if raw_rows is not None:
        R[0][1] = raw_rows
    write(os.path.join(d, "raw", "tests.csv"), T_HEAD, R)
    comp = [[x[0], x[1], x[1], x[1]] + [0, 0] * 6 for x in (A, B, C)]
    comp[1][10] = diff
    comp[1][11] = 1 if diff else 0
    write(os.path.join(d, "compare.csv"), C_HEAD, comp[:2] if drop_compare else comp)
    return d


def main():
    with tempfile.TemporaryDirectory() as t:
        d = folder(os.path.join(t, "a"))
        r = CC.check(d)
        raw = open(os.path.join(d, "compare.csv"), "rb").read()
        check("1 each file named by size and SHA-256", r["files"]["compare.csv"] == {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
              and set(r["files"]) == {"compare.csv", "processed/tests.csv", "raw/tests.csv", "processed/steps.csv", "raw/steps.csv"}, str(sorted(r["files"])))
        check("1 the tests, their rows and their steps", r["tests"] == 3 and r["rows"] == {"smallest": 90, "largest": 120} and
              r["steps_a_test"] == {"2": ["M1_NMC_Aged_R0_T25"], "3": 2}, str(r["steps_a_test"]))
        check("1 the two sources' tables agree but for the columns not kept", r["processed_and_raw_tables_agree"] is True and
              r["columns_not_kept"] == {"processed": [8], "raw": [15]})
        check("1 the comparison: every test, equal rows, nothing differs", r["compare"]["tests"] == 3 and
              r["compare"]["tests_with_unequal_rows"] == [] and r["compare"]["tests_with_any_difference"] == [] and
              r["compare"]["largest_abs_diff"] == {c: 0.0 for c in C_COLS}, str(r["compare"]))
        check("1 the sampling: median, the range of the smallest and largest step, the tests outside the usual",
              r["sampling"]["median_s"] == [1.0] and r["sampling"]["smallest_s"] == {"smallest": 0.0001, "largest": 1.0} and
              r["sampling"]["largest_s"] == {"smallest": 1.0, "largest": 2.0} and
              r["sampling"]["tests_with_a_step_of_2_s_or_more"] == ["M2_NCA_Aged_R3_T25"], str(r["sampling"]))
        r = CC.check(folder(os.path.join(t, "b"), diff=0.5))
        check("2 a difference in the module's voltage is named with its test", r["compare"]["tests_with_any_difference"] == ["M2_NCA_Aged_R3_T25"]
              and r["compare"]["largest_abs_diff"]["voltage_V"] == 0.5, str(r["compare"]))
        r = CC.check(folder(os.path.join(t, "c"), raw_rows=99))
        check("3 tables that disagree are said to", r["processed_and_raw_tables_agree"] is False)
        r = CC.check(folder(os.path.join(t, "e"), drop_compare=True))
        check("4 a test missing from the comparison is named", r["compare"]["tests_not_compared"] == ["M1_NMC_Aged_R0_T25"], str(r["compare"]))
        r = CC.check(folder(os.path.join(t, "f")))
        s1, s2, s3 = (r["steps"][k] for k in ("1", "2", "3"))
        check("5 the two sources' steps tables are equal, and each test has the steps its table counts",
              r["steps_tables_equal"] is True and r["tests_whose_steps_differ_from_their_table"] == [], str(r.get("steps_tables_equal")))
        check("5 a step across the tests: how many, its index and cycle, its duration", s1["tests"] == 3 and s3["tests"] == 2 and
              s1["step_index"] == [1] and s1["cycle_index"] == [1] and
              s1["duration_s"] == {"smallest": 1799.0, "median": 14399.0, "largest": 14399.0} and
              s3["duration_s"] == {"smallest": 2699.0, "median": 2699.0, "largest": 2699.0}, str(s1))
        check("5 a step's samples, currents and voltages as ranges", s2["samples"] == {"smallest": 101, "largest": 101} and
              s2["current_mean_A"] == {"smallest": -14.5, "largest": -14.5} and s2["current_last_A"] == {"smallest": -14.6, "largest": -14.6}
              and s2["voltage_start_V"] == {"smallest": 4.1, "largest": 4.1} and s2["voltage_end_V"] == {"smallest": 2.5, "largest": 2.5}, str(s2))
        check("5 a rest's durations counted by the minute, and no such count for a step with current",
              s1["duration_min_counted"] == {"30": 1, "240": 2} and s3["duration_min_counted"] == {"45": 2} and
              "duration_min_counted" not in s2, str(s1.get("duration_min_counted")))
        a = r["steps_by_ambient"]
        check("5 by the label's ambient: the step's duration and the ambient thermocouple's mean, extremes and range within the step",
              sorted(a) == ["10", "25"] and a["25"]["1"] == {
                  "tests": 2, "duration_s": {"smallest": 1799.0, "median": 8099.0, "largest": 14399.0},
                  "ambient_mean_C": {"smallest": 25.5, "largest": 25.5}, "ambient_min_C": 25.0, "ambient_max_C": 26.0,
                  "ambient_range_in_step_C": {"smallest": 1.0, "median": 1.0, "largest": 1.0}} and
              a["10"]["3"]["ambient_range_in_step_C"] == {"smallest": 3.0, "median": 3.0, "largest": 3.0} and a["25"]["3"]["tests"] == 1,
              str(a["25"]["1"]))
        r = CC.check(folder(os.path.join(t, "g"), raw_step_end=14400.5))
        check("6 steps tables that differ are said to", r["steps_tables_equal"] is False)
        r = CC.check(folder(os.path.join(t, "h"), drop_step=True))
        check("7 a test whose steps table has fewer steps than its tests table counts is named",
              r["tests_whose_steps_differ_from_their_table"] == ["M1_NMC_Aged_R0_T25"], str(r["tests_whose_steps_differ_from_their_table"]))
    print("ALL OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
