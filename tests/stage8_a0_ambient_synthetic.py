"""Check src/stage8/a0_ambient.py on made-up series of the columns pass.

A made-up test has the eight steps of the real ones in short: rests with no current at step indices 1, 4 and 6 and
a discharge at step index 5. Its ambient is built so that every number the pass writes is known in advance: a
steady ambient, a straight drift, a cycle of known size and period, and a single reading held apart. A planted
value stands in a column the pass has no business with, and must reach no output.

Usage:  python3 -I tests/stage8_a0_ambient_synthetic.py
"""
import csv
import gzip
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "stage8"))
import a0_read as RD                       # noqa: E402
import a0_ambient as AM                    # noqa: E402

ok = True
HEAD = ["test_time_s", "step_time_s", "step_index", "cycle_index", "voltage_V", "current_A", "ambient_C"]
PLANT = 31415.9265
#        step index, samples, module current
PLAN = [(1, 2000, 0.0), (2, 50, 6.4), (3, 50, 3.0), (4, 700, 0.0), (5, 1200, -14.55), (6, 2700, 0.0), (7, 50, 6.4), (8, 50, 3.0)]


def check(name, good, detail=""):
    global ok
    ok &= bool(good)
    print("%-5s %s %s" % ("ok" if good else "FAIL", name, detail))


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def ambient(step, k, n, kind):
    """The made-up ambient at sample k of n in a step."""
    if kind == "steady":
        return 25.0
    if step == 1:                              # falls by 0.5 K to sample 700, then steady: the last 1,200 s are flat
        return 25.5 - 0.5 * min(k, 700) / 700.0
    if step == 4:
        return 25.0 + (0.25 if k % 2 == 0 else -0.25)        # two readings apart, in turn
    if step == 5:
        return 25.0 + 0.001 * k                # a straight drift of 1.199 K over the step
    if step == 6:                              # a cycle of 0.8 K either way with a period of 300 s: nine cycles
        return 25.0 + 0.8 * math.sin(2.0 * math.pi * k / 300.0) + (3.0 if kind == "spike" and k == 1500 else 0.0)
    return 25.0


def write_series(folder, label, kind="shaped", plan=PLAN, extra=True):
    os.makedirs(folder, exist_ok=True)
    head = HEAD + (["planted"] if extra else [])
    with gzip.open(os.path.join(folder, label + ".csv.gz"), "wt", newline="", encoding="utf-8") as g:
        w = csv.writer(g)
        w.writerow(head)
        t = 1.0
        for step, n, cur in plan:
            for k in range(n):
                row = [t, float(k), float(step), 1.0, 3.7, cur, ambient(step, k, n, kind)]
                w.writerow(row + ([PLANT] if extra else []))
                t += 1.0


def main():
    with tempfile.TemporaryDirectory() as d:
        S = os.path.join(d, "series")
        write_series(S, "M1_NMC_Unaged_R0_T25")
        write_series(S, "M2_NCA_Aged_R3_T25", kind="steady")
        write_series(S, "M2_NMC_Aged_R1_T25", kind="spike")
        out = os.path.join(d, "out")
        rc = AM.main(S, out)
        steps = list(csv.DictReader(open(os.path.join(out, "ambient_steps.csv"), newline="", encoding="utf-8")))
        tests = {r["label"]: r for r in csv.DictReader(open(os.path.join(out, "ambient_tests.csv"), newline="", encoding="utf-8"))}
        check("1 the run ends well: a line a step and a test, and a line a test", rc == 0 and len(steps) == 24 and len(tests) == 3,
              "%d %d" % (len(steps), len(tests)))
        text = open(os.path.join(out, "ambient_steps.csv"), encoding="utf-8").read() + open(os.path.join(out, "ambient_tests.csv"), encoding="utf-8").read()
        check("1 no value of a column the pass does not want reaches an output", "31415" not in text and "31416" not in text)
        A = tests["M1_NMC_Unaged_R0_T25"]
        F = lambda r, k: float(r[k])           # noqa: E731
        st = {int(r["order"]): r for r in steps if r["label"] == "M1_NMC_Unaged_R0_T25"}

        # 2 a straight drift: the discharge
        check("2 the discharge: samples, duration, mean and extremes", st[5]["step_index"] == "5" and st[5]["samples"] == "1200" and
              close(F(st[5], "duration_s"), 1199.0) and close(F(st[5], "mean_C"), 25.5995) and close(F(st[5], "min_C"), 25.0) and
              close(F(st[5], "max_C"), 26.199), str(st[5]))
        check("2 a straight drift is all line: the line's change, nothing left about it, no cycle",
              close(F(A, "dis_line_change_K"), 1.199, 1e-6) and F(A, "dis_sd_about_line_K") < 1e-9 and A["dis_cycles"] == "0" and
              close(F(A, "dis_largest_jump_K"), 0.001, 1e-6) and close(F(A, "dis_sd_K"), 0.001 * math.sqrt((1200 ** 2 - 1) / 12.0), 1e-6),
              "%s %s %s" % (A["dis_line_change_K"], A["dis_sd_about_line_K"], A["dis_cycles"]))
        check("2 the width between the 5th and the 95th percentile", close(F(A, "dis_p05_p95_K"), 0.001 * (1139 - 59), 1e-6), A["dis_p05_p95_K"])

        # 3 a cycle: the rest after the discharge
        check("3 a cycle of 0.8 K and 300 s over 2,700 s: nine cycles, its size as a standard deviation, smooth from sample to sample",
              A["r3_cycles"] == "9" and close(F(A, "r3_sd_about_line_K"), 0.8 / math.sqrt(2.0), 2e-2) and F(A, "r3_ac1") > 0.99 and
              close(F(A, "r3_period_s"), 2699.0 / 9.0, 1e-6) and close(F(A, "r3_largest_jump_K"), 0.8 * 2 * math.pi / 300.0, 1e-3),
              "%s %s %s %s" % (A["r3_cycles"], A["r3_sd_about_line_K"], A["r3_ac1"], A["r3_period_s"]))
        last = [ambient(6, k, 2700, "shaped") for k in range(2700) if k > 2699 - 600]
        check("3 the last ten minutes of that rest: the 600 s that end at its last sample", A["r3_last600_samples"] == "600" and
              close(F(A, "r3_last600_mean_C"), math.fsum(last) / 600.0), "%s %s" % (A["r3_last600_samples"], A["r3_last600_mean_C"]))
        cool = [ambient(6, k, 2700, "shaped") for k in range(2700) if k + 1 >= 1200]
        m = math.fsum(cool) / len(cool)
        check("3 the cooling window, from 1,200 s after the discharge's last sample to the rest's end",
              A["r3_from1200_samples"] == str(len(cool)) and close(F(A, "r3_from1200_mean_C"), m) and
              close(F(A, "r3_from1200_sd_K"), math.sqrt(math.fsum((x - m) ** 2 for x in cool) / len(cool))) and A["r3_from1200_cycles"] == "5",
              "%s %s %s" % (A["r3_from1200_samples"], A["r3_from1200_sd_K"], A["r3_from1200_cycles"]))

        # 4 the first rest's two windows, the rest before the discharge, the logger's step
        check("4 the first rest: its last ten minutes flat at 25.0, the ten before them too, though the rest began 0.5 K higher",
              close(F(A, "r1_last600_mean_C"), 25.0) and close(F(A, "r1_before600_mean_C"), 25.0) and F(A, "r1_last600_sd_K") == 0.0 and
              F(A, "r1_last600_line_change_K") == 0.0 and close(F(st[1], "max_C"), 25.5), "%s %s" % (A["r1_last600_mean_C"], A["r1_before600_mean_C"]))
        check("4 the smallest difference between two distinct readings over the first rest", close(F(A, "r1_resolution_K"), 0.5 / 700.0, 1e-5),
              A["r1_resolution_K"])
        check("4 two readings in turn: no smoothness from sample to sample, a cycle every two samples", F(st[4], "ac1") < -0.99 and
              st[4]["cycles"] == "350" and close(F(A, "r2_last600_mean_C"), 25.0) and close(F(A, "r2_last600_sd_K"), 0.25) and
              close(F(st[4], "resolution_K"), 0.5), "%s %s" % (st[4]["ac1"], st[4]["cycles"]))

        # 5 a steady ambient and a single reading held apart
        B = tests["M2_NCA_Aged_R3_T25"]
        check("5 a steady ambient: nothing about the line, no cycle, and the measures that need a scatter left empty",
              F(B, "dis_sd_K") == 0.0 and B["dis_cycles"] == "0" and B["dis_ac1"] == "" and B["r3_period_s"] == "" and B["r1_resolution_K"] == "",
              str((B["dis_sd_K"], B["dis_ac1"], B["r3_period_s"], B["r1_resolution_K"])))
        C = tests["M2_NMC_Aged_R1_T25"]
        check("5 one reading 3 K apart shows as the largest jump and widens the extremes, not the percentiles",
              F(C, "r3_largest_jump_K") > 2.9 and close(F(C, "r3_p05_p95_K"), F(A, "r3_p05_p95_K"), 1e-2) and
              F([r for r in steps if r["label"] == "M2_NMC_Aged_R1_T25" and r["order"] == "6"][0], "max_C") > 27.0,
              "%s %s" % (C["r3_largest_jump_K"], C["r3_p05_p95_K"]))

        # 6 stops
        for what, kw in (("a test whose steps are not 1 to 8 in turn", {"plan": PLAN[:5] + PLAN[6:]}),
                         ("a first rest shorter than twenty minutes", {"plan": [(1, 1100, 0.0)] + PLAN[1:]})):
            S2 = os.path.join(d, "s" + what[:6].replace(" ", "_"))
            write_series(S2, "M1_NMC_Unaged_R0_T10", **kw)
            try:
                AM.main(S2, os.path.join(d, "o" + what[:6].replace(" ", "_")))
                check("6 stop: " + what, False, "no stop")
            except RD.Stop as err:
                check("6 stop: " + what, True, str(err)[:100])
        try:
            AM.main(os.path.join(d, "nothing_here"), os.path.join(d, "o3"))
            check("6 stop: no series", False, "no stop")
        except RD.Stop as err:
            check("6 stop: no series", True, str(err)[:100])
    print("ALL OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
