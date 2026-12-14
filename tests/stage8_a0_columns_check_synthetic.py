"""Check src/stage8/a0_columns_check.py on made-up tables of the columns pass (tests.csv of each source, compare.csv).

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


def folder(d, raw_rows=None, diff=0.0, drop_compare=False):
    A = ["M1_NMC_Unaged_R0_T10", 100, 8, 1, 99.5, 0.0008, 1, 1.17, 8]
    B = ["M2_NCA_Aged_R3_T25", 120, 8, 1, 121, 0.0001, 1, 2, 8]
    C = ["M1_NMC_Aged_R0_T25", 90, 7, 1.0005, 90, 1, 1, 1, 8]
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
              and set(r["files"]) == {"compare.csv", "processed/tests.csv", "raw/tests.csv"}, str(sorted(r["files"])))
        check("1 the tests, their rows and their steps", r["tests"] == 3 and r["rows"] == {"smallest": 90, "largest": 120} and
              r["steps_a_test"] == {"7": ["M1_NMC_Aged_R0_T25"], "8": 2}, str(r["steps_a_test"]))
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
    print("ALL OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
