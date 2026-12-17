"""Stage 8: one module test's numbers, sections 2 to 6 and 8 of verification/stage8/SPEC.md (with section 11).

Numpy and scipy only, so that it runs where the archive is. `analyse` takes a test's fifteen columns (s8_read's
processed_table), its Table 5 row, the four cells' C/20 curves and the calibration's rows, and returns derived numbers
only: one dict for the test and one for each cell. Nothing of the columns is returned whole.
"""
import math

import numpy as np

R_OHM = {0: 0.0054e-3, 1: 1.05e-3, 3: 3.02e-3}     # D118 (9): the interconnection resistance of each level
R_C = 1.21e-3                                         # D118 (9): the contact resistance of a cell's holder
TIE = 1e-12                                           # SPEC 3.10
GRID = 4001                                           # SPEC 11.13: a log grid finds the basin, a root its bottom
T_LO, T_HI = 1.0, 1.0e7


class Stop(Exception):
    pass


# ----------------------------------------------------------------------------------------------- section 2
def tmean(x, t):
    """SPEC 2: the trapezoidal integral of x over the rows' times over the last time less the first."""
    x = np.asarray(x, dtype=float)
    t = np.asarray(t, dtype=float)
    if t.size < 2 or not t[-1] > t[0]:
        raise Stop("a mean over fewer than two rows or no time")
    return float(np.trapezoid(x, t) / (t[-1] - t[0]))


def steps_of(cols):
    """SPEC 2: step k is one unbroken run of rows with cycle 1 and step k; the eight in turn cover every row."""
    t = cols["Test_Times"]
    if np.any(np.diff(t) < 0):
        raise Stop("the test time decreases")
    k, c = cols["Step_Index"], cols["Cycle_Index"]
    out, at = {}, 0
    for s in range(1, 9):
        idx = np.where((c == 1) & (k == s))[0]
        if idx.size == 0 or idx[-1] - idx[0] + 1 != idx.size or idx[0] != at:
            raise Stop("step %d is not one unbroken run following the step before it" % s)
        out[s] = slice(int(idx[0]), int(idx[-1]) + 1)
        at = int(idx[-1]) + 1
    if at != t.size:
        raise Stop("rows after the eighth step")
    return out


def last_ten(t, sl):
    """SPEC 2 and 11.3: the rows of a step with t >= t_end - 600 s, as absolute indices."""
    i = np.arange(sl.start, sl.stop)
    return i[t[i] >= t[sl.stop - 1] - 600.0]


def ten_before(t, sl):
    i = np.arange(sl.start, sl.stop)
    te = t[sl.stop - 1]
    return i[(t[i] >= te - 1200.0) & (t[i] <= te - 600.0)]


def winner(v):
    """SPEC 3.10: the position (1 to 4) of the largest value; None if another is within 1e-12 of it."""
    v = np.asarray(v, dtype=float)
    j = int(np.argmax(v))
    if np.any(np.abs(np.delete(v, j) - v[j]) <= TIE):
        return None
    return j + 1


# ----------------------------------------------------------------------------------------------- section 3
def resolution_step(x):
    """SPEC 3.2 and 11.5: the smallest difference above 1e-9 between two distinct values; None for one value."""
    u = np.unique(x)
    d = np.diff(u)
    d = d[d > 1e-9]
    return float(d.min()) if d.size else None


def ols_change(y, t):
    """SPEC 3.3: the ordinary least-squares slope of y on t (rows unweighted) times 600 s."""
    tm, ym = t.mean(), y.mean()
    return float(np.sum((t - tm) * (y - ym)) / np.sum((t - tm) ** 2) * 600.0)


def temperatures(cols, st):
    t = cols["Test_Times"]
    T = np.column_stack([cols["TemperatureC_Cell_%d" % i] for i in (1, 2, 3, 4)])
    Ta = cols["Ambient_TemperatureC"]
    w, wb = last_ten(t, st[1]), ten_before(t, st[1])
    R = np.array([tmean(T[w, i], t[w]) for i in range(4)])
    Ra = tmean(Ta[w], t[w])
    s1 = st[1]
    steps = [resolution_step(T[s1, i]) for i in range(4)] + [resolution_step(Ta[s1])]
    have = [s for s in steps if s is not None]
    step = max(have) if have else None
    tol = max(0.05, step) if step is not None else 0.05
    fc = np.array([ols_change(T[w, i], t[w]) for i in range(4)])
    amb_change = tmean(Ta[w], t[w]) - tmean(Ta[wb], t[wb])
    settled_rises = bool(np.all(np.abs(fc) <= tol + 1e-9) and abs(amb_change) <= tol + 1e-9)
    settled_spread = bool(fc.max() - fc.min() <= tol + 1e-9)
    scatter = np.array([float(np.std(T[w, i] - Ta[w])) for i in range(4)])
    theta = (T - Ta[:, None]) - (R - Ra)[None, :]
    unc = T - Ta[:, None]
    S = theta.max(axis=1) - theta.min(axis=1)
    U = T.max(axis=1) - T.min(axis=1)
    d = np.arange(st[5].start, st[5].stop)
    cyc = np.arange(st[2].start, st[8].stop)
    f6 = last_ten(t, st[6])
    c = np.array([tmean(theta[cyc, i], t[cyc]) for i in range(4)])
    dd = np.array([tmean(theta[d, i], t[d]) for i in range(4)])

    def eq7(x):
        printed = np.sqrt(np.sum(x[d] ** 2, axis=1) / 3.0)
        drawn = np.sqrt(np.sum((x[d] - x[d].mean(axis=1)[:, None]) ** 2, axis=1) / 3.0)
        return tmean(printed, t[d]), tmean(drawn, t[d])

    p, dr = eq7(theta)
    pu, du = eq7(unc)
    test = {"settled_rises": settled_rises, "settled_spread": settled_spread, "tol_K": tol, "resolution_step_K": step,
            "ambient_change_K": amb_change, "S_mean_K": tmean(S[d], t[d]), "S_max_K": float(S[d].max()),
            "U_mean_K": tmean(U[d], t[d]), "U_max_K": float(U[d].max()), "F_K": tmean(S[f6], t[f6]),
            "eq7_printed_K": p, "eq7_drawn_K": dr, "eq7_printed_uncorrected_K": pu, "eq7_drawn_uncorrected_K": du,
            "warmest": winner(c), "warmest_discharge": winner(dd), "rest_ambient_C": Ra,
            "ambient_discharge_mean_C": tmean(Ta[d], t[d])}
    cells = [{"rest_C": float(R[i]), "fitted_change_K": float(fc[i]), "scatter_K": float(scatter[i]),
              "cycle_mean_rise_K": float(c[i]), "discharge_mean_rise_K": float(dd[i])} for i in range(4)]
    return test, cells, theta


# ----------------------------------------------------------------------------------------------- section 4
def currents(cols, st, module, cal_rms):
    t = cols["Test_Times"]
    Im = -cols["CurrentA"]
    F = np.column_stack([cols["CurrentA_Cell_%d" % i] for i in (1, 2, 3, 4)])     # the file's values
    I = -F
    w = last_ten(t, st[1])
    d = np.arange(st[5].start, st[5].stop)
    zero = np.array([tmean(I[w, i], t[w]) for i in range(4)])
    Ip = I - zero[None, :]
    Sp = Ip[d].sum(axis=1)
    k = float(np.sum(Im[d] * Sp) / np.sum(Sp ** 2))
    r = float(np.sqrt(np.mean((k * Sp - Im[d]) ** 2)))
    before = float(np.sqrt(np.mean((I[d].sum(axis=1) - Im[d]) ** 2)))
    after = float(np.sqrt(np.mean((Sp - Im[d]) ** 2)))
    sensors = [4 * (module - 1) + i for i in (1, 2, 3, 4)]
    tol_reg = 3.0 * math.sqrt(sum(cal_rms[s] ** 2 for s in sensors))
    tol_1 = 0.01 * abs(tmean(Im[d], t[d]))
    flat, sat = [], []
    for i in range(4):
        flat.append(bool(np.std(F[d, i]) <= np.std(F[w, i])))
        hi, lo = F[:, i].max(), F[:, i].min()
        sat.append(bool(np.count_nonzero((F[d, i] == hi) | (F[d, i] == lo)) >= 0.1 * d.size))
    usable = not (any(flat) or any(sat))
    test = {"usable": usable, "k": k, "residual_rms_A": r, "closure_before_A": before, "closure_after_A": after,
            "tol_registered_A": tol_reg, "tol_1pct_A": tol_1, "flag_registered": bool(r > tol_reg),
            "flag_1pct": bool(r > tol_1), "flat": flat, "saturated": sat}
    cells = [{"zero_A": float(zero[i])} for i in range(4)]
    if not usable:
        for key in ("share_spread_registered", "share_spread_1pct", "largest_carrier_registered",
                    "largest_carrier_1pct"):
            test[key] = None
        for c in cells:
            c.update({"throughput_Ah": None, "share_registered": None, "share_1pct": None, "settle_s": None})
        return test, cells, None
    td = t[d]
    thr = np.array([np.trapezoid(k * Ip[d, i], td) / 3600.0 for i in range(4)])
    share_k = thr / thr.sum()
    cc = Ip[d] * (Im[d] / Sp)[:, None]
    thr_c = np.array([np.trapezoid(cc[:, i], td) / 3600.0 for i in range(4)])
    share_c = thr_c / thr_c.sum()
    for name, flag in (("registered", test["flag_registered"]), ("1pct", test["flag_1pct"])):
        sh = share_c if flag else share_k
        test["share_spread_" + name] = float(sh.max() - sh.min())
        test["largest_carrier_" + name] = winner(sh)
        for i in range(4):
            cells[i]["share_" + name] = float(sh[i])
    for i in range(4):
        cells[i]["throughput_Ah"] = float(thr[i])
    # SPEC 4.8 and 11.8 (post hoc): when each branch current falls below a tenth of its mean over the discharge
    s6 = np.arange(st[6].start, st[6].stop)
    te = t[st[5].stop - 1]
    for i in range(4):
        thr_i = 0.1 * tmean(np.abs(Ip[d, i]), td)
        below = np.abs(Ip[s6, i]) < thr_i
        if not below[-1]:
            cells[i]["settle_s"] = None
        else:
            notb = np.where(~below)[0]
            j = 0 if notb.size == 0 else int(notb[-1]) + 1
            cells[i]["settle_s"] = float(t[s6[j]] - te)
    return test, cells, k * Ip


# ----------------------------------------------------------------------------------------------- section 5
def ocv_curve(f):
    """SPEC 5.1 and 11.10: (Q in Ah, U) of the C/20 discharge, Q strictly increasing."""
    a = np.abs(f["CurrentData"])
    sel = a > 0.5 * np.median(a)
    if not sel.any():
        raise Stop("no row of the C/20 file carries current")
    first = int(np.argmax(sel))
    tt = f["TimeData"][first:]
    q = np.concatenate([[0.0], np.cumsum(0.5 * (a[first + 1:] + a[first:-1]) * np.diff(tt))]) / 3600.0
    s = sel[first:]
    u = f["OCV"][first:]
    Q, U = [], []
    for j in np.where(s)[0]:
        if Q and not q[j] > Q[-1]:
            continue
        Q.append(float(q[j]))
        U.append(float(u[j]))
    contiguous = bool(np.all(s[:np.where(s)[0][-1] + 1]))
    return np.array(Q), np.array(U), contiguous


def q_start(V_rest, Q, U):
    """SPEC 5.2 and 11.10."""
    if V_rest >= U[0]:
        return 0.0
    if np.all(V_rest < U):
        return float(Q[-1])
    j = int(np.argmax(U <= V_rest))
    return float(Q[j - 1] + (V_rest - U[j - 1]) * (Q[j] - Q[j - 1]) / (U[j] - U[j - 1]))


def heats(cols, st, Ik, r_level, curves):
    """SPEC 5: the four cells' heats over the discharge, with I_i = k I'_i (Ik, every row)."""
    t = cols["Test_Times"]
    Vm = cols["VoltageV"]
    w4 = last_ten(t, st[4])
    V_rest = tmean(Vm[w4], t[w4])
    d = np.arange(st[5].start, st[5].stop)
    td, I, V = t[d], Ik[d], Vm[d]
    R = R_OHM[r_level]
    J = np.cumsum(I[:, ::-1], axis=1)[:, ::-1]
    W = V[:, None] + 2.0 * R * np.cumsum(J, axis=1)
    Vk = W + R_C * I
    dur = td[-1] - td[0]
    out = []
    for i in range(4):
        Q, U, contiguous = curves[i]
        q0 = q_start(V_rest, Q, U)
        cum = np.concatenate([[0.0], np.cumsum(0.5 * (I[1:, i] + I[:-1, i]) * np.diff(td))]) / 3600.0
        res = {"Q0_Ah": q0, "curve_contiguous": contiguous}
        for name, start, Vc in (("heat_kJ", q0, Vk[:, i]), ("heat_Vm_kJ", q0, V), ("heat_full_kJ", 0.0, Vk[:, i])):
            z = start + cum
            Ui = np.interp(z, Q, U)
            res[name] = float(np.trapezoid(I[:, i] * (Ui - Vc), td) / 1e3)
            if name == "heat_kJ":
                res["held_rows"] = int(np.count_nonzero((z < Q[0]) | (z > Q[-1])))
        res["heat_contact_kJ"] = res["heat_kJ"] + float(np.trapezoid(R_C * I[:, i] ** 2, td) / 1e3)
        res["heat_W"] = res["heat_kJ"] * 1e3 / dur
        out.append(res)
    return V_rest, out


# ----------------------------------------------------------------------------------------------- section 6
def _profile(x, y, tau, free):
    """For each tau: (sum of squares, A, c) with A (and c) at their least-squares values."""
    e = np.exp(-np.outer(1.0 / tau, x))                  # (taus, rows)
    if not free:
        see = np.einsum("ij,ij->i", e, e)
        sye = e @ y
        A = sye / see
        return float(y @ y) - sye ** 2 / see, A, np.zeros_like(A)
    n = x.size
    se, see = e.sum(axis=1), np.einsum("ij,ij->i", e, e)
    sy, sye = y.sum(), e @ y
    det = see * n - se ** 2
    A = (sye * n - se * sy) / det
    c = (see * sy - se * sye) / det
    r = y[None, :] - A[:, None] * e - c[:, None]
    return np.einsum("ij,ij->i", r, r), A, c


def _dsse(x, y, tau, free):
    """The derivative in tau of the profile's sum of squares (the envelope theorem): -2 A / tau^2 sum r e x."""
    _, A, c = _profile(x, y, np.array([tau]), free)
    e = np.exp(-x / tau)
    r = y - A[0] * e - c[0]
    return -2.0 * A[0] / tau ** 2 * float(np.sum(r * e * x))


def fit(t, y, free):
    """SPEC 6.2 to 6.4: (tau, half-width of its 95 % interval, A) or None."""
    from scipy.optimize import brentq
    from scipy.stats import t as tdist
    p = 3 if free else 2
    if t.size < p + 1:
        return None
    x = t - t[0]
    grid = np.exp(np.linspace(math.log(T_LO), math.log(T_HI), GRID))
    sse, A, _ = _profile(x, y, grid, free)
    j = int(np.argmin(sse))
    if j == 0 or j == GRID - 1:
        return None
    tau = None
    for a, b in ((grid[j - 1], grid[j]), (grid[j], grid[j + 1])):
        fa, fb = _dsse(x, y, a, free), _dsse(x, y, b, free)
        if fa == 0.0:
            tau = a
            break
        if fa < 0.0 < fb or fa > 0.0 > fb:
            tau = brentq(lambda s: _dsse(x, y, s, free), a, b, xtol=1e-300, rtol=4 * np.finfo(float).eps,
                         maxiter=500)
            break
    if tau is None:
        tau = float(grid[j])
    if not (tau > T_LO * (1 + 1e-6) and tau < T_HI * (1 - 1e-6)):
        return None
    s, A, c = _profile(x, y, np.array([tau]), free)
    A = float(A[0])
    if not A > 0:
        return None
    e = np.exp(-x / tau)
    cols = [e, A * e * x / tau ** 2] + ([np.ones_like(x)] if free else [])
    Jm = np.column_stack(cols)
    s2 = float(s[0]) / (x.size - p)
    cov = s2 * np.linalg.inv(Jm.T @ Jm)
    half = float(tdist.ppf(0.975, x.size - p) * math.sqrt(max(cov[1, 1], 0.0)))
    return tau, half, A


def cooling(cols, st, theta):
    t = cols["Test_Times"]
    s6 = np.arange(st[6].start, st[6].stop)
    te = t[st[5].stop - 1]
    out = []
    for i in range(4):
        res = {}
        fits = {}
        for name, start, free in (("reg", 1200.0, False), ("free", 1200.0, True), ("600", 600.0, False)):
            idx = s6[t[s6] >= te + start]
            f = fit(t[idx], theta[idx, i], free) if idx.size else None
            fits[name] = f
        tag = {"reg": "tau", "free": "tau_free", "600": "tau_600"}
        for name, f in fits.items():
            key = tag[name]
            res[key + "_s"] = None if f is None else f[0]
            res[key + "_lo_s"] = None if f is None else f[0] - f[1]
            res[key + "_hi_s"] = None if f is None else f[0] + f[1]
        have = [f for f in fits.values() if f is not None]
        if len(have) < 2:
            res["fits_disagree"] = None
        else:
            dis = False
            for a in range(len(have)):
                for b in range(a + 1, len(have)):
                    if abs(have[a][0] - have[b][0]) > have[a][1] + have[b][1]:
                        dis = True
            res["fits_disagree"] = dis
        out.append(res)
    return out


# ----------------------------------------------------------------------------------------------- section 8
def figure_series(cols, st, theta):
    """The figure's series (study's code only): plain means of each theta_i and of S over 60 s bins of the cycle."""
    t = cols["Test_Times"]
    cyc = np.arange(st[2].start, st[8].stop)
    tc = t[cyc] - t[cyc[0]]
    b = np.floor(tc / 60.0).astype(int)
    S = theta[cyc].max(axis=1) - theta[cyc].min(axis=1)
    rows = []
    for k in np.unique(b):
        m = b == k
        rows.append([60.0 * k + 30.0] + [float(theta[cyc][m, i].mean()) for i in range(4)] + [float(S[m].mean())])
    return rows


def raw_check(cols, raw, module, cal):
    """SPEC 8 and 11.19: the rms of each conversion of each raw channel less each processed cell current."""
    t = cols["Test_Times"]
    tr = raw["Test_Time(s)"]
    if tr.size != t.size or np.nanmax(np.abs(tr - t)) > 1e-6 or np.isnan(tr).any():
        return {"status": "rows or times differ (%d raw rows, %d processed)" % (tr.size, t.size)}, []
    out = []
    v5 = raw["Aux_Voltage(V)_5"]
    for i in (1, 2, 3, 4):
        Ci = cols["CurrentA_Cell_%d" % i]
        c = cal[4 * (module - 1) + i]
        for j in (1, 2, 3, 4):
            v = raw["Aux_Voltage(V)_%d" % j]
            for form, conv in (("line", c["slope_A_per_V"] * v + c["intercept_A"]),
                               ("ratio", c["ratio_slope_A"] * (v / v5) + c["ratio_intercept_A"])):
                for sign in (1, -1):
                    out.append({"cell": i, "channel": j, "form": form, "sign": sign,
                                "rms_A": float(np.sqrt(np.nanmean((sign * conv - Ci) ** 2)))})
    return {"status": "ok"}, out


# ----------------------------------------------------------------------------------------------- one test
def analyse(cols, row, curves, cal, figure=False, raw=None):
    """Every number of SPEC sections 3 to 6 (and 8) for one test. row: its Table 5 row; curves: the four cells'
    (Q, U, contiguous) by position; cal: calibration rows by sensor."""
    st = steps_of(cols)
    module, r_level = int(row["module_no"]), int(row["r_int_mohm"])
    cells_named = [row["pos%d" % i] for i in (1, 2, 3, 4)]
    test, cells, theta = temperatures(cols, st)
    ct, cc, Ik = currents(cols, st, module, {s: cal[s]["rms_A"] for s in cal})
    test["currents"] = ct
    for i in range(4):
        cells[i].update(cc[i])
        cells[i]["cell"] = cells_named[i]
    t = cols["Test_Times"]
    w4 = last_ten(t, st[4])
    test["V_rest_V"] = tmean(cols["VoltageV"][w4], t[w4])
    if Ik is not None:
        _, hs = heats(cols, st, Ik, r_level, curves)
        for i in range(4):
            cells[i].update(hs[i])
        test["largest_heat"] = winner([h["heat_kJ"] for h in hs])
    else:
        test["largest_heat"] = None
    co = cooling(cols, st, theta)
    for i in range(4):
        cells[i].update(co[i])
    test["discharge_s"] = float(t[st[5].stop - 1] - t[st[5].start])
    test["rows"] = int(t.size)
    extra = {}
    if figure:
        extra["figure"] = figure_series(cols, st, theta)
    if raw is not None:
        extra["raw_status"], extra["raw"] = raw_check(cols, raw, module, cal)
    return test, cells, extra
