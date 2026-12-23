#!/usr/bin/env python3
"""Stage 9, the independent recomputation: its tests. No file of the dataset is read or needed.

  python -I ind9_test.py [--work DIR] [--workers N]

1. laptop    every number of the laptop part on the made-up archive of tests/stage8_fixture.py, against closed forms
             and integrals of what the fixture planted (computed here, with numpy's trapezoid, from the planted rises
             and currents and not from the files).
2. stops     a changed byte of the archive, a wrong hash of one entry, an entry missing from the manifest, each with
             exit code 3, a line "STOP:" and nothing written; the workspace part's stop of SPEC 2.7.
3. arithmetic   sections 3 to 5 on hand-worked and closed-form cases, and against the numbers DECISIONS.md D153, D155
             and D156 print from Stage 8's committed tables (no power of a registered module is simulated).
4. scorecard    section 6 on made-up records whose verdicts are known, at the edges of the rules.
5. quick     one --quick run on the made-up archive's output: SPEC 7's keys, and the counts taken again from the rises.
6. faults    faults planted one at a time in copies of the two codes, held in memory; each must fail a check of 1, 3
             or 4 that the unchanged code passes.
"""
import argparse
import csv
import json
import math
import os
import pickle
import shutil
import subprocess
import sys
import tempfile
import time
import types

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [HERE, os.path.join(ROOT, "tests")]

import ind9_laptop as L9
import ind9 as W9
import numpy as np
from scipy import integrate, optimize, stats

import stage8_fixture as FX

TABLE5 = os.path.join(ROOT, "inputs", "piombo2024", "table5_test_matrix.csv")
CAL = os.path.join(ROOT, "results", "stage8_a0_ambient_calibration", "calibration.csv")
STAGE8 = os.path.join(ROOT, "results", "stage8_laptop", "main")


class Tally:
    def __init__(self):
        self.n, self.bad = 0, []

    def ok(self, cond, what):
        self.n += 1
        if not cond:
            self.bad.append(what)

    def near(self, a, b, what, rel=1e-9, abs_=1e-12):
        good = (a is None) == (b is None) and (a is None or abs(a - b) <= max(rel * abs(b), abs_))
        self.ok(good, "%s: %r against %r" % (what, a, b))


# ================================================================================================ 1. the laptop part
def planted():
    """What the definitions must give for every test, from the planted series."""
    cal = FX.calibration()
    out = {}
    for r in FX.table5():
        t_no = int(r["test_no"])
        P = FX.planted(r, np.random.default_rng([20261217, t_no]))
        S = FX.series(r, P)
        out[FX.label_of(r)] = (r, P, S, truth(t_no, P, S), cal)
    return out


def mean(x, t):
    return float(np.trapezoid(x, t) / (t[-1] - t[0]))


def truth(t_no, P, S):
    t, k = S["t"], S["k"]
    clean = t_no not in FX.DRIFT_ONE | FX.DRIFT_ALL | FX.AMB_STEP | FX.QUANT
    last = (k == 1) & (t >= t[k == 1][-1] - 600.0)
    diff = S["temps"] - S["amb"][:, None]                                     # what each file's reading less the ambient is
    rest = np.array([mean(S["temps"][last, i], t[last]) for i in range(4)])
    corr = rest - mean(S["amb"][last], t[last])
    spans = {"cycle": [(2, 8)], "discharge": [(5, 5)], "charge_after": [(7, 8)], "charges": [(2, 3), (7, 8)],
             "loaded": [(2, 3), (5, 5), (7, 8)], "repeated": [(5, 8)]}
    secs = {"cycle": 21905.0, "discharge": 4400.0, "charge_after": 7501.0, "charges": 13002.0, "loaded": 17402.0,
            "repeated": 14602.0, "throughput_own": 21905.0, "throughput_module": 21905.0}
    out = {"length": secs, "rest": rest, "settled": t_no not in FX.DRIFT_ONE | FX.DRIFT_ALL | FX.AMB_STEP,
           "usable": t_no not in FX.CLIPPED, "flag": t_no in FX.FLAG_BOTH, "clean": clean, "W": {}}
    for w, runs in spans.items():
        unc = []
        for i in range(4):
            num = den = 0.0
            for a, b in runs:
                m = (k >= a) & (k <= b)
                num += float(np.trapezoid(diff[m, i], t[m]))
                den += float(t[m][-1] - t[m][0])
            unc.append(num / den)
        out["W"][w] = {"unc": unc, "cor": [u - c for u, c in zip(unc, corr)]}
    if clean:                                            # closed forms: straight lines and constants
        a, b, g = P["a"], P["b"], P["g"]
        out["closed"] = {"discharge": a / 2, "charge_after": g, "charges": (b / 2 * 5501 + g * 7501) / 13002,
                         "loaded": (b / 2 * 5501 + a / 2 * 4400 + g * 7501) / 17402}
        out["off"] = P["off"]
        f6 = (k == 6) & (t >= t[k == 6][-1] - 600.0)
        out["F"] = mean(np.ptp(S["theta"][f6], axis=1), t[f6])
    cyc = k >= 2
    tc = t[cyc]
    for w in ("throughput_own", "throughput_module"):
        rows = {"unc": [], "cor": [], "eff": [], "rest": []}
        for i in range(4):
            if w == "throughput_module":
                q = np.abs(S["Im"])
            elif t_no in FX.FLAG_BOTH or t_no in FX.FLAG_1PCT:
                q = np.abs(S["file_I"][:, i] - mean(S["file_I"][last, i], t[last]))
            else:
                q = np.abs(S["Itrue"][:, i])             # the planted current itself: the gain falls out, the zero is off
            whole = np.trapezoid(q[cyc], tc)
            u = float(np.trapezoid(q[cyc] * diff[cyc, i], tc) / whole)
            rows["unc"].append(u)
            rows["cor"].append(u - corr[i])
            rows["eff"].append(float(whole ** 2 / np.trapezoid(q[cyc] ** 2, tc)))
            rows["rest"].append(float(sum(np.trapezoid(q[k == s], t[k == s]) for s in (4, 6)) / whole))
        out["W"][w] = rows
    return out


def columns(S):
    c = {"Test_Times": S["t"], "Step_Times": S["p"], "Step_Index": S["k"].astype(float), "VoltageV": S["V"],
         "Cycle_Index": np.ones(S["t"].size), "CurrentA": -S["Im"], "Ambient_TemperatureC": S["amb"]}
    for i in range(4):
        c["TemperatureC_Cell_%d" % (i + 1)] = S["temps"][:, i]
        c["CurrentA_Cell_%d" % (i + 1)] = S["file_I"][:, i]
    return c


def compare(T, lab, got, tr):
    """got: test_numbers' form."""
    T.ok(got["settled_rises"] == tr["settled"], lab + " settled")
    T.ok(got["usable"] == tr["usable"], lab + " usable")
    T.ok(got["flag_registered"] == tr["flag"], lab + " flag")
    if "F" in tr:
        T.near(got["F_K"], tr["F"], lab + " F")
    for i in range(4):
        T.near(got["rest_C"][i], tr["rest"][i], "%s rest %d" % (lab, i + 1), abs_=1e-10)
        if tr["clean"]:
            T.near(got["scatter_K"][i], 0.0, "%s scatter %d" % (lab, i + 1), abs_=1e-9)
    for w, x in tr["W"].items():
        T.near(got["length_s"][w], tr["length"][w], "%s %s length" % (lab, w))
        for i in range(4):
            g, name = got["windows"][w][i], "%s %s cell %d " % (lab, w, i + 1)
            if w == "throughput_own" and not tr["usable"]:
                T.ok(all(v is None for v in g.values()), name + "null")
                continue
            for c in ("cor", "unc"):
                T.near(g[c], x[c][i], name + c, abs_=1e-10)
            if w in tr.get("closed", {}):
                T.near(g["cor"], float(tr["closed"][w][i]), name + "closed form", abs_=1e-10)
            if tr["clean"]:
                T.near(g["unc"] - g["cor"], float(tr["off"][i]), name + "correction", abs_=1e-10)
            if w.startswith("throughput"):
                T.near(g["effective_s"], x["eff"][i], name + "effective")
                T.near(g["rest_part"], x["rest"][i], name + "rest part", rel=1e-7)
            else:
                T.near(g["effective_s"], tr["length"][w], name + "effective")


def laptop_checks(L, plan, labels):
    """The laptop part's functions on the planted columns, without the archive (also for the faults)."""
    T = Tally()
    cal = L.I8.load_cal(CAL)
    for lab in labels:
        r, _, S, tr, _ = plan[lab]
        compare(T, lab, L.test_numbers(columns(S), int(r["module_no"]), cal), tr)
    return T


def from_csv(folder):
    """The laptop's three tables, back in test_numbers' form."""
    def rd(n):
        with open(os.path.join(folder, n), newline="") as f:
            return list(csv.DictReader(f))
    val = lambda x: None if x == "" else x == "True" if x in ("True", "False") else float(x)
    out = {}
    for r in rd("ind9_tests.csv"):
        out[r["label"]] = {k: val(r[k]) for k in ("F_K", "settled_rises", "usable", "flag_registered")}
        out[r["label"]].update(length_s={w: val(r["length_s_" + w]) for w in L9.WINDOWS}, rest_C=[], scatter_K=[],
                               windows={w: [] for w in L9.WINDOWS})
    for r in rd("ind9_cells.csv"):
        out[r["label"]]["rest_C"].append(val(r["rest_C"]))
        out[r["label"]]["scatter_K"].append(val(r["scatter_K"]))
    for r in rd("ind9_windows.csv"):
        out[r["label"]]["windows"][r["window"]].append({
            "cor": val(r["mean_corrected_K"]), "unc": val(r["mean_uncorrected_K"]),
            "effective_s": val(r["effective_s"]), "rest_part": val(r["rest_part"])})
    return out


# ================================================================================================ 2. the stops
def call(script, *args):
    p = subprocess.run([sys.executable, "-I", script] + [str(a) for a in args], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def laptop_args(fx, out, archive=None, manifest=None):
    return ["--archive", archive or os.path.join(fx, "archive.zip"), "--manifest",
            manifest or os.path.join(fx, "manifest_files.csv"), "--table5", TABLE5, "--calibration", CAL, "--out", out]


def stops(work, fx, lap):
    T = Tally()
    me = os.path.join(HERE, "ind9_laptop.py")
    lines = open(os.path.join(fx, "manifest_files.csv"), newline="").read().split("\r\n")
    head, body = lines[0], lines[1:]
    if "\n" in head:                                     # the first line ends with a bare newline
        first, rest = head.split("\n", 1)
        lines = [first, rest] + body
    k = [i for i, x in enumerate(lines) if "/Processed_data/" in x][30]
    blob = bytearray(open(os.path.join(fx, "archive.zip"), "rb").read())
    blob[len(blob) // 2] ^= 1
    arch = os.path.join(work, "changed.zip")
    open(arch, "wb").write(blob)
    wrong = lines[k][:-1] + ("0" if lines[k][-1] != "0" else "1")
    cases = {"changed archive": (arch, None), "wrong hash": (None, lines[:k] + [wrong] + lines[k + 1:]),
             "missing entry": (None, lines[:k] + lines[k + 1:])}
    for name, (a, ls) in cases.items():
        m = None
        if ls:
            m = os.path.join(work, "manifest_%s.csv" % name.replace(" ", "_"))
            open(m, "w", newline="").write("\n".join(ls))
        out = os.path.join(work, "stop_" + name.replace(" ", "_"))
        code, text = call(me, *laptop_args(fx, out, a, m))
        T.ok(code == 3, "%s: exit code %d" % (name, code))
        T.ok(text.startswith("STOP:"), "%s: %r" % (name, text[:80]))
        T.ok(not os.path.exists(out), name + ": something was written")
    res = os.path.join(work, "stop.json")
    code, text = call(os.path.join(HERE, "ind9.py"), "--laptop", lap, "--out", res, "--quick")
    T.ok(code == 3 and text.startswith("STOP:") and not os.path.exists(res), "SPEC 2.7's stop: %d %r" % (code, text[:80]))
    return T


# ================================================================================================ 3. the arithmetic
def tail_quad(N, nc):
    """The two-sided power by quadrature over the chi-square, apart from scipy's noncentral t."""
    df = 3 * N - 1
    tc = stats.t.ppf(0.975, df)
    f = lambda q: (stats.norm.sf(tc * math.sqrt(stats.chi2.ppf(q, df) / df) - nc)
                   + stats.norm.cdf(-tc * math.sqrt(stats.chi2.ppf(q, df) / df) - nc))
    return integrate.quad(f, 0.0, 1.0, epsabs=1e-11, epsrel=1e-11, limit=400)[0]


def arithmetic(W, heavy):
    T = Tally()
    # SPEC 3: x = 0, 0, 0, 4: offsets -1, -1, -1, 3, v = 3; F / d2 = 1/2, s = 0.3, T = 600 s: u^2 = 0.25 + 0.09 x 0.2
    q = math.sqrt(7.814727903251179 / 4)
    z = W.resolution([0.0, 0.0, 0.0, 4.0], 0.5 * 2.0587507460, [0.3] * 4, [600.0] * 4)
    u = math.sqrt(0.268)
    for k, x in (("v_T_K2", 3.0), ("sd_K", math.sqrt(3)), ("u_K", u), ("v_lo_K2", (math.sqrt(3) - q * u) ** 2),
                 ("v_hi_K2", (math.sqrt(3) + q * u) ** 2), ("v_less_noise_K2", 3 - 0.75 * 0.268)):
        T.near(z[k], x, "resolution " + k)
    T.ok(z["resolved"] is True and z["warmest"] == 4 and z["offset"] == [-1.0, -1.0, -1.0, 3.0], "resolution flags")
    z = W.resolution([0.0, 0.0, 0.0, 4.0], 0.5 * 2.0587507460, [0.3] * 4, [600.0] * 4, [1.0, 1.0, 1.0, 3.0])
    T.near(z["u_K"], math.sqrt(1.268), "resolution u uncorrected")
    z = W.resolution([0.1, 0.2, 0.2, 0.1], 0.0, [1.0, 0.0, 0.0, 2.0], [60.0, 1.0, 1.0, 120.0])
    T.near(z["u_K"], math.sqrt((1.1 + 4 * 0.6) / 4), "resolution unequal scatter")
    T.ok(z["warmest"] is None and z["resolved"] is False and z["v_lo_K2"] == 0.0 and z["v_less_noise_K2"] == 0.0,
         "a tie, not resolved, held at zero")
    T.ok(W.warmest([1.0, 1.0 + 2e-12, 0.0, 0.0]) == 2 and W.warmest([1.0, 1.0 + 5e-13, 0.0, 0.0]) is None, "warmest, tie")
    d2 = integrate.quad(lambda x: 1 - stats.norm.cdf(x) ** 4 - stats.norm.sf(x) ** 4, -9, 9, epsabs=1e-13)[0]
    T.near(W.D2, d2, "d2 as an integral", rel=2e-10)
    T.near(W.CHI2_95_3, float(stats.chi2.ppf(0.95, 3)), "chi-square")
    # SPEC 4.1, 4.2
    fl, lv = W.floor_table(), W.read_levers()
    for f, sd in (("point", 0.04454298465298393), ("lo", 0.030586131666029203), ("hi", 0.05627759149472365),
                  ("KIT", 0.10412996462328801)):
        T.near(fl[f]["sd_e"], sd, "sd_e " + f)
        T.near(math.exp(fl[f]["mu"] + fl[f]["sigma"] ** 2), sd, "the shape's mean square, " + f)
    T.ok(fl["lo"]["sigma"] == fl["point"]["sigma"] == fl["hi"]["sigma"], "sigma kept")
    T.near(W.share(10.0, 100 * 0.02 ** 2 / 2, 0.02), 0.5, "share of one half")
    T.ok(sorted(W.WARM) == [5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 32] and
         sorted(W.COLD) == [6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 29, 31, 33], "bands")
    T.ok(W.seed_of(2, "repeated", "unc", "KIT", 17, 3, None) == [20261222, 2, 5, 1, 3, 17, 3] and
         W.seed_of(1, "throughput_own", "cor", "lo", 1, 12, 4) == [20261222, 1, 6, 0, 1, 1, 12, 4], "seeds")
    # SPEC 4.3, 4.4 against plain loops over the same draws
    o, s, n = [0.3, -0.1, -0.4, 0.2], -3.0, 500
    v = sum(a * a for a in o) / 4
    r = W.gap_numbers(s, o, v, fl["hi"], [1, 2], n)
    p = W.pair_numbers(s, o, fl["hi"], [1, 2], n)
    Z, S = W.S7.draws([1, 2], n)
    mu, sg = math.log(fl["hi"]["sd_e"]) - fl["point"]["sigma"] ** 2, fl["point"]["sigma"]
    g0, g1, sq = [], [], []
    for a in range(n):
        e = [S[a, i] * math.exp(mu + sg * Z[a, i]) / math.sqrt(2) for i in range(4)]
        x = [e[i] + 0.03 * o[i] for i in range(4)]
        for y, g in ((e, g0), (x, g1)):
            life = [math.exp(b) for b in y]
            g.append((max(life) - min(life)) / (sum(life) / 4))
        sq.append(sum(b * b for b in x) / 4)
    sd = lambda x: math.sqrt(sum((b - sum(x) / len(x)) ** 2 for b in x) / (len(x) - 1))
    med = lambda x: sorted(x)[(len(x) - 1) // 2] / 2 + sorted(x)[len(x) // 2] / 2
    ms = sum(sq) / n
    d = [a - b for a, b in zip(g1, g0)]
    dm = sum(d) / n
    parts = [med(g1[b::50]) - med(g0[b::50]) for b in range(50)]
    for k, x in (("share_simulated", 9e-4 * v / ms), ("share_simulated_mcse", 9e-4 * v / ms / ms * sd(sq) / math.sqrt(n)),
                 ("median_gap_without", med(g0)), ("median_gap_with", med(g1)),
                 ("median_gap_diff_points", 100 * (med(g1) - med(g0))),
                 ("median_gap_diff_points_mcse", 100 * sd(parts) / math.sqrt(50))):
        T.near(r[k], x, "gap " + k)
    T.near(p["delta"], dm, "pairs delta")
    T.near(p["delta_mcse"], sd(d) / math.sqrt(n), "pairs delta_mcse")
    T.near(p["sd_pair"], math.sqrt(sd(g0) ** 2 + sd(g1) ** 2), "pairs sd_pair")
    if dm > 0:
        want = W.EX4.n_required(dm, math.sqrt(sd(g0) ** 2 + sd(g1) ** 2))
        T.ok(p["pairs_needed"] == want, "pairs needed")
        T.near(p["pairs_needed_mcse"], 2 * want * sd(d) / math.sqrt(n) / dm, "pairs_needed_mcse")
    none = W.pair_numbers(s, [0.0] * 4, fl["point"], [1, 2], 50)
    T.ok(none["pairs_needed"] is None and none["pairs_needed_mcse"] is None and none["delta"] == 0.0, "no offsets, no pairs")
    # SPEC 5.1: the power by quadrature; the first N that reaches 0.80; none without offsets
    for N, nc in ((1, 3.0), (6, 2.9), (113, 2.8)):
        vT = (nc * 0.04 / math.sqrt(2)) ** 2 / (4 * N) * 1e4
        T.near(W.power_within(N, -1.0, vT, 0.04), tail_quad(N, nc), "power at N = %d" % N, rel=1e-7)
    for vT in (50.0, 0.8, 0.02, 1e-4):
        N, pw = W.modules_within(1.3, vT, 0.0445)
        T.ok(pw >= 0.80 and (N == 1 or W.power_within(N - 1, 1.3, vT, 0.0445) < 0.80), "smallest N, v_T = %g" % vT)
    T.ok(W.modules_within(1.3, 0.0, 0.0445) == (None, None), "no N without offsets")
    # SPEC 5.2: the slope against least squares with a column for each module
    rng = np.random.default_rng(5)
    y, t = rng.normal(size=(2, 3, 4)), np.array([0.5, -0.2, 0.4, -0.7])
    b, tv = W.slope_tests(y + 7.0, t)
    X = np.column_stack([np.tile(t, 3)] + [np.repeat(np.eye(3)[m], 4) for m in range(3)])
    for k in range(2):
        beta, rss = np.linalg.lstsq(X, y[k].ravel() + 7.0, rcond=None)[:2]
        se = math.sqrt(rss[0] / (12 - 4) * np.linalg.inv(X.T @ X)[0, 0])
        T.near(float(b[k]), float(beta[0]), "slope")
        T.near(float(tv[k]), float(beta[0]) / se, "slope's t")
    # D156 (5): made-up evenly spaced offsets whose formula power is 0.80
    t = np.array([-1.5, -0.5, 0.5, 1.5])
    for N, said in ((2, 0.849), (6, 0.828), (50, 0.810)) if heavy else ():
        c = optimize.brentq(lambda c: W.power_within(N, 1.3, c * c * 1.25, W.SD_E_POINT) - 0.80, 1e-4, 1e3)
        got = W.simulated_power(N, 1.3, c * t, fl["point"], [77, N], 10_000)
        T.ok(abs(got - said) < 4.5 * math.sqrt(2) * 0.004, "power on made-up offsets, N = %d: %.4f, D156 %.3f" % (N, got, said))
    registered(T, W, fl, lv, heavy)
    return T


def registered(T, W, fl, lv, heavy):
    """D155 and D156 (6), printed from Stage 8's committed cells.csv and tests.csv: shares, counts, N and pairs."""
    with open(os.path.join(STAGE8, "tests.csv"), newline="") as f:
        tests = {r["label"]: r for r in csv.DictReader(f)}
    R = {}
    with open(os.path.join(STAGE8, "cells.csv"), newline="") as f:
        for r in csv.DictReader(f):
            R.setdefault(r["label"], []).append(r)
    z = {}
    for l, cs in R.items():
        x = {w: [float(c[k]) for c in cs] for w, k in (("cycle", "cycle_mean_rise_K"), ("discharge", "discharge_mean_rise_K"))}
        rest = [float(c["rest_C"]) for c in cs]
        F, s, T5 = float(tests[l]["F_K"]), [float(c["scatter_K"]) for c in cs], float(tests[l]["discharge_s"])
        z[l] = {"cycle": W.resolution(x["cycle"], F, s, [30000.0] * 4),      # its length only touches u's last digits
                "discharge": W.resolution(x["discharge"], F, s, [T5] * 4),
                "unc": W.resolution([a + b for a, b in zip(x["discharge"], rest)], F, s, [T5] * 4, rest)}
    pct = lambda l, w: 100 * W.share(lv[W.MEDIAN[int(tests[l]["T_C"])]], z[l][w]["v_T_K2"], W.SD_E_POINT)
    order = ["%s_NMC_Unaged_R%d_T%d" % (m, r, a) for a in (10, 25, 40) for m, r in (("M1", 0), ("M2", 1), ("M1", 3))]
    said = {"discharge": (2.53, 2.63, 28.72, 1.48, 0.31, 2.85, 0.59, 0.30, 0.53),
            "cycle": (0.47, 0.90, 1.73, 0.27, 0.011, 0.13, 0.079, 0.10, 0.064),
            "unc": (5.08, 1.09, 14.86, 2.28, 1.15, 1.54, 0.61, 0.68, 0.45)}
    for w, row in said.items():
        for l, x in zip(order, row):
            digits = 3 if x < 0.1 else 2
            T.ok(abs(pct(l, w) - x) <= 0.51 * 10 ** -digits, "D155 %s %s: %.4f against %g" % (l, w, pct(l, w), x))
    for w, res9, res54, above in (("cycle", 0, 3, 1), ("discharge", 6, 40, 11)):
        got = (sum(z[l][w]["resolved"] for l in order), sum(z[l][w]["resolved"] for l in z), sum(pct(l, w) >= 5 for l in z))
        T.ok(got == (res9, res54, above), "D155 counts, %s: %s" % (w, got))
    hot, cold = "M1_NMC_Unaged_R3_T10", "M2_NMC_Unaged_R1_T25"
    for l, w, N, pairs, se in ((hot, "cycle", 113, 22784, 286), (cold, "cycle", 17270, 574692947, 95559697),
                               (hot, "discharge", 6, 65, None), ("M2_NMC_Unaged_R1_T40", "discharge", 644, 687035, None)):
        j = W.MEDIAN[int(tests[l]["T_C"])]
        got, pw = W.modules_within(lv[j], z[l][w]["v_T_K2"], W.SD_E_POINT)
        T.ok(got == N, "D156 (6) N, %s %s: %s against %d" % (l, w, got, N))
        if N == 6:
            T.ok(round(pw, 3) == 0.834, "power at six modules: %.4f" % pw)
        if heavy:
            r = W.pair_numbers(lv[j], z[l][w]["offset"], fl["point"],
                               W.seed_of(2, w, "cor", "point", int(tests[l]["number"]), j, None), 1_000_000)
            T.ok(abs(r["pairs_needed"] - pairs) <= max(1, 1e-6 * pairs), "D156 (6) pairs, %s %s: %s" % (l, w, r["pairs_needed"]))
            if se:
                T.near(r["pairs_needed_mcse"], se, "D156 (6) pairs' error", rel=3e-3)


# ================================================================================================ 4. the scorecard
def made(W):
    """Made-up records of 54 tests on which every prediction holds."""
    with open(TABLE5, newline="") as f:
        t5 = [r for r in csv.DictReader(x for x in f if not x.startswith("#"))]
    R = {}
    v = {"cycle": 1.0, "discharge": 10.0, "charge_after": 1.0, "charges": 1.0, "loaded": 1.1, "repeated": 1.5,
         "throughput_own": 2.0, "throughput_module": 2.0}
    pack = {"cycle": 0.02, "discharge": 0.4, "charge_after": 0.02, "charges": 0.02, "loaded": 0.05, "repeated": 0.08,
            "throughput_own": 0.10, "throughput_module": 0.10}
    for r in t5:
        l, T = FX.label_of(r), int(r["temp_c"])
        med = W.MEDIAN[T]
        z = {}
        for w in W.WINDOWS:
            sh = {(f, j): 0.01 for f in W.FLOORS for j in (med, W.PACK)}
            sh["point", W.PACK] = pack[w]
            z[w] = {c: {"v_T_K2": v[w], "warmest": 2, "resolved": False, "share": dict(sh)} for c in W.CORR}
        R[l] = {"number": int(r["test_no"]), "temp_c": T, "settled": True, "W": z,
                "sim": {(w, c, "point", j): {"clause_share": True, "clause_gap": True, "clause_pairs": True}
                        for w in W.WINDOWS for c in W.CORR for j in (med, W.PACK)},
                "within": {(w, "cor", "point", med): {"N": 50, "power_simulated": 0.80, "modules_ratio": 50.0}
                           for w in W.WINDOWS}}
    hot = R["M1_NMC_Unaged_R3_T10"]
    for c in W.CORR:
        hot["W"]["discharge"][c]["share"]["point", 12] = 0.29
        hot["W"]["repeated"][c]["share"]["point", 12] = 0.04
        hot["W"]["repeated"][c]["share"]["lo", 12] = 0.07
        R["M1_NMC_Unaged_R0_T40"]["W"]["charges"][c]["share"]["point", 5] = 0.0001
        for l in ("M1_NMC_Unaged_R3_T10", "M1_NMC_Unaged_R0_T10"):
            for w in ("repeated", "throughput_own", "throughput_module"):
                R[l]["W"][w][c]["resolved"] = True
    return R


def scorecard(W):
    T = Tally()
    base = made(W)
    frozen = pickle.dumps(base)
    hot, r1t25 = "M1_NMC_Unaged_R3_T10", "M2_NMC_Unaged_R1_T25"
    others = [l for l in base if l not in W.NINE]

    def run(change=None, **kw):
        R = pickle.loads(frozen)
        if change:
            change(R)
        out = W.scorecard(R, **kw)
        if not kw:
            out.update(W.scorecard8(R))
        return out

    def want(name, key, verdict, change, **kw):
        out = run(change, **kw)
        got = out.get(key + "/verdict", "absent")
        T.ok(got is verdict, "%s: %s is %r" % (name, key, got))
        return out

    b = run()
    for n in range(1, 10):
        T.ok(b["%d/verdict" % n] is True, "the made-up records hold in P%d: %r" % (n, b["%d/verdict" % n]))
    T.ok(b["1/a_54/count"] == 54 and b["1/a_nine/of"] == 9 and b["2/a/value"] == 0.1 and b["3/a/value"] == 2.0, "values")

    def setv(ls, w, x):
        def f(R):
            for l in ls:
                R[l]["W"][w]["cor"]["v_T_K2"] = x
        return f

    def sets(l, w, f_, j, x):
        return lambda R: R[l]["W"][w]["cor"]["share"].__setitem__((f_, j), x)
    want("three of the nine at the cycle's value", "1/a", True, setv(W.NINE[:3], "loaded", 1.0))
    want("four of the nine at the cycle's value", "1/a", False, setv(W.NINE[:4], "loaded", 1.0))
    want("19 of the others out", "1/a_54", False, setv(others[:19], "loaded", 10.0))
    want("nine of the others out", "1/b", True, setv(others[:9], "repeated", 10.0))
    want("ten of the others out", "1/b", False, setv(others[:10], "repeated", 10.0))
    want("a median of 0.15 exactly", "2/a", False, setv(base, "charge_after", 1.5))
    want("a discharge without offsets", "2/a", None, setv([hot], "discharge", 0.0))

    def warm(k, x):
        def f(R):
            for l in list(R)[:k]:
                R[l]["W"]["discharge"]["cor"]["warmest"] = R[l]["W"]["charge_after"]["cor"]["warmest"] = 1
                R[l]["W"]["charge_after"]["cor"]["warmest"] = x
                R[l]["W"]["discharge"]["cor"]["warmest"] = x if x is None else 1
        return f
    want("27 of 54", "2/b", True, warm(27, 3))
    want("26 of 54", "2/b", False, warm(28, 3))
    want("ties count as no", "2/b", False, warm(28, None))
    want("a median at the lower end", "3/a", True, setv(base, "throughput_own", 1.3))
    want("a median at the upper end", "3/a", True, setv(base, "throughput_own", 3.5))
    want("a median above it", "3/a", False, setv(base, "throughput_own", 3.51))
    want("own no larger in three of the nine", "3/b", False, setv(W.NINE[:3], "throughput_own", 1.0))
    want("5 % in one module over the loaded part", "4/a", False, sets(r1t25, "loaded", "point", 5, 0.05))
    want("5 % in one module under own throughput", "4/a", True, sets(hot, "throughput_own", "point", 12, 0.06))
    want("the discharge does not count", "4/a", True, None)
    want("one clause of one module", "4/b", False,
         lambda R: R[hot]["sim"]["charges", "cor", "point", 12].__setitem__("clause_pairs", False))
    want("the pack lever's clause does not count", "4/b", True,
         lambda R: R[hot]["sim"]["charges", "cor", "point", 3].__setitem__("clause_pairs", False))

    def res(w, k):
        def f(R):
            for i, l in enumerate(W.NINE):
                R[l]["W"][w]["cor"]["resolved"] = i < k
        return f
    for w, lo, hi in (("charge_after", 0, 1), ("charges", 0, 1), ("loaded", 0, 2), ("repeated", 1, 4), ("throughput_own", 2, 5)):
        for k in range(8):
            want("%d resolved" % k, "5/" + w, lo <= k <= hi, res(w, k))
    want("six more over the discharge", "5", True, res("discharge", 9))
    want("no fall at the lower end", "6/a", False, sets(hot, "repeated", "lo", 12, 0.049))
    want("a fall in the loaded part", "6/a", False, sets(r1t25, "loaded", "lo", 5, 0.05))
    want("a fall at the upper end", "6/b", False, sets(r1t25, "cycle", "hi", 5, 0.05))
    want("KIT over the discharge does not count", "6/c", True, sets(hot, "discharge", "KIT", 12, 0.2))
    want("KIT over the cycle", "6/c", False, sets(hot, "cycle", "KIT", 12, 0.05))
    for w, c, lo, hi in (("loaded", "b", 0.025, 0.08), ("repeated", "c", 0.04, 0.14), ("throughput_own", "d", 0.05, 0.18)):
        for x, good in ((lo, True), (hi, True), (lo - 1e-9, False), (hi + 1e-9, False)):
            def f(R):
                for l in W.NINE:
                    R[l]["W"][w]["cor"]["share"]["point", 3] = x if l == hot else lo / 2
            o = want("the pack lever's largest at %g" % x, "7/" + c, good, f)
            T.ok(o["7/%s/module" % w] == hot and o["7/%s/value" % w] == x, "P7's module and value")
    want("5 % at the pack lever over both charges", "7/a", False, sets(hot, "charges", "point", 3, 0.05))

    def within(l, w, k, x):
        return lambda R: R[l]["within"][w, "cor", "point", W.MEDIAN[R[l]["temp_c"]]].__setitem__(k, x)
    want("0.75 at 113 modules", "8/a", True, within(hot, "cycle", "power_simulated", 0.75))
    want("0.86 at 113 modules", "8/a", False, within(hot, "cycle", "power_simulated", 0.86))
    want("0.90 at six", "8/a", True, within(hot, "discharge", "power_simulated", 0.90))
    want("0.79 at six", "8/a", False, within(hot, "discharge", "power_simulated", 0.79))
    want("no power", "8/a", None, within(r1t25, "cycle", "power_simulated", None))
    want("no power, and so no verdict", "8", None, within(r1t25, "cycle", "power_simulated", None))
    want("N = 14", "8/b", False, within(hot, "repeated", "N", 14))
    want("N = 120", "8/b", True, within(hot, "repeated", "N", 120))
    want("a ratio of 49.9", "8/b", False, within(r1t25, "repeated", "modules_ratio", 49.9))
    want("a null ratio", "8/b", True, within(r1t25, "repeated", "modules_ratio", None))
    want("the widest elsewhere", "9/a", False, sets(r1t25, "discharge", "point", 5, 0.3))
    want("the largest unseen at 12 %", "9/a", True, sets(r1t25, "charges", "point", 5, 0.12))
    want("the largest unseen above it", "9/a", False, sets(r1t25, "charges", "point", 5, 0.121))
    want("the narrowest at 25 C, 3 mOhm", "9/b", False, sets("M1_NMC_Unaged_R3_T25", "charges", "point", 5, 0.00005))
    want("the narrowest at 25 C, 1 mOhm", "9/b", True, sets(r1t25, "charges", "point", 5, 0.00005))
    want("the narrowest at 0.02 %", "9/b", False, sets("M1_NMC_Unaged_R0_T40", "charges", "point", 5, 0.0002))
    T.ok([W.judge(x) for x in ([True, None], [False, None], [True, True], [None])] == [None, False, True, None], "D159 (4)")
    # the variants
    s = run(lambda R: [R[l].__setitem__("settled", False) for l in [hot] + others[:5]], settled=True)
    T.ok(s["1/a_nine/of"] == 8 and s["1/b_54/of"] == 48 and s["4/b/loaded/of"] == 8 and s["9/widest/value"] == 0.01,
         "the settled variant's sets")
    T.ok(not any(k.endswith("verdict") for k in s), "the settled variant has no verdict")
    m = want("the module's weight", "3/a", False,
             lambda R: [R[l]["W"]["throughput_module"]["cor"].__setitem__("v_T_K2", 9.0) for l in R], own="throughput_module")
    T.ok("5/throughput_module/count" in m and "5/throughput_own/count" not in m, "the module weight's window name")
    want("uncorrected", "1/a", False, lambda R: [R[l]["W"]["loaded"]["unc"].__setitem__("v_T_K2", 0.5) for l in R], corr="unc")
    return T


# ================================================================================================ 5. the quick run
def spec_keys(temps):
    """SPEC 7's keys of the tests, written out here apart from the code. temps: {label: ambient}."""
    ws = ["cycle", "discharge", "charge_after", "charges", "loaded", "repeated", "throughput_own", "throughput_module"]
    warm, cold = [5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 32], [6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 29, 31, 33]
    sim = ("share_simulated share_simulated_mcse median_gap_without median_gap_with median_gap_diff_points "
           "median_gap_diff_points_mcse delta delta_mcse sd_pair pairs_needed pairs_needed_mcse clause_share clause_gap "
           "clause_pairs").split()
    out = set()
    for l, T in temps.items():
        nine = "_NMC_Unaged_" in l
        t = "t/%s/" % l
        out |= {t + k for k in ("F_K", "settled_rises", "flag_registered", "usable", "throughput_own/source")}
        out |= {"%sc/%d/%s" % (t, i, k) for i in (1, 2, 3, 4) for k in ("scatter_K", "rest_C")}
        med = 12 if T == 10 else 5
        for w in ws:
            out.add("%s%s/length_s" % (t, w))
            if w in ws[6:]:
                out |= {"%s%s/c/%d/%s" % (t, w, i, k) for i in (1, 2, 3, 4) for k in ("effective_s", "rest_part")}
            for c in ("cor", "unc"):
                p = "%s%s/%s/" % (t, w, c)
                out |= {p + k for k in ("sd_K", "v_T_K2", "u_K", "v_lo_K2", "v_hi_K2", "resolved", "v_less_noise_K2", "warmest")}
                out |= {"%s%s_%d" % (p, k, i) for k in ("rise", "offset") for i in (1, 2, 3, 4)}
                out |= {"%sshare/%s/%d" % (p, f, j) for f in ("point", "lo", "hi", "KIT") for j in (cold if T == 10 else warm) + [3]}
                out |= {"%s%s/%d" % (p, k, j) for k in ("share_lo", "share_hi") for j in (med, 3)}
                fs = (["point", "lo", "hi", "KIT"] if nine else ["point"]) if c == "cor" else (["point"] if nine else [])
                for f in fs:
                    for j in (med, 3):
                        out |= {"%ssim/%s/%d/%s" % (p, f, j, k) for k in sim}
                        ks = ["N", "power_formula", "modules_ratio"] + (["power_simulated"] if nine and c == "cor" and f == "point" else [])
                        out |= {"%swithin/%s/%d/%s" % (p, f, j, k) for k in ks}
    return out


def quick(work, lap, workers):
    T = Tally()
    res = os.path.join(work, "quick.json")
    code, text = call(os.path.join(HERE, "ind9.py"), "--laptop", lap, "--out", res, "--quick", "--no-stage8-check", "--workers", workers)
    T.ok(code == 0, "the quick run: " + text[-300:])
    if code:
        return T
    J = json.load(open(res))
    T.ok("np.float64" not in open(res).read(), "np.float64 in the results")
    with open(TABLE5, newline="") as f:
        temps = {FX.label_of(r): int(r["temp_c"]) for r in csv.DictReader(x for x in f if not x.startswith("#"))}
    want = spec_keys(temps)
    have = {k for k in J if k.startswith("t/")}
    T.ok(not want - have, "missing keys: %s" % sorted(want - have)[:5])
    T.ok({k.rsplit("/", 1)[1] for k in have - want} == {"number"}, "extra keys: %s" % sorted(have - want)[:5])
    T.ok(J["t/M1_NMC_Unaged_R0_T10/throughput_own/source"] in ("own", "module") and
         sum(J["t/%s/throughput_own/source" % l] == "module" for l in temps) == len(FX.FLAG_BOTH | {x: 0 for x in FX.CLIPPED}),
         "sources")
    # counts and medians taken again from the rises
    var = lambda l, w, c: float(np.var([J["t/%s/%s/%s/rise_%d" % (l, w, c, i)] for i in (1, 2, 3, 4)]))
    hottest = lambda l, w, c: int(np.argmax([J["t/%s/%s/%s/rise_%d" % (l, w, c, i)] for i in (1, 2, 3, 4)]))
    nine = [l for l in temps if "_NMC_Unaged_" in l]
    settled = [l for l in temps if J["t/%s/settled_rises" % l]]
    T.ok(len(nine) == 9 and len(settled) == 51, "sets")
    for prefix, c, own, tests in (("P", "cor", "throughput_own", list(temps)), ("Pbeside/uncorrected", "unc", "throughput_own", list(temps)),
                                  ("Pbeside/module_weight", "cor", "throughput_module", list(temps)), ("Pbeside/settled", "cor", "throughput_own", settled)):
        some = [l for l in nine if l in tests]
        for part, w in (("a", "loaded"), ("b", "repeated")):
            for name, ls in (("nine", some), ("54", tests)):
                T.ok(J["%s/1/%s_%s/count" % (prefix, part, name)] == sum(var(l, "cycle", c) < var(l, w, c) < var(l, "discharge", c) for l in ls)
                     and J["%s/1/%s_%s/of" % (prefix, part, name)] == len(ls), "%s P1 %s %s" % (prefix, part, name))
        T.near(J[prefix + "/2/a/value"], float(np.median([var(l, "charge_after", c) / var(l, "discharge", c) for l in tests])), prefix + " P2 a")
        T.ok(J[prefix + "/2/b/count"] == sum(hottest(l, "discharge", c) == hottest(l, "charge_after", c) for l in tests), prefix + " P2 b")
        T.near(J[prefix + "/3/a/value"], float(np.median([var(l, own, c) / var(l, "cycle", c) for l in tests])), prefix + " P3 a")
        for w in ("cycle", "discharge", "charge_after", "charges", "loaded", "repeated", own):
            sh = [J["t/%s/%s/%s/share/point/%d" % (l, w, c, 12 if temps[l] == 10 else 5)] for l in some]
            T.ok(J["%s/4/a/%s/count" % (prefix, w)] == sum(x < 0.05 for x in sh), "%s P4 a %s" % (prefix, w))
            T.near(J["%s/7/%s/value" % (prefix, w)], max(J["t/%s/%s/%s/share/point/3" % (l, w, c)] for l in some), "%s P7 %s" % (prefix, w))
    T.ok(all(k.count("verdict") == 0 for k in J if k.startswith("Pbeside/settled")), "settled verdicts")
    T.ok(not any(k.startswith("Pbeside/%s/8" % x) for x in ("uncorrected", "module_weight", "settled") for k in J), "P8 beside")
    return T


# ================================================================================================ 6. the planted faults
LAPTOP_FAULTS = [
    ("the rests left in the loaded part", '"loaded": ((2, 3), (5, 5), (7, 8))', '"loaded": ((2, 8),)'),
    ("a window of runs as the mean of the runs' means", "return sum(integral(x[r], t[r]) for r in runs) / length",
     "return sum(integral(x[r], t[r]) / float(t[r.stop - 1] - t[r.start]) for r in runs) / len(runs)"),
    ("the own current not zeroed", 'np.abs(cur["Ip"][:, i])', 'np.abs(col["CurrentA_Cell_%d" % (i + 1)])'),
    ("the effective length as the window's", "whole ** 2 / integral(ww * ww, tt)", "runs_length(t, [run])"),
    ("the rest after the discharge left out of the rests' part", "REST_STEPS = (4, 6)", "REST_STEPS = (4,)"),
    ("the rest correction left out of the corrected means", 'cor = [tem["theta"][:, i] for i in range(4)]',
     'cor = [col["TemperatureC_Cell_%d" % (i + 1)] - Ta for i in range(4)]')]
WORK_FAULTS = [
    ("v_T with divisor 3", "v_T = math.fsum(d * d for d in o) / 4.0", "v_T = math.fsum(d * d for d in o) / 3.0"),
    ("the ball's quarter left out", "Q = math.sqrt(CHI2_95_3 / 4.0)", "Q = math.sqrt(CHI2_95_3)"),
    ("the reading at rest left out of u", "(60.0 / 600.0 + 60.0 / T)", "(60.0 / T)"),
    ("the share without the half of the floor's square", "(a + sd_e * sd_e / 2.0)", "(a + sd_e * sd_e)"),
    ("the floor's ends keep the point's mu", 'g["mu"] + math.log(sd / g["sd_e"])', 'g["mu"]'),
    ("4N - 2 degrees of freedom", "df = 3 * N - 1\n", "df = 4 * N - 2\n"),
    ("the interleaved parts as blocks", "np.median(G1[b::PARTS]) - np.median(G0[b::PARTS])",
     "np.median(G1[b * n // PARTS:(b + 1) * n // PARTS]) - np.median(G0[b * n // PARTS:(b + 1) * n // PARTS])"),
    ("the pairs' error without its 2", "2.0 * need * se / delta", "need * se / delta"),
    ("two seeds' places exchanged", "CORR.index(c), FLOORS.index(f)", "FLOORS.index(f), CORR.index(c)"),
    ("P1 with its ends counted", 'v(l, "cycle") < v(l, w) < v(l, "discharge")', 'v(l, "cycle") <= v(l, w) <= v(l, "discharge")'),
    ("a clause without a verdict taken as failed", "return None if any(p is None for p in parts) else True",
     "return False if any(p is None for p in parts) else True")]


def mutant(name, old, new):
    src = open(os.path.join(HERE, name + ".py"), encoding="utf-8").read()
    if src.count(old) != 1:
        raise SystemExit("a fault's text is found %d times: %r" % (src.count(old), old))
    m = types.ModuleType(name + "_fault")
    m.__file__ = os.path.join(HERE, name + ".py")
    exec(compile(src.replace(old, new), name + "_fault", "exec"), m.__dict__)
    return m


def faults(plan, labels):
    T = Tally()
    for what, old, new in LAPTOP_FAULTS:
        t = laptop_checks(mutant("ind9_laptop", old, new), plan, labels)
        T.ok(bool(t.bad), "not caught: " + what)
        print("    laptop: %-62s %d of %d checks fail" % (what, len(t.bad), t.n))
    for what, old, new in WORK_FAULTS:
        m = mutant("ind9", old, new)
        a, b = arithmetic(m, False), scorecard(m)
        T.ok(bool(a.bad + b.bad), "not caught: " + what)
        print("    workspace: %-59s %d of %d checks fail" % (what, len(a.bad + b.bad), a.n + b.n))
    return T


# ================================================================================================ the run
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=None, help="keep the made-up archive and the outputs here")
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    work = args.work or tempfile.mkdtemp(prefix="ind9_")
    if args.work and os.path.isdir(work) and os.listdir(work):
        raise SystemExit("--work must be a new or empty folder")
    os.makedirs(work, exist_ok=True)
    t0, total, bad = time.time(), 0, []

    def report(name, T):
        nonlocal total
        total += T.n
        bad.extend("%s: %s" % (name, b) for b in T.bad)
        print("%-11s %5d checks, %d failed   (%.1f s)" % (name, T.n, len(T.bad), time.time() - t0), flush=True)
        for b in T.bad[:8]:
            print("    FAILED " + b)

    try:
        fx = os.path.join(work, "fixture")
        FX.build(fx, raw=False)
        plan = planted()
        # the laptop part as it is used there: lying flat beside ind8_laptop.py, one process
        flat, lap, lap2 = (os.path.join(work, x) for x in ("flat", "laptop", "laptop_2workers"))
        os.makedirs(flat)
        shutil.copy(os.path.join(HERE, "ind9_laptop.py"), flat)
        shutil.copy(os.path.join(ROOT, "verification", "stage8", "independent", "ind8_laptop.py"), flat)
        T = Tally()
        code, text = call(os.path.join(flat, "ind9_laptop.py"), *laptop_args(fx, lap))
        T.ok(code == 0, "the run: " + text[-300:])
        if code == 0:
            got = from_csv(lap)
            for lab in plan:
                compare(T, lab, got[lab], plan[lab][3])
            code, text = call(os.path.join(HERE, "ind9_laptop.py"), *laptop_args(fx, lap2), "--workers", 2)
            for n in ("ind9_tests.csv", "ind9_cells.csv", "ind9_windows.csv"):
                a = open(os.path.join(lap, n), "rb").read()
                T.ok(code == 0 and a == open(os.path.join(lap2, n), "rb").read(), n + " with two processes")
                T.ok(b"np.float64" not in a, "np.float64 in " + n)
        report("laptop", T)
        report("stops", stops(work, fx, lap))
        report("arithmetic", arithmetic(W9, True))
        report("scorecard", scorecard(W9))
        report("quick", quick(work, lap, args.workers))
        few = [FX.label_of(r) for r in FX.table5() if int(r["test_no"]) in (1, 3, 5, 7, 15)]
        T = laptop_checks(L9, plan, few)
        report("columns", T)
        report("faults", faults(plan, few))
    finally:
        if not args.work:
            shutil.rmtree(work, ignore_errors=True)
    print("%d checks, %d failed, %.0f s" % (total, len(bad), time.time() - t0))
    print("ALL CHECKS PASSED" if not bad else "FAILED")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
