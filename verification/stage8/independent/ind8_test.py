#!/usr/bin/env python3
"""Stage 8, check V2: tests of the independent recomputation on the made-up archive (tests/stage8_fixture.py).

Builds the archives and runs both parts on each:
  a   the fixture as written, without raw files;
  b   the fixture as written, with raw files (the currents' check of SPEC section 8);
  v   (only with --variant) a variant made with the fixture's own code and its own truth_of, with a ramp of the
      ambient before the first rest's last twenty minutes, a second zero-sum ripple on the discharge currents and a
      second bump in the third rest's first 1,200 s. The fixture as fixed now carries all three of its own (FLAGS.md
      F1 to F3), so the variant is no longer needed for the truth to be checkable; it is kept as an extra.

Then checks every planted answer of truth.json, strictly (no CONFLICT is allowed any longer), the planted fitted and
ambient changes (SPEC 3.3, 11.20), the factorial's effects on the planted S_target, how unusable and flagged tests
are handled, and the results-file readings of SPEC 11.2, 11.14, 11.24, 11.25 and 11.26.

Usage:
  python3 -I verification/stage8/independent/ind8_test.py [--work DIR] [--skip-raw] [--variant] [--faults]
  --faults: also plants six faults, one at a time, in a copy of ind8_laptop.py and reruns the checks on archive a.
"""
import argparse
import importlib
import json
import math
import os
import shutil
import subprocess
import sys
import time

import numpy as np

sys.dont_write_bytecode = True       # no __pycache__ in this folder from the imports below

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TESTS = os.path.join(ROOT, "tests")
LAPTOP = os.path.join(HERE, "ind8_laptop.py")
WORK = os.path.join(HERE, "ind8.py")
TABLE5 = os.path.join(ROOT, "inputs", "piombo2024", "table5_test_matrix.csv")
CAL = os.path.join(ROOT, "results", "stage8_a0_ambient_calibration", "calibration.csv")


class Checker:
    def __init__(self, tag):
        self.tag = tag
        self.n_ok = self.n_fail = 0
        self.fails = []

    def check(self, name, good, detail=""):
        if good:
            self.n_ok += 1
        else:
            self.n_fail += 1
            self.fails.append(name)
            print("  FAIL     [%s] %s %s" % (self.tag, name, detail))

    def summary(self):
        print("  [%s] %d checks passed, %d failed" % (self.tag, self.n_ok, self.n_fail))


def close(a, b, rel=1e-6, ab=1e-9):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= max(ab, rel * max(abs(a), abs(b)))


# ================================================================================================ the archives
def fixture_module():
    if TESTS not in sys.path:
        sys.path.insert(0, TESTS)
    import stage8_fixture as FX
    return importlib.reload(FX)


def build(kind, out):
    t0 = time.time()
    if kind in ("a", "b"):
        r = subprocess.run([sys.executable, "-I", os.path.join(TESTS, "stage8_fixture.py"), out] +
                           (["--no-raw"] if kind == "a" else []), capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("fixture build failed: " + r.stderr[-400:])
    else:
        build_variant(out)
    return time.time() - t0


def build_variant(out):
    """Archive v: the fixture's own series() and truth_of(), with the three changes named in the head of this file."""
    FX = fixture_module()
    orig = FX.series

    def series_v(r, P):
        S = orig(r, P)
        t_no = int(r["test_no"])
        t, k = S["t"], S["k"]
        # (1) the first rest: the ambient ramps down by 0.3 K and holds still over the last twenty minutes
        m1 = k == 1
        t1 = t[m1][-1]
        tt = t[m1]
        amb1 = float(r["temp_c"]) + 0.3 + 0.3 * np.clip((t1 - 1200.0 - tt) / (t1 - 1200.0), 0.0, 1.0)
        if t_no in FX.AMB_STEP:
            amb1 = amb1 + np.where(tt > t1 - 600.0, 0.0, 0.2)
        drift = np.zeros((tt.size, 4))
        w1 = tt >= t1 - 1200.0
        ramp = 0.2 * (tt[w1] - (t1 - 1200.0)) / 600.0
        if t_no in FX.DRIFT_ONE:
            drift[w1, 1] = ramp
        if t_no in FX.DRIFT_ALL:
            drift[w1, :] = ramp[:, None]
        temps1 = amb1[:, None] + P["off"][None, :] + drift
        if t_no in FX.QUANT:
            temps1 = np.round(temps1 / 0.1) * 0.1
            amb1 = np.round(amb1 / 0.1) * 0.1
        S["amb"] = S["amb"].copy()
        S["amb"][m1] = amb1
        S["temps"][m1] = temps1
        # (2) a ripple on the cells' currents in the discharge, summing to zero over the four cells
        m5 = k == 5
        p5 = S["p"][m5]
        S["Itrue"][m5] += 0.05 * np.sin(2.0 * math.pi * 3.0 * p5 / FX.STEP_S[5])[:, None] * np.array([1.0, -1.0, 1.0, -1.0])[None, :]
        hall = S["Itrue"] / P["gain"] + P["zero"][None, :]
        hall[:, 0] += S["eps"]
        S["file_I"] = -hall
        if t_no in FX.CLIPPED:
            S["file_I"][:, 2] = np.maximum(S["file_I"][:, 2], -2.0)
        # (3) a bump on the rises at the start of the third rest, gone 1,200 s after the discharge
        m6 = k == 6
        te = t[m5][-1]
        dtt = t[m6] - te
        bump = np.where(dtt < 1200.0, 0.05 * (1.0 - dtt / 1200.0), 0.0)[:, None] * np.array([1.0, 0.5, 0.25, 0.75])[None, :]
        S["theta"][m6] += bump
        S["temps"][m6] += bump
        return S

    FX.series = series_v
    try:
        FX.build(out, raw=False)
    finally:
        FX.series = orig


# ================================================================================================ the runs
def run_parts(fx, out_l, out_json, laptop_script=LAPTOP, quick=True, partb=True, extra_l=()):
    t0 = time.time()
    r = subprocess.run([sys.executable, "-I", laptop_script, "--archive", os.path.join(fx, "archive.zip"), "--manifest",
                        os.path.join(fx, "manifest_files.csv"), "--out", out_l, "--table5", TABLE5, "--calibration", CAL]
                       + list(extra_l), capture_output=True, text=True)
    tl = time.time() - t0
    if r.returncode != 0:
        return {"laptop_rc": r.returncode, "laptop_out": (r.stdout + r.stderr)[-600:], "t_laptop": tl}
    t0 = time.time()
    r2 = subprocess.run([sys.executable, "-I", WORK, "--laptop", out_l, "--out", out_json] + (["--quick"] if quick else [])
                        + ([] if partb else ["--no-partb"]), capture_output=True, text=True)
    tw = time.time() - t0
    return {"laptop_rc": 0, "work_rc": r2.returncode, "work_out": (r2.stdout + r2.stderr)[-1500:], "t_laptop": tl, "t_work": tw}


# ================================================================================================ the checks
def planted_changes(fx_truth):
    """The fixture's planted first rest, from its own series: the signed change of the ambient between the ten
    minutes before and the last ten (SPEC 11.20) by the trapezoid; and each cell's fitted change (SPEC 3.3), the
    unweighted least-squares slope of its planted reading over the last ten minutes times 600 s (0.2 K for a cell
    planted to drift, zero for a steady one, and the planted ambient step seen by every cell in AMB_STEP)."""
    FX = fixture_module()
    rows = {int(r["test_no"]): r for r in FX.table5()}
    out = {}
    for lab, tr in fx_truth.items():
        t_no = tr["number"]
        r = rows[t_no]
        P = FX.planted(r, np.random.default_rng([20261217, t_no]))
        S = FX.series(r, P)
        t, k, amb = S["t"], S["k"], S["amb"]
        t1 = t[k == 1][-1]
        w = (k == 1) & (t >= t1 - 600.0)
        wb = (k == 1) & (t >= t1 - 1200.0) & (t <= t1 - 600.0)

        def tm(x, tt):
            return float(np.sum((x[1:] + x[:-1]) * np.diff(tt)) * 0.5 / (tt[-1] - tt[0]))
        tc = t[w] - t[w].mean()
        fc = [float(np.sum(tc * (S["temps"][w, i] - S["temps"][w, i].mean())) / np.sum(tc * tc)) * 600.0 for i in range(4)]
        if t_no in FX.DRIFT_ONE | FX.DRIFT_ALL:
            want = [0.2 if (t_no in FX.DRIFT_ALL or i == 1) else 0.0 for i in range(4)]
            assert all(abs(a - b) < 1e-9 for a, b in zip(fc, want)), (t_no, fc)
        out[lab] = {"ambient_change_K": tm(amb[w], t[w]) - tm(amb[wb], t[wb]), "fitted_change_K": fc}
    return out


def check_run(C, fx, out_l, res_json, kind):
    truth = json.load(open(os.path.join(fx, "truth.json")))
    T, planted = truth["tests"], truth["planted"]
    lap = json.load(open(os.path.join(out_l, "laptop.json")))["tests"]
    R = json.load(open(res_json))
    clean = lambda tr: tr["number"] not in set(planted["DRIFT_ONE"]) | set(planted["DRIFT_ALL"]) | set(planted["AMB_STEP"]) | set(planted["QUANT"])
    C.check("54 tests in the results", sum(1 for k in R if k.endswith("/number") and k.startswith("t/")) == 54)
    planted_ch = planted_changes(T) if kind in ("a", "b") else None
    for lab, tr in sorted(T.items(), key=lambda x: x[1]["number"]):
        P = "t/%s/" % lab
        n = tr["number"]
        C.check("%s number" % lab, R[P + "number"] == n)
        C.check("%s settled for the spread" % lab, R[P + "flag/settled_spread"] == tr["settled_spread"])
        got_r = R[P + "flag/settled_rises"]
        C.check("%s settled for the rises" % lab, got_r == tr["settled_rises"], "got %s, truth %s" % (got_r, tr["settled_rises"]))
        if planted_ch is not None:
            pc = planted_ch[lab]
            C.check("%s ambient change, signed (SPEC 11.20)" % lab, close(R[P + "ambient_change_K"], pc["ambient_change_K"], 1e-9, 1e-12),
                    "%r against %r" % (R[P + "ambient_change_K"], pc["ambient_change_K"]))
            for i in range(4):
                C.check("%s cell %d fitted change" % (lab, i + 1), close(R[P + "c/%d/fitted_change_K" % (i + 1)], pc["fitted_change_K"][i], 1e-9, 1e-9),
                        "%r against %r" % (R[P + "c/%d/fitted_change_K" % (i + 1)], pc["fitted_change_K"][i]))
        C.check("%s tolerance" % lab, close(R[P + "tol_K"], tr["tol_K"]), "%r %r" % (R[P + "tol_K"], tr["tol_K"]))
        if "S_mean_K" in tr:
            for key in ("S_mean_K", "S_max_K", "F_K"):
                C.check("%s %s" % (lab, key), close(R[P + key], tr[key]), "%r against %r" % (R[P + key], tr[key]))
            for i in range(4):
                for key in ("cycle_mean_rise_K", "discharge_mean_rise_K"):
                    C.check("%s cell %d %s" % (lab, i + 1, key), close(R[P + "c/%d/%s" % (i + 1, key)], tr[key][i]),
                            "%r against %r" % (R[P + "c/%d/%s" % (i + 1, key)], tr[key][i]))
        for i in range(4):
            C.check("%s cell %d zero" % (lab, i + 1), close(R[P + "c/%d/zero_A" % (i + 1)], tr["zero_A"][i]))
            if clean(tr):
                C.check("%s cell %d time constant" % (lab, i + 1), close(R[P + "c/%d/tau_s" % (i + 1)], tr["tau_s"][i]),
                        "%r against %r" % (R[P + "c/%d/tau_s" % (i + 1)], tr["tau_s"][i]))
                cell = lap[lab]["cells"][i]
                lg = cell == "Y1" or cell.startswith("P")
                want = R["meta/C_J_per_K"] / (tr["tau_s"][i] * R["meta/A_outer_m2"]) if lg else None
                C.check("%s cell %d loss coefficient" % (lab, i + 1), close(R[P + "c/%d/h_W_m2K" % (i + 1)], want))
        # currents
        got_u = R[P + "currents/usable"]
        C.check("%s currents usable" % lab, got_u == tr["currents_usable"], "got %s, truth %s" % (got_u, tr["currents_usable"]))
        C.check("%s flagged under the registered tolerance" % lab, R[P + "currents/flag_registered"] == tr["flag_registered"])
        C.check("%s flagged under the 1 %% tolerance" % lab, R[P + "currents/flag_1pct"] == tr["flag_1pct"])
        if "k" in tr:
            C.check("%s k" % lab, close(R[P + "currents/k"], tr["k"]), "%r against %r" % (R[P + "currents/k"], tr["k"]))
        usable = R[P + "currents/usable"]
        if usable and "share" in tr:
            for i in range(4):
                for key in ("share_registered", "share_1pct"):
                    C.check("%s cell %d %s" % (lab, i + 1, key), close(R[P + "c/%d/%s" % (i + 1, key)], tr["share"][i]),
                            "%r against %r" % (R[P + "c/%d/%s" % (i + 1, key)], tr["share"][i]))
        if usable and "heat_kJ" in tr:
            for i in range(4):
                C.check("%s cell %d Q0" % (lab, i + 1), close(R[P + "c/%d/Q0_Ah" % (i + 1)], tr["Q0_Ah"][i]),
                        "%r against %r" % (R[P + "c/%d/Q0_Ah" % (i + 1)], tr["Q0_Ah"][i]))
                C.check("%s cell %d heat" % (lab, i + 1), close(R[P + "c/%d/heat_kJ" % (i + 1)], tr["heat_kJ"][i]),
                        "%r against %r" % (R[P + "c/%d/heat_kJ" % (i + 1)], tr["heat_kJ"][i]))
        # how unusable and flagged tests are handled (SPEC 4.5, 4.6, 5)
        if not usable:
            C.check("%s unusable: no shares, heats or settling" % lab,
                    all(R[P + "c/%d/%s" % (i + 1, k)] is None for i in range(4)
                        for k in ("share_registered", "share_1pct", "throughput_Ah", "heat_kJ", "settle_s"))
                    and R[P + "currents/share_spread_registered"] is None and R[P + "largest_heat"] is None)
            C.check("%s unusable: stays in the temperature results" % lab, R[P + "S_mean_K"] is not None and R[P + "F_K"] is not None)
        elif R[P + "currents/flag_registered"]:
            C.check("%s flagged: no heats" % lab, all(R[P + "c/%d/heat_kJ" % (i + 1)] is None for i in range(4))
                    and R[P + "largest_heat"] is None)
            sc = lap[lab]["currents"]["share_scaled"]
            C.check("%s flagged: shares from the currents scaled to close" % lab,
                    all(close(R[P + "c/%d/share_registered" % (i + 1)], sc[i], 1e-12) for i in range(4)))
        elif R[P + "currents/flag_1pct"]:
            sc, ms = lap[lab]["currents"]["share_scaled"], lap[lab]["currents"]["share_measured"]
            C.check("%s flagged under 1 %% only: registered shares measured, 1 %% shares scaled, heats kept" % lab,
                    all(close(R[P + "c/%d/share_registered" % (i + 1)], ms[i], 1e-12) and
                        close(R[P + "c/%d/share_1pct" % (i + 1)], sc[i], 1e-12) for i in range(4))
                    and all(R[P + "c/%d/heat_kJ" % (i + 1)] is not None for i in range(4)))
    # the truth's own sets: every planted fault in the tests it names
    C.check("planted sets: rises flagged exactly in DRIFT_ONE, DRIFT_ALL, AMB_STEP",
            sorted(tr["number"] for tr in T.values() if not R["t/%s/flag/settled_rises" % tr["label"]]) ==
            sorted(set(planted["DRIFT_ONE"]) | set(planted["DRIFT_ALL"]) | set(planted["AMB_STEP"])))
    C.check("planted sets: unusable exactly in CLIPPED",
            sorted(tr["number"] for tr in T.values() if not R["t/%s/currents/usable" % tr["label"]]) == sorted(planted["CLIPPED"]))
    check_spec11(C, R, T)
    # sets of the scorecard
    usable_tests = [lab for lab in T if R["t/%s/currents/usable" % lab]]
    heat_tests = [lab for lab in usable_tests if not R["t/%s/currents/flag_registered" % lab]]
    C.check("P8 counts over the tests with usable currents", R["P/8/a/of"] == len(usable_tests), "%r %r" % (R["P/8/a/of"], len(usable_tests)))
    C.check("P5 counts over the tests with heats", R["P/5/a/of"] == len(heat_tests), "%r %r" % (R["P/5/a/of"], len(heat_tests)))
    C.check("whose heat: over the tests with heats", R["A/whose_heat/tests"] == len(heat_tests))
    C.check("P7 counts over 19 tests (18 with test 32 unaged)", R["P/7/a/of"] == 19 and R["Pbeside/test32_unaged/7/a/of"] == 18)
    C.check("the factorial's residual df is 28 for all 54", R["A/effect/S_mean/test32_aged/all/T40_10/df"] == 28
            and R["A/effect/S_mean/test32_unaged/all/T40_10/df"] == 28)
    C.check("Part C recorded as quick", R["meta/quick"] is True)
    # the raw check (archive b)
    if planted.get("raw"):
        for lab in T:
            rc = lap[lab]["raw_check"]
            good = rc["status"] == "ok" and all(rc["rms"]["%d/%d/line/plus" % (i, i)] < 1e-9 for i in (1, 2, 3, 4))
            C.check("%s raw check: the line on the output returns the file's currents" % lab, good, rc["status"])
    else:
        C.check("no raw files recorded", all(lap[lab]["raw_check"]["status"] == "no raw file" for lab in T))
    return truth


def check_spec11(C, R, T):
    """The results-file readings settled in SPEC 11.2, 11.14, 11.24, 11.25 and 11.26."""
    st7 = json.load(open(os.path.join(ROOT, "results", "stage7_partB.json")))["registered"]["dT_cell_K"]
    C.check("11.26: B/stage7_dT_K as Stage 7 recorded it", R.get("B/stage7_dT_K") == st7, repr(R.get("B/stage7_dT_K")))
    C.check("11.2: C as stored, 54.65464 J/K", R["meta/C_J_per_K"] == 54.65464)
    # 11.25: P1's clauses in the settled variant carry their values; a verdict only where the test is settled
    for T_ in (10, 25, 40):
        lab = "M1_NMC_Unaged_R0_T%d" % T_
        v, vd = R["Pbeside/settled/1/a_T%d/value" % T_], R["Pbeside/settled/1/a_T%d/verdict" % T_]
        st = R["t/%s/flag/settled_spread" % lab]
        C.check("11.25: Pbeside/settled/1/a_T%d value written" % T_, v == R["t/%s/S_mean_K" % lab])
        C.check("11.25: Pbeside/settled/1/a_T%d verdict null exactly where unsettled" % T_, (vd is None) == (not st))
    for part, lab, key in (("b", "M1_NMC_Unaged_R0_T10", "S_mean_K"), ("c", "M1_NMC_Unaged_R0_T25", "S_max_K")):
        C.check("11.25: Pbeside/settled/1/%s value written" % part, R["Pbeside/settled/1/%s/value" % part] == R["t/%s/%s" % (lab, key)])
    # 11.24: the median of six, a null ordered last, null if the third or fourth is null; modules = 2 pairs
    for T_ in (10, 25, 40):
        j = 12 if T_ == 10 else 5
        for rr in (0, 1, 3):
            six = [l for l in T if l.endswith("_R%d_T%d" % (rr, T_))]
            C.check("11.24: six tests at %d C, %d mOhm" % (T_, rr), len(six) == 6)
            for k in ("share_analytic", "median_gap_diff_points", "pairs_needed"):
                vals = [R["t/%s/partC/%d/%s" % (l, j, k)] for l in six]
                nums = sorted(v for v in vals if v is not None)
                order = nums + [None] * (6 - len(nums))
                want = None if order[2] is None or order[3] is None else (order[2] + order[3]) / 2.0
                got = R.get("C/median6/T%d_R%d/%s" % (T_, rr, k), "missing")
                C.check("11.24: C/median6/T%d_R%d/%s" % (T_, rr, k), got != "missing" and close(got, want, 1e-12, 0.0),
                        "%r against %r" % (got, want))
    bad = [k for k in R if k.endswith("/pairs_needed") and k.startswith("t/")
           and R.get(k[:-len("pairs_needed")] + "modules_needed", "missing") != (None if R[k] is None else 2 * R[k])]
    C.check("11.24: modules_needed = 2 pairs_needed for every band lever", not bad, str(bad[:3]))
    # 11.14: the beside ratios are written for every test with heats where any cell's fits disagree, and only there
    n_b = 0
    for lab in T:
        P = "t/%s/" % lab
        if lab.split("_")[1] != "NMC" or (P + "partB/ratio1") not in R:
            continue
        dis = any(R[P + "c/%d/fits_disagree" % i] is True for i in (1, 2, 3, 4))
        n_b += dis
        C.check("11.14: %s beside ratios written where a cell's fits disagree" % lab,
                all(((P + "partB/%s" % k) in R) == dis for k in ("ratio1_free", "ratio2_free", "ratio1_600", "ratio2_600")))
    return n_b


def check_units(C, L):
    """SPEC 11.22 on a made-up table, which the fixture cannot test (its clipped channel is also flat): a channel that
    sits at the table's largest value on 6 % of the discharge's rows and at its smallest on another 6 % is saturated
    (12 % counted together), though neither alone reaches a tenth, and it is not flat."""
    n_step = 200
    t = np.arange(8 * n_step, dtype=float) * 5.0
    st = {k: slice((k - 1) * n_step, k * n_step) for k in range(1, 9)}
    d = st[5]
    ph = np.arange(n_step, dtype=float)
    col = {"CurrentA": np.zeros(t.size)}
    col["CurrentA"][d] = -10.0
    for i in (1, 2, 4):
        F = np.zeros(t.size)
        F[d] = -(10.0 / 3.0) * (1.0 + 0.05 * np.sin(2 * math.pi * ph / 37.0)) * (1.0 + 0.001 * i)
        col["CurrentA_Cell_%d" % i] = F
    F3 = np.full(t.size, -2.5)
    F3[d] = -2.5 + 0.9 * np.sin(2 * math.pi * (ph + 0.5) / 53.0)
    F3[d.start + np.arange(0, 12)] = -1.5          # the table's largest value, 6 % of the discharge's rows
    F3[d.start + np.arange(100, 112)] = -3.5       # its smallest, another 6 %
    col["CurrentA_Cell_3"] = F3
    cal = {s_: {"rms_A": 0.01, "slope_A_per_V": 1.0, "intercept_A": 0.0, "ratio_slope_A": 1.0, "ratio_intercept_A": 0.0}
           for s_ in range(1, 9)}
    cu = L.currents(t, col, st, 1, cal)
    C.check("11.22: rows at the largest and at the smallest value counted together (12 %) make the channel saturated",
            cu["saturated"] == [False, False, True, False] and cu["flat"] == [False] * 4 and cu["usable"] is False,
            "saturated %s flat %s" % (cu["saturated"], cu["flat"]))


def check_factorial(C, truth):
    """D120 on the planted S_target, test 32 read as unaged: the planted effects exactly."""
    sys.path.insert(0, HERE)
    import ind8
    T = truth["tests"]
    lap_like = []
    for lab, tr in T.items():
        parts = lab.split("_")
        lv = {"T": int(parts[4][1:]), "R": int(parts[3][1:]), "chem": parts[1], "age": parts[2]}
        lap_like.append((lv, tr["S_target"]))
    eff = ind8.factorial(lap_like)
    want = truth["planted"]["S_target_effects"]
    for k, v in want.items():
        kk = "aged_unaged" if k == "aged_unaged_by_label" else k
        C.check("factorial on S_target, test 32 unaged: %s" % kk, abs(eff[kk]["estimate"] - v) < 1e-9,
                "%r against %r" % (eff[kk]["estimate"], v))
    C.check("factorial: df 28", eff["T40_10"]["df"] == 28)


def run_all(args):
    os.makedirs(args.work, exist_ok=True)
    times = {}
    kinds = ["a"] + (["v"] if args.variant else []) + ([] if args.skip_raw else ["b"])
    total_fail = 0
    truth_a = None
    for kind in kinds:
        fx = os.path.join(args.work, "fx_" + kind)
        shutil.rmtree(fx, ignore_errors=True)
        tb = build(kind, fx)
        out_l = os.path.join(args.work, "lap_" + kind)
        shutil.rmtree(out_l, ignore_errors=True)
        res = os.path.join(args.work, "res_%s.json" % kind)
        rr = run_parts(fx, out_l, res)
        times[kind] = {"build_s": round(tb, 1), "laptop_s": round(rr.get("t_laptop", 0), 1), "workspace_quick_s": round(rr.get("t_work", 0), 1)}
        print("archive %s: built in %.1f s, laptop part %.1f s, workspace part (--quick) %.1f s"
              % (kind, tb, rr.get("t_laptop", 0), rr.get("t_work", 0)))
        C = Checker(kind)
        if rr["laptop_rc"] != 0 or rr.get("work_rc") != 0:
            C.check("both parts run", False, json.dumps(rr)[-800:])
        else:
            truth = check_run(C, fx, out_l, res, kind)
            if kind == "a":
                truth_a = truth
        C.summary()
        total_fail += C.n_fail
    C = Checker("factorial")
    check_factorial(C, truth_a)
    C.summary()
    total_fail += C.n_fail
    # the manifest check stops with exit code 3
    C = Checker("manifest")
    fx = os.path.join(args.work, "fx_a")
    bad = os.path.join(args.work, "bad_manifest.csv")
    lines = open(os.path.join(fx, "manifest_files.csv")).read().splitlines()
    lines[5] = lines[5][:-1] + ("0" if lines[5][-1] != "0" else "1")
    open(bad, "w").write("\n".join(lines) + "\n")
    r = subprocess.run([sys.executable, "-I", LAPTOP, "--archive", os.path.join(fx, "archive.zip"), "--manifest", bad,
                        "--out", os.path.join(args.work, "lap_bad")], capture_output=True, text=True)
    C.check("an entry whose SHA-256 differs stops with exit code 3 and a STOP: line", r.returncode == 3 and
            r.stdout.startswith("STOP:"), r.stdout[-200:])
    lines = open(os.path.join(fx, "manifest_files.csv")).read().splitlines()
    lines[0] = lines[0].replace("bytes=", "bytes=1")
    open(bad, "w").write("\n".join(lines) + "\n")
    r = subprocess.run([sys.executable, "-I", LAPTOP, "--archive", os.path.join(fx, "archive.zip"), "--manifest", bad,
                        "--out", os.path.join(args.work, "lap_bad")], capture_output=True, text=True)
    C.check("an archive whose size differs stops with exit code 3 and a STOP: line", r.returncode == 3 and
            r.stdout.startswith("STOP:"), r.stdout[-200:])
    C.check("nothing written on a stop", not os.path.exists(os.path.join(args.work, "lap_bad", "laptop.json")))
    C.summary()
    total_fail += C.n_fail
    # an uncompressed subsystem reads the same as a compressed one
    C = Checker("mat")
    FX = fixture_module()
    sys.path.insert(0, HERE)
    import ind8_laptop as L
    rows = FX.table5()
    r0 = rows[6]
    P = FX.planted(r0, np.random.default_rng([20261217, int(r0["test_no"])]))
    S = FX.series(r0, P)
    comp = FX.processed_mat(S)
    orig_mf = FX.SY.mat_file
    FX.SY.mat_file = lambda els, sub=None, compress=True: orig_mf(els, sub, compress=False)
    try:
        plain_b = FX.processed_mat(S)
    finally:
        FX.SY.mat_file = orig_mf
    c1, c2 = L.read_table_columns(comp), L.read_table_columns(plain_b)
    C.check("the subsystem read the same compressed and uncompressed",
            all(np.array_equal(c1[k], c2[k]) for k in L.COLUMNS) and c1["Test_Times"].size == S["t"].size)
    C.check("whole-number columns stored as uint8 and uint16 read as numbers",
            np.array_equal(c1["Step_Index"], S["k"].astype(float)) and np.all(c1["Cycle_Index"] == 1.0))
    C.summary()
    total_fail += C.n_fail
    C = Checker("units")
    check_units(C, L)
    C.summary()
    total_fail += C.n_fail
    with open(os.path.join(args.work, "times.json"), "w") as f:
        json.dump(times, f, indent=1)
    return total_fail


# ================================================================================================ planted faults
FAULTS = [
    ("mean not weighted by time",
     "    return trapz(y, t) / (t[-1] - t[0])\n",
     "    return float(np.mean(y))\n"),
    ("the current's sign not flipped",
     "    I = -F\n",
     "    I = F\n"),
    ("the cooling window started at 600 s instead of 1,200 s",
     '(("reg", 1200.0, False),',
     '(("reg", 600.0, False),'),
    ("the rails' currents summed from cell 1 (J_k = I_1 + ... + I_k)",
     "    J = np.cumsum(I[:, ::-1], axis=1)[:, ::-1]       # J_k = I_k + ... + I_4\n",
     "    J = np.cumsum(I, axis=1)\n"),
    ("the ambient change written unsigned (SPEC 11.20)",
     "    amb_change = tmean(Ta[w], t[w]) - tmean(Ta[wb], t[wb], \"the ten minutes before\")\n",
     "    amb_change = abs(tmean(Ta[w], t[w]) - tmean(Ta[wb], t[wb], \"the ten minutes before\"))\n"),
    ("saturated counted at the channel's largest value only (SPEC 11.22)",
     "        n_at = int(np.sum((F[d5, i] == hi) | (F[d5, i] == lo)))\n",
     "        n_at = int(np.sum(F[d5, i] == hi))\n"),
]


def run_faults(args):
    """Each fault planted alone in a copy of ind8_laptop.py; both parts run on archive a (workspace --quick
    --no-partb), the fixture checks and the unit checks applied. A fault is caught when some check fails that does
    not fail on the same run of the unchanged code (the baseline)."""
    import contextlib
    import importlib.util
    import io
    fx = os.path.join(args.work, "fx_a")
    if not os.path.exists(os.path.join(fx, "archive.zip")):
        build("a", fx)
    report = []
    baseline = None
    for name, old, new in [("none (baseline: the code unchanged)", None, None)] + FAULTS:
        d = os.path.join(args.work, "fault")
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        src = open(LAPTOP).read()
        if old is not None:
            if src.count(old) != 1:
                raise SystemExit("fault %r: the text to replace is not found once" % name)
            src = src.replace(old, new)
        script = os.path.join(d, "ind8_laptop.py")
        open(script, "w").write(src)
        for root, dirs, _ in os.walk(HERE):
            for x in dirs:
                if x == "__pycache__":
                    shutil.rmtree(os.path.join(root, x), ignore_errors=True)
        out_l = os.path.join(args.work, "lap_fault")
        shutil.rmtree(out_l, ignore_errors=True)
        res = os.path.join(args.work, "res_fault.json")
        rr = run_parts(fx, out_l, res, laptop_script=script, quick=True, partb=False)
        C = Checker("fault: " + name)
        print("planted fault: %s" % name)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            if rr["laptop_rc"] != 0 or rr.get("work_rc") != 0:
                C.check("both parts run", False, json.dumps(rr)[-400:])
            else:
                check_run(C, fx, out_l, res, "a")
            spec = importlib.util.spec_from_file_location("ind8_laptop_fault_copy", script)
            Lf = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(Lf)
            check_units(C, Lf)
        lines = [l for l in buf.getvalue().splitlines() if "FAIL" in l]
        for l in lines[:5]:
            print(l)
        if len(lines) > 5:
            print("  ... and %d more failing checks" % (len(lines) - 5))
        C.summary()
        if old is None:
            baseline = set(C.fails)
        else:
            new_fails = [f for f in C.fails if f not in baseline]
            print("  caught: %s (%d checks fail that the baseline passes)" % ("yes" if new_fails else "NO", len(new_fails)))
            report.append({"fault": name, "failed_checks": C.n_fail, "new_failures": len(new_fails),
                           "caught": bool(new_fails), "first_failures": new_fails[:5]})
        shutil.rmtree(d, ignore_errors=True)
    for root, dirs, _ in os.walk(HERE):
        for x in dirs:
            if x == "__pycache__":
                shutil.rmtree(os.path.join(root, x), ignore_errors=True)
    with open(os.path.join(args.work, "faults.json"), "w") as f:
        json.dump({"baseline_failures": sorted(baseline), "faults": report}, f, indent=1)
    return report, baseline


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/ind8test")
    ap.add_argument("--skip-raw", action="store_true")
    ap.add_argument("--faults", action="store_true")
    ap.add_argument("--variant", action="store_true")
    args = ap.parse_args()
    fails = run_all(args)
    if args.faults:
        rep, baseline = run_faults(args)
        print("baseline (unchanged code, same run as the faults): %d checks fail" % len(baseline))
        print("faults caught: %d of %d" % (sum(1 for r in rep if r["caught"]), len(rep)))
        fails += len(baseline) + sum(1 for r in rep if not r["caught"])
    print("ALL CHECKS PASSED" if fails == 0 else "%d CHECKS FAILED" % fails)
    sys.exit(0 if fails == 0 else 1)


if __name__ == "__main__":
    main()
