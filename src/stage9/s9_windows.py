"""Stage 9: each cell's mean rise over each window of a module test (D151). numpy only; the steps, the rest correction,
the zeros of the currents and the flags are Stage 8's frozen functions (src/stage8/s8_test.py), called unchanged.

The windows, by the steps of D126 (1 rest, 2 and 3 charge, 4 rest, 5 discharge, 6 rest, 7 and 8 charge):
  cycle              steps 2 to 8 in one run, the registered window (D118 (4))
  discharge          step 5
  charge_after       steps 7 and 8, the charge that follows the discharge
  charges            steps 2 and 3, and 7 and 8: both charges
  loaded             steps 2 and 3, 5, and 7 and 8: without the two rests
  repeated           steps 5 to 8 in one run, what a cycled cell repeats
  throughput_own     steps 2 to 8, each sample weighted by |the cell's own current|, zeroed on the first rest
  throughput_module  the same with |the module's current| (over four: the factor cancels)
A mean over a window of several runs is the sum of the runs' trapezoidal integrals over the sum of their lengths.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(os.path.dirname(HERE), "stage8")):    # beside this file on the laptop; src/stage8 here
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)
import s8_test as TS                                       # noqa: E402  (Stage 8, frozen)

RUNS = {"cycle": ((2, 8),), "discharge": ((5, 5),), "charge_after": ((7, 8),), "charges": ((2, 3), (7, 8)),
        "loaded": ((2, 3), (5, 5), (7, 8)), "repeated": ((5, 8),)}
WEIGHTED = ("throughput_own", "throughput_module")
RESTS = (4, 6)


def rows_of(st, run):
    return slice(st[run[0]].start, st[run[1]].stop)


def time_mean(x, t, st, runs):
    """(mean, length in s) of x over the runs."""
    num = den = 0.0
    for r in runs:
        s = rows_of(st, r)
        num += float(np.trapezoid(x[s], t[s]))
        den += float(t[s][-1] - t[s][0])
    if not den > 0:
        raise TS.Stop("a window of no length")
    return num / den, den


def weighted_mean(x, w, t, st):
    """(mean of x weighted by w over steps 2 to 8, effective length in s, the two rests' part of the weight)."""
    s = rows_of(st, (2, 8))
    W = float(np.trapezoid(w[s], t[s]))
    if not W > 0:
        raise TS.Stop("no current over the cycle")
    rest = sum(float(np.trapezoid(w[st[k]], t[st[k]])) for k in RESTS)
    return (float(np.trapezoid(w[s] * x[s], t[s])) / W, W * W / float(np.trapezoid(w[s] ** 2, t[s])), rest / W)


def analyse(cols, module, cal_rms):
    """(test's numbers, four cells' numbers, rows of the windows: position, window, means, length, effective length)."""
    st = TS.steps_of(cols)
    t = cols["Test_Times"]
    test, cells, theta = TS.temperatures(cols, st)
    cur, ccells, _ = TS.currents(cols, st, module, cal_rms)
    keep = {k: test[k] for k in ("settled_rises", "settled_spread", "F_K", "S_mean_K", "rest_ambient_C")}
    keep.update({"usable": cur["usable"], "flag_registered": cur["flag_registered"], "flag_1pct": cur["flag_1pct"],
                 "rows": int(t.size)})
    rows = []
    for i in range(4):
        unc = cols["TemperatureC_Cell_%d" % (i + 1)] - cols["Ambient_TemperatureC"]
        for w, runs in RUNS.items():
            m, n = time_mean(theta[:, i], t, st, runs)
            u, _ = time_mean(unc, t, st, runs)
            rows.append({"position": i + 1, "window": w, "mean_rise_K": m, "mean_uncorrected_K": u, "length_s": n,
                         "effective_s": n, "rest_part_of_weight": None})
        own = np.abs(-cols["CurrentA_Cell_%d" % (i + 1)] - ccells[i]["zero_A"]) if cur["usable"] else None
        for w, weight in (("throughput_own", own), ("throughput_module", np.abs(cols["CurrentA"]))):
            s = rows_of(st, (2, 8))
            n = float(t[s][-1] - t[s][0])
            if weight is None:
                rows.append({"position": i + 1, "window": w, "mean_rise_K": None, "mean_uncorrected_K": None,
                             "length_s": n, "effective_s": None, "rest_part_of_weight": None})
                continue
            m, e, part = weighted_mean(theta[:, i], weight, t, st)
            u, _, _ = weighted_mean(unc, weight, t, st)
            rows.append({"position": i + 1, "window": w, "mean_rise_K": m, "mean_uncorrected_K": u, "length_s": n,
                         "effective_s": e, "rest_part_of_weight": part})
    out = [{"position": i + 1, "rest_C": cells[i]["rest_C"], "scatter_K": cells[i]["scatter_K"],
            "cycle_mean_rise_K": cells[i]["cycle_mean_rise_K"], "discharge_mean_rise_K": cells[i]["discharge_mean_rise_K"],
            "zero_A": ccells[i]["zero_A"]} for i in range(4)]
    return keep, out, rows
