"""Stage 9: the laptop part (src/stage9/s9_laptop.py, s9_windows.py) on Stage 8's made-up archive.

The expected means are computed here, from what tests/stage8_fixture.py planted and not from the files, by this
file's own arithmetic (each trapezoid's area summed by hand, each run's rows picked by the step index). Then six planted
faults, each of which must be caught, and three runs that must stop with exit code 3 and write nothing.

Usage: python3 -I tests/stage9_laptop_test.py WORK_DIR        (WORK_DIR must not exist)
"""
import csv
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, os.path.join(ROOT, "src", "stage8"), os.path.join(ROOT, "src", "stage9")):
    sys.path.insert(0, p)
import stage8_fixture as FX                                # noqa: E402
import s8_read as RD                                       # noqa: E402
import s9_windows as W                                     # noqa: E402

STEPS = {"cycle": [[2, 3, 4, 5, 6, 7, 8]], "discharge": [[5]], "charge_after": [[7, 8]], "charges": [[2, 3], [7, 8]],
         "loaded": [[2, 3], [5], [7, 8]], "repeated": [[5, 6, 7, 8]]}


def area(y, t):
    return sum(0.5 * (y[j] + y[j + 1]) * (t[j + 1] - t[j]) for j in range(len(t) - 1))


def expected(r):
    """(position, window) -> (rise, uncorrected, length) from what was planted; None where the plant spoils the zero."""
    rng = np.random.default_rng([20261217, int(r["test_no"])])
    P = FX.planted(r, rng)
    S = FX.series(r, P)
    t, k, n = S["t"], S["k"], int(r["test_no"])
    clean = n not in FX.DRIFT_ONE | FX.DRIFT_ALL | FX.AMB_STEP | FX.QUANT
    Im = S["Im"]
    out = {}
    for i in range(4):
        th = S["theta"][:, i]
        un = S["temps"][:, i] - S["amb"]
        for w, runs in STEPS.items():
            num = nun = den = 0.0
            for run in runs:
                m = np.isin(k, run)
                num += area(th[m], t[m])
                nun += area(un[m], t[m])
                den += t[m][-1] - t[m][0]
            out[i + 1, w] = (num / den if clean else None, nun / den, den)
        m = k >= 2
        own = np.abs(S["Itrue"][:, i] / P["gain"] + (S["eps"] if i == 0 else 0.0))
        for w, g in (("throughput_own", None if n in FX.CLIPPED else own), ("throughput_module", np.abs(Im))):
            if g is None:
                out[i + 1, w] = "unusable"
                continue
            g = g[m]
            out[i + 1, w] = (area(g * th[m], t[m]) / area(g, t[m]) if clean else None,
                             area(g * un[m], t[m]) / area(g, t[m]), t[m][-1] - t[m][0])
    return out


def compare(rows, exp):
    bad = n = 0
    for x in rows:
        e = exp[x["position"], x["window"]]
        if e == "unusable":
            n += 1
            bad += x["mean_rise_K"] is not None
            continue
        for got, want in zip((x["mean_rise_K"], x["mean_uncorrected_K"], x["length_s"]), e):
            if want is not None:
                n += 1
                bad += got is None or abs(got - want) > 1e-9 * max(1.0, abs(want))
    return n, bad


def main(work):
    os.makedirs(work)
    arc = os.path.join(work, "arc")
    FX.build(arc, raw=False)
    T5 = os.path.join(ROOT, "inputs", "piombo2024", "table5_test_matrix.csv")
    CAL = os.path.join(ROOT, "results", "stage8_a0_ambient_calibration", "calibration.csv")

    def run(out, archive=None, manifest=None):
        p = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "src", "stage9", "s9_laptop.py"), "--archive",
                            archive or os.path.join(arc, "archive.zip"), "--manifest",
                            manifest or os.path.join(arc, "manifest_files.csv"), "--table5", T5, "--calibration", CAL,
                            "--out", out], capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    fails = []
    out = os.path.join(work, "out")
    code, log = run(out)
    if code != 0:
        raise SystemExit("the laptop part ended with %d: %s" % (code, log[-1500:]))
    with open(os.path.join(out, "windows.csv"), newline="") as f:
        got = {}
        for r in csv.DictReader(f):
            num = {k: None if r[k] == "" else float(r[k]) for k in ("mean_rise_K", "mean_uncorrected_K", "length_s")}
            got.setdefault(r["label"], []).append(dict(num, position=int(r["position"]), window=r["window"]))
    with open(os.path.join(out, "cells.csv"), newline="") as f:
        c8 = {(r["label"], int(r["position"])): r for r in csv.DictReader(f)}
    tab = {FX.label_of(r): r for r in FX.table5()}
    exp = {l: expected(r) for l, r in tab.items()}
    n = bad = 0
    for l in tab:
        a, b = compare(got[l], exp[l])
        n, bad = n + a, bad + b
        for x in got[l]:                                   # the two windows Stage 8 has, through its own code
            if x["window"] in ("cycle", "discharge"):
                n += 1
                bad += abs(x["mean_rise_K"] - float(c8[l, x["position"]][x["window"] + "_mean_rise_K"])) > 1e-12
    print("the 54 tests, 8 windows: %d checks, %d failed" % (n, bad))
    if bad or len(got) != 54 or any(len(v) != 32 for v in got.values()):
        fails.append("windows")

    # planted faults, on nine tests read in this process
    A = RD.Archive(os.path.join(arc, "archive.zip"), os.path.join(arc, "manifest_files.csv"))
    some = [m for m in A.processed()][::6]
    cols = {m.rsplit("/", 1)[-1][:-4]: RD.processed_table(A.read(m), m) for m in some}
    rms = {i: 0.05 for i in range(1, 9)}
    keep = (dict(W.RUNS), W.time_mean, W.weighted_mean)

    def trial():
        b = 0
        for l, c in cols.items():
            b += compare(W.analyse(c, int(tab[l]["module_no"]), rms)[2], exp[l])[1]
        return b

    base = trial()
    if base:
        fails.append("the nine tests without a fault")

    def fault(name, set_up):
        set_up()
        b = trial()
        W.RUNS.clear()
        W.RUNS.update(keep[0])
        W.time_mean, W.weighted_mean = keep[1], keep[2]
        print("fault, %s: %d checks failed" % (name, b))
        if b == 0:
            fails.append("fault not caught: " + name)

    fault("the loaded part with its rests", lambda: W.RUNS.update(loaded=((2, 8),)))
    fault("the repeated cycle without the rest", lambda: W.RUNS.update(repeated=((5, 5), (7, 8))))
    fault("the first charge taken for the one after the discharge", lambda: W.RUNS.update(charge_after=((2, 3),)))
    fault("runs averaged one by one, not by their lengths", lambda: setattr(W, "time_mean", lambda x, t, st, runs: (
        float(np.mean([keep[1](x, t, st, (r,))[0] for r in runs])), keep[1](x, t, st, runs)[1])))
    fault("a mean over samples, not over time", lambda: setattr(W, "time_mean", lambda x, t, st, runs: (
        float(np.mean(np.concatenate([x[W.rows_of(st, r)] for r in runs]))), keep[1](x, t, st, runs)[1])))
    fault("the weight squared", lambda: setattr(W, "weighted_mean", lambda x, w, t, st: keep[2](x, w * w, t, st)))
    z0 = W.TS.currents

    def not_zeroed(c, st, mod, r):
        a, b, d = z0(c, st, mod, r)
        return a, [dict(x, zero_A=0.0) for x in b], d
    W.TS.currents = not_zeroed
    b = trial()
    W.TS.currents = z0
    print("fault, the own current not zeroed: %d checks failed" % b)
    if b == 0:
        fails.append("fault not caught: zero")

    # stops
    z = os.path.join(arc, "archive.zip")
    data = bytearray(open(z, "rb").read())
    data[len(data) // 2] ^= 1
    broken = os.path.join(work, "broken.zip")
    open(broken, "wb").write(bytes(data))
    lines = open(os.path.join(arc, "manifest_files.csv")).read().split("\n")
    j = next(i for i, x in enumerate(lines) if x.endswith(tuple("0123456789abcdef")) and "Processed_data" in x)
    lines[j] = lines[j][:-1] + ("0" if lines[j][-1] != "0" else "1")
    wrong = os.path.join(work, "wrong.csv")
    open(wrong, "w").write("\n".join(lines))
    lines2 = [x for i, x in enumerate(lines) if i != j]
    short = os.path.join(work, "short.csv")
    open(short, "w").write("\n".join(lines2))
    for name, kw in (("one byte of the archive changed", {"archive": broken}), ("one entry's hash wrong", {"manifest": wrong}),
                     ("one entry not in the manifest", {"manifest": short})):
        o = os.path.join(work, "stop_" + name.split()[-1])
        code, log = run(o, **kw)
        ok = code == 3 and any(x.startswith("STOP:") for x in log.split("\n")) and not os.path.exists(o)
        print("stop, %s: %s" % (name, "stopped, nothing written" if ok else "NOT STOPPED"))
        if not ok:
            fails.append("stop: " + name)
    print("FAILED: %s" % fails if fails else "ALL CHECKS PASSED")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
