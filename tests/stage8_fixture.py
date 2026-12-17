"""Stage 8: a made-up archive in the layout of the real one, with planted answers, for both codes (D132).

Writes, in a folder:
  archive.zip            the archive: 54 processed module files and (unless --no-raw) 54 raw files under the real
                         folders and names, and the 39 single-cell C/20 files OCVDis_<cell>.mat;
  manifest_files.csv     the archive's size and SHA-256 and each entry's, in the format of
                         inputs/piombo2024/manifest_files.csv;
  truth.json             what was planted, and the numbers it implies, test by test.

Nothing here comes from the dataset: the test matrix is the repository's transcription of the data article's Table 5
(inputs/piombo2024/table5_test_matrix.csv), the calibration lines are the study's committed table
(results/stage8_a0_ambient_calibration/calibration.csv), and every reading is made up.

The planted test. Rows every 5 s (every test) with the step lengths below; in tests whose number is a multiple of 7
the spacing alternates 4 and 6 s, so that a mean that is not weighted by time is caught. The ambient is the label's
temperature plus 0.3 K plus a slow sine of 0.5 K, held at the label plus 0.3 K through the first rest's last twenty
minutes so that the planted tests are settled by SPEC 3.4; each thermocouple reads the ambient plus its own offset plus the
planted rise theta_i, so the rise the definitions give back is theta_i exactly where the first rest is settled.
theta_i is zero in the first rest, rises along a straight line through the charge (to b_i at its end), falls back
along a straight line to zero through the second rest, rises along a straight line from zero to a_i through the
discharge, decays as a_i exp(-(t - t_e) / tau_i) through the third rest, with a bump that is gone 1,200 s after the
discharge (so that the registered fit returns tau_i exactly and the fit from 600 s does not), and holds g_i through the
second charge.
The spread of the a_i is twice the planted S_mean, which is additive in the four factors plus a term of the three
factors ambient, resistance and chemistry, so that the factorial's main effects are recovered exactly in the
balanced reading.

Module current I_m = 14.55 A in the discharge (the file's CurrentA is -I_m), 6.4667 A of charge in step 2 and a
falling charge current in steps 3 and 8, zero at rest. Each cell carries share w_i of it in the discharge plus a ripple that sums to zero over the four cells and grows
through the discharge (so that no channel is flat or saturated by SPEC 4.5), a quarter in
the charges, and in the third rest a balancing current beta_i exp(-(t - t_e) / 300 s) that sums to zero. A Hall
channel reads the cell's current divided by a common gain g plus its own zero; the file holds minus that. Planted
faults, each in named tests: an error on cell 1's channel that does not close (flagged under both tolerances, or under
the 1 % tolerance only); cell 3's channel clipped (unusable); a drift of one cell, of all four, or a step of the
ambient in the first rest's last twenty minutes (flags); thermocouples read in steps of 0.1 K through the first rest
(the resolution step); test 32 carries Y1 in position 4 as Table 5 prints it.

The C/20 files: |CurrentData| 0.35 A (made up, so that the curve covers every discharge) after five rows at rest, every 10 s, OCV falling along a straight line from
4.19 V plus the cell's own small offset by 0.28 V per Ah, so that the start of a cell's state of charge and its heat
follow in closed form. The module's voltage is 4.10 V through the second rest.

Usage:  python3 -I tests/stage8_fixture.py OUT_DIR [--no-raw]
"""
import csv
import hashlib
import io
import json
import math
import os
import struct
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import stage8_a0_synthetic as SY            # noqa: E402  (the MAT and .xlsx writers)

TOP = ("Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced "
       "performance investigation/Parallel-connected module experimental campaign/")
COLS = ["Test_Times", "Step_Times", "Step_Index", "Cycle_Index", "VoltageV", "CurrentA",
        "TemperatureC_Cell_1", "TemperatureC_Cell_2", "TemperatureC_Cell_3", "TemperatureC_Cell_4",
        "Ambient_TemperatureC", "CurrentA_Cell_1", "CurrentA_Cell_2", "CurrentA_Cell_3", "CurrentA_Cell_4"]
RAW_HEAD = ["Date_Time", "Test_Time(s)", "Step_Time(s)", "Step_Index", "Cycle_Index", "Voltage(V)", "Current(A)",
            "Charge_Capacity(Ah)", "Discharge_Capacity(Ah)", "Charge_Energy(Wh)", "Discharge_Energy(Wh)",
            "Internal Resistance(Ohm)", "dV/dt(V/s)", "Aux_Voltage(V)_1", "Aux_Voltage(V)_2", "Aux_Voltage(V)_3",
            "Aux_Voltage(V)_4", "Aux_Voltage(V)_5", "Aux_Temperature(\u00a1\u00e6)_1", "Aux_Temperature(\u00a1\u00e6)_2",
            "Aux_Temperature(\u00a1\u00e6)_3", "Aux_Temperature(\u00a1\u00e6)_4", "Aux_Temperature(\u00a1\u00e6)_5"]
STEP_S = {1: 3600.0, 2: 4000.0, 3: 1500.0, 4: 1800.0, 5: 4400.0, 6: 2699.0, 7: 6000.0, 8: 1500.0}
I_DIS, I_CH = 14.55, 6.4667
R_OHM = {0: 0.0054e-3, 1: 1.05e-3, 3: 3.02e-3}
R_C = 1.21e-3
OCV0, OCV_SLOPE, C20 = 4.19, 0.28, 0.35
V_REST = 4.10
RIPPLE = np.array([0.20, -0.12, 0.05, -0.13])  # A; sums to zero, grows through the discharge (no channel flat or saturated)
BUMP, BUMP_S = 0.05, 1200.0                    # a decaying bump on the rise in the third rest's first 1,200 s

FLAG_BOTH = {3: 0.5, 40: 1.5}          # test: amplitude (A) of cell 1's non-closing error; flagged under both
FLAG_1PCT = {9: 0.25}                  # flagged under the 1 % tolerance only (module 1: 0.239 A registered)
CLIPPED = {15}                         # cell 3's channel clipped through the discharge: unusable
DRIFT_ONE = {5}                        # cell 2 drifts 0.2 K over the first rest's last ten minutes
DRIFT_ALL = {11}                       # all four drift 0.2 K: rises flagged, spread settled
AMB_STEP = {17}                        # the ambient steps 0.2 K between the two windows: rises flagged
QUANT = {23}                           # every channel read in steps of 0.1 K through the first rest
UNEVEN = {t for t in range(1, 55) if t % 7 == 0}


def table5():
    rows = []
    with open(os.path.join(ROOT, "inputs", "piombo2024", "table5_test_matrix.csv"), newline="") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            rows.append(r)
    return rows


def calibration():
    out = {}
    with open(os.path.join(ROOT, "results", "stage8_a0_ambient_calibration", "calibration.csv"), newline="") as f:
        for r in csv.DictReader(f):
            out[int(r["sensor"])] = {k: float(r[k]) for k in ("slope_A_per_V", "intercept_A", "ratio_slope_A",
                                                                "ratio_intercept_A", "rms_A")}
    return out


def label_of(r):
    return "M%s_%s_%s_R%s_T%s" % (r["module_no"], r["chemistry"], r["ageing"], r["r_int_mohm"], r["temp_c"])


def folder_of(r, kind):
    return "%s3_Module_level_experiments/%s/%s_cells/%s/R_%s/T_%s/" % (
        TOP, kind, r["chemistry"], r["ageing"], r["r_int_mohm"], r["temp_c"])


def times(t_no):
    """Rows: (time, step index, time within the step) for the eight steps; step k ends exactly STEP_S[k] after it starts."""
    out, t0 = [], 0.0
    for k in range(1, 9):
        L = STEP_S[k]
        if t_no in UNEVEN:
            pts, x, flip = [0.0], 0.0, True
            while x < L:
                x = min(L, x + (4.0 if flip else 6.0))
                flip = not flip
                pts.append(x)
        else:
            n = int(round(L / 5.0))
            pts = list(np.linspace(0.0, L, n + 1)) if abs(n * 5.0 - L) > 1e-9 else [5.0 * j for j in range(n + 1)]
        start = t0 if k == 1 else t0 + 1.0                    # one second between a step's last row and the next's first
        for p in pts:
            out.append((start + p, k, p))
        t0 = start + L
    return out


def ocv_curve(cell):
    off = 0.001 * (sum(ord(c) for c in cell) % 17)
    return OCV0 + off, OCV_SLOPE


def planted(r, rng):
    t_no = int(r["test_no"])
    T, R, chem, aged = int(r["temp_c"]), int(r["r_int_mohm"]), r["chemistry"], r["ageing"] == "Aged" or t_no == 32
    base = {10: 1.2, 25: 0.7, 40: 0.4}[T] + {0: 0.0, 1: 0.1, 3: 0.3}[R] + {"NMC": 0.0, "NCA": 0.05, "Mixed": 0.1}[chem] \
        + (0.08 if r["ageing"] == "Aged" else 0.0)
    three = 0.02 * ([-1, 0, 1][[10, 25, 40].index(T)] * [-1, 0, 1][[0, 1, 3].index(R)] * [-1, 0, 1][["NMC", "NCA", "Mixed"].index(chem)])
    s_target = base + three
    lo = 0.3 + 0.1 * rng.random()
    order = rng.permutation(4)
    a = np.empty(4)
    a[order] = [lo, lo + 0.6 * s_target, lo + 1.3 * s_target, lo + 2.0 * s_target]
    return {"S_target": s_target, "a": a, "b": 0.2 + 0.2 * rng.random(4), "g": 0.05 * rng.random(4),
            "tau": 600.0 + 1400.0 * rng.random(4), "off": rng.normal(0.0, 0.05, 4),
            "w": (lambda x: x / x.sum())(0.2 + 0.1 * rng.random(4)), "beta": (lambda x: x - x.mean())(rng.normal(0, 0.3, 4)),
            "gain": 1.0 + 0.02 * (rng.random() - 0.5), "zero": rng.normal(0.0, 0.05, 4), "aged_any": aged}


def series(r, P):
    t_no = int(r["test_no"])
    rows = times(t_no)
    t = np.array([x[0] for x in rows])
    k = np.array([x[1] for x in rows])
    p = np.array([x[2] for x in rows])
    n = t.size
    start = {s: t[k == s][0] for s in range(1, 9)}
    t_e = t[k == 5][-1]
    theta = np.zeros((n, 4))
    for i in range(4):
        m = (k == 2) | (k == 3)
        theta[m, i] = P["b"][i] * (t[m] - start[2]) / (t[k == 3][-1] - start[2])
        m = k == 4
        theta[m, i] = P["b"][i] * (1.0 - p[m] / STEP_S[4])
        m = k == 5
        theta[m, i] = P["a"][i] * p[m] / STEP_S[5]
        m = k == 6
        theta[m, i] = P["a"][i] * np.exp(-(t[m] - t_e) / P["tau"][i])
        early = m & (t < t_e + BUMP_S)                          # heat still made before the registered window
        theta[early, i] += BUMP * P["a"][i] * (1.0 - (t[early] - t_e) / BUMP_S) ** 2
        m = (k == 7) | (k == 8)
        theta[m, i] = P["g"][i]
    T_lab = float(r["temp_c"])
    t1 = t[k == 1][-1]
    amb = T_lab + 0.3 + 0.5 * np.sin(2 * math.pi * t / 7000.0)
    amb[(k == 1) & (t >= t1 - 1200.0)] = T_lab + 0.3        # steady through the first rest's last twenty minutes
    drift = np.zeros((n, 4))
    w1 = (k == 1) & (t >= t1 - 1200.0)
    if t_no in DRIFT_ONE:
        drift[w1, 1] = 0.2 * (t[w1] - (t1 - 1200.0)) / 600.0
    if t_no in DRIFT_ALL:
        drift[w1, :] = (0.2 * (t[w1] - (t1 - 1200.0)) / 600.0)[:, None]
    if t_no in AMB_STEP:
        amb = amb + np.where((k == 1) & (t > t1 - 600.0), 0.0, 0.2)
    temps = amb[:, None] + P["off"][None, :] + theta + drift
    if t_no in QUANT:
        m1 = k == 1
        temps[m1] = np.round(temps[m1] / 0.1) * 0.1
        amb = amb.copy()
        amb[m1] = np.round(amb[m1] / 0.1) * 0.1
    # currents, positive in discharge
    Im = np.zeros(n)
    Im[k == 5] = I_DIS
    Im[k == 2] = -I_CH
    Im[k == 7] = -I_CH
    for s in (3, 8):
        m = k == s
        Im[m] = -I_CH * np.exp(-p[m] / 600.0)
    Itrue = np.zeros((n, 4))
    m5 = k == 5
    Itrue[m5] = I_DIS * P["w"][None, :] + RIPPLE[None, :] * ((p[m5] / STEP_S[5]) * np.sin(2 * math.pi * p[m5] / 437.0))[:, None]
    for s in (2, 3, 7, 8):
        m = k == s
        Itrue[m] = Im[m, None] * 0.25
    m6 = k == 6
    Itrue[m6] = P["beta"][None, :] * np.exp(-(t[m6] - t_e) / 300.0)[:, None]
    hall = Itrue / P["gain"] + P["zero"][None, :]
    eps = np.zeros(n)
    amp = FLAG_BOTH.get(t_no, FLAG_1PCT.get(t_no, 0.0))
    if amp:
        eps = amp * np.sin(2 * math.pi * t / 200.0)
        hall[:, 0] += eps
    file_I = -hall
    if t_no in CLIPPED:
        file_I[:, 2] = np.maximum(file_I[:, 2], -2.0)
    # module voltage
    V = np.full(n, 3.9)
    V[k == 4] = V_REST
    V[k == 5] = 4.0 - 0.9 * p[k == 5] / STEP_S[5]
    V[k == 1] = 3.6
    V[(k == 2) | (k == 3)] = 4.15
    V[(k == 7) | (k == 8)] = 4.15
    V[k == 6] = 3.3 + 0.1 * p[k == 6] / STEP_S[6]
    return {"t": t, "k": k, "p": p, "theta": theta, "amb": amb, "temps": temps, "Im": Im, "Itrue": Itrue,
            "file_I": file_I, "V": V, "eps": eps}


def tmean(x, t):
    return float(np.trapezoid(x, t) / (t[-1] - t[0]))


def truth_of(r, P, S, cells):
    """What the definitions should give back, computed here from what was planted (not from the files)."""
    t_no = int(r["test_no"])
    t, k, theta = S["t"], S["k"], S["theta"]
    clean = t_no not in DRIFT_ONE | DRIFT_ALL | AMB_STEP | QUANT
    out = {"number": t_no, "label": label_of(r), "settled_rises": t_no not in DRIFT_ONE | DRIFT_ALL | AMB_STEP,
           "settled_spread": t_no not in DRIFT_ONE, "tol_K": 0.1 if t_no in QUANT else 0.05,
           "currents_usable": t_no not in CLIPPED, "flag_registered": t_no in FLAG_BOTH,
           "flag_1pct": t_no in FLAG_BOTH or t_no in FLAG_1PCT, "gain": P["gain"], "tau_s": list(P["tau"]),
           "S_target": P["S_target"], "a": list(P["a"]), "w": list(P["w"]), "zero_A": list(P["zero"])}
    if clean:
        d = k == 5
        Sx = theta.max(axis=1) - theta.min(axis=1)
        cyc = (k >= 2)
        f6 = (k == 6) & (t >= t[k == 6][-1] - 600.0)
        out.update({"S_mean_K": tmean(Sx[d], t[d]), "S_max_K": float(Sx[d].max()), "F_K": tmean(Sx[f6], t[f6]),
                    "cycle_mean_rise_K": [tmean(theta[cyc, i], t[cyc]) for i in range(4)],
                    "discharge_mean_rise_K": [tmean(theta[d, i], t[d]) for i in range(4)]})
    if t_no not in CLIPPED and t_no not in FLAG_BOTH and t_no not in FLAG_1PCT:
        d = k == 5
        I = S["Itrue"][d]
        td = t[d]
        thr = np.array([np.trapezoid(I[:, i], td) / 3600.0 for i in range(4)])
        out["share"] = list(thr / thr.sum())
        out["k"] = P["gain"]
        Rr = R_OHM[int(r["r_int_mohm"])]
        J = np.cumsum(I[:, ::-1], axis=1)[:, ::-1]
        W = S["V"][d][:, None] + 2.0 * Rr * np.cumsum(J, axis=1)
        Vc = W + R_C * I
        heats, q0s = [], []
        for i in range(4):
            u0, sl = ocv_curve(cells[i])
            q0 = (u0 - V_REST) / sl
            z = q0 + np.concatenate([[0.0], np.cumsum(0.5 * (I[1:, i] + I[:-1, i]) * np.diff(td))]) / 3600.0
            U = u0 - sl * z
            heats.append(float(np.trapezoid(I[:, i] * (U - Vc[:, i]), td) / 1e3))
            q0s.append(q0)
        out["heat_kJ"] = heats
        out["Q0_Ah"] = q0s
    return out


def processed_mat(S):
    n = S["t"].size
    cols = []
    vals = {"Test_Times": S["t"], "Step_Times": S["p"], "VoltageV": S["V"], "CurrentA": -S["Im"],
            "Ambient_TemperatureC": S["amb"]}
    for c in COLS:
        if c == "Step_Index":
            cols.append(SY.matrix(6, "", [n, 1], SY.el(2, bytes(int(x) for x in S["k"]))))
        elif c == "Cycle_Index":
            cols.append(SY.matrix(6, "", [n, 1], SY.el(4, struct.pack("<%dH" % n, *([1] * n)))))
        elif c.startswith("TemperatureC_Cell_"):
            cols.append(SY.dbl("", n, 1, S["temps"][:, int(c[-1]) - 1].tolist()))
        elif c.startswith("CurrentA_Cell_"):
            cols.append(SY.dbl("", n, 1, S["file_I"][:, int(c[-1]) - 1].tolist()))
        else:
            cols.append(SY.dbl("", n, 1, np.asarray(vals[c], dtype=float).tolist()))
    names = SY.cell("", [1, 15], [SY.char("", c) for c in COLS])
    one = SY.dbl("", 1, 1, [1.0])
    items = [SY.u8("", b"\0" * 16), SY.matrix(6, "", [0, 0], SY.el(9, b"")), SY.cell("", [1, 15], cols)] + [one] * 4 + \
            [names, SY.struct_("", {"Description": SY.char("", "x")}),
             SY.cell("", [1, 4], [SY.char("", "Position_%d" % i) for i in (1, 2, 3, 4)])]
    fw = SY.opaque("", "FileWrapper__", SY.cell("", [len(items), 1], items))
    top = SY.struct_("Data_processed", {"Data": SY.ref("", 1), "Cells_name": SY.ref("", 2)})
    return SY.mat_file([top], SY.struct_("", {"MCOS": fw}))


def raw_xlsx(S, module, cal):
    n = S["t"].size
    rows = [list(RAW_HEAD)]
    for j in range(n):
        v = {"Date_Time": 45000.0 + S["t"][j] / 86400.0, "Test_Time(s)": float(S["t"][j]), "Step_Time(s)": float(S["p"][j]),
             "Step_Index": float(S["k"][j]), "Cycle_Index": 1.0, "Voltage(V)": float(S["V"][j]),
             "Current(A)": float(-S["Im"][j]), "Aux_Voltage(V)_5": 5.0,
             "Aux_Temperature(\u00a1\u00e6)_5": float(S["amb"][j])}
        for i in range(4):
            c = cal[4 * (module - 1) + i + 1]
            v["Aux_Voltage(V)_%d" % (i + 1)] = float((S["file_I"][j, i] - c["intercept_A"]) / c["slope_A_per_V"])
            v["Aux_Temperature(\u00a1\u00e6)_%d" % (i + 1)] = float(S["temps"][j, i])
        rows.append([v.get(h, 0.0) for h in RAW_HEAD])
    return SY.xlsx([("Global_Info", [["TEST REPORT"]]), ("Data", rows)])


def ocv_mat(cell):
    u0, sl = ocv_curve(cell)
    t = np.arange(0.0, 10.0 * 7300, 10.0)
    I = np.where(np.arange(t.size) < 5, 0.0, -C20)
    q = np.concatenate([[0.0], np.cumsum(0.5 * (np.abs(I[1:]) + np.abs(I[:-1])) * np.diff(t))]) / 3600.0
    first = 5
    qa = q - q[first]
    U = np.where(np.arange(t.size) < first, u0 + 0.02, u0 - sl * qa)
    temp = np.full(t.size, 23.0)
    return SY.mat_file([SY.dbl("TimeData", t.size, 1, t.tolist()), SY.dbl("CurrentData", t.size, 1, I.tolist()),
                        SY.dbl("OCV", t.size, 1, U.tolist()), SY.dbl("TempData", t.size, 1, temp.tolist())])


def cell_folder(cell):
    if cell in ("Y1", "GS3"):
        return TOP + "1_Single_cell_characterisation/Aged_cells/Pseudo_OCV/"
    return TOP + "1_Single_cell_characterisation/%s_cells/Pseudo_OCV/" % ("NMC" if cell.startswith("P") else "NCA")


def build(out_dir, raw=True):
    os.makedirs(out_dir, exist_ok=True)
    cal = calibration()
    rows = table5()
    files, truth, cells_all = [], {"tests": {}}, set()
    for r in rows:
        t_no = int(r["test_no"])
        rng = np.random.default_rng([20261217, t_no])
        cells = [r["pos%d" % i] for i in (1, 2, 3, 4)]
        cells_all.update(cells)
        P = planted(r, rng)
        S = series(r, P)
        lab = label_of(r)
        files.append((folder_of(r, "Processed_data") + lab + ".mat", processed_mat(S)))
        if raw:
            files.append((folder_of(r, "Raw_data") + lab + ".xlsx", raw_xlsx(S, int(r["module_no"]), cal)))
        truth["tests"][lab] = truth_of(r, P, S, cells)
    for c in sorted(cells_all):
        files.append((cell_folder(c) + "OCVDis_%s.mat" % c, ocv_mat(c)))
    z = os.path.join(out_dir, "archive.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files:
            zf.writestr(name, data)
    blob = open(z, "rb").read()
    with open(os.path.join(out_dir, "manifest_files.csv"), "w", newline="") as f:
        f.write("# zip=archive.zip; bytes=%d; sha256=%s; manifest_created=synthetic\n" % (len(blob), hashlib.sha256(blob).hexdigest()))
        w = csv.writer(f)
        w.writerow(["path", "bytes", "sha256"])
        for name, data in sorted(files):
            w.writerow([name, len(data), hashlib.sha256(data).hexdigest()])
    truth["planted"] = {"FLAG_BOTH": sorted(FLAG_BOTH), "FLAG_1PCT": sorted(FLAG_1PCT), "CLIPPED": sorted(CLIPPED),
                        "DRIFT_ONE": sorted(DRIFT_ONE), "DRIFT_ALL": sorted(DRIFT_ALL), "AMB_STEP": sorted(AMB_STEP),
                        "QUANT": sorted(QUANT), "UNEVEN": sorted(UNEVEN), "raw": raw,
                        "S_target_effects": {"T40_10": 0.4 - 1.2, "T25_10": 0.7 - 1.2, "R3_0": 0.3, "R1_0": 0.1,
                                             "NCA_NMC": 0.05, "Mixed_NMC": 0.1, "aged_unaged_by_label": 0.08}}
    with open(os.path.join(out_dir, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    return z


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    p = build(sys.argv[1], raw="--no-raw" not in sys.argv)
    print("wrote", p, os.path.getsize(p), "bytes")
