#!/usr/bin/env python3
"""Stage 8, check V2: the independent recomputation, the part that runs where the archive is (SPEC sections 1 to 6, 8).

Written from verification/stage8/SPEC.md, DECISIONS.md D115 to D131 and predictions_stage8.md alone; it shares no code
with src/stage8/. Standard library, numpy and scipy only (CPython 3.13); nothing is installed.

Usage:
  python -I ind8_laptop.py --archive ZIP --manifest MANIFEST_CSV --out DIR [--workers N]
                           [--table5 CSV] [--calibration CSV]

--table5 and --calibration default to the repository's inputs/piombo2024/table5_test_matrix.csv and
results/stage8_a0_ambient_calibration/calibration.csv, found from this file's place in the repository.

It reads every entry straight from the zip, in memory, after checking the archive's size and SHA-256 against the first
line of the manifest csv and each entry's against the csv's rows (a mismatch: a line starting "STOP:", exit code 3).
A stop of the definitions (SPEC section 2: time decreasing, a step broken, a mean over fewer than two rows) prints a
line starting "STOP:" and exits with code 2.

Writes into --out, derived numbers only (SPEC section 8): laptop.json (everything the workspace part needs),
tests.csv (one row a test), cells.csv (one row a cell a test), raw_check.csv (the check of the currents) and
run.json (versions, hashes, times). No column of the dataset is written.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import platform
import re
import struct
import sys
import time
import zipfile
import zlib
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor

# one thread for the linear algebra in each process: the parts run up to four worker processes, and more
# threads would oversubscribe the machine (set before numpy is imported; an explicit setting is kept)
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
import scipy
import scipy.io
from scipy import stats
from scipy import optimize

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DEFAULT_TABLE5 = os.path.join(ROOT, "inputs", "piombo2024", "table5_test_matrix.csv")
DEFAULT_CAL = os.path.join(ROOT, "results", "stage8_a0_ambient_calibration", "calibration.csv")

COLUMNS = ["Test_Times", "Step_Times", "Step_Index", "Cycle_Index", "VoltageV", "CurrentA",
           "TemperatureC_Cell_1", "TemperatureC_Cell_2", "TemperatureC_Cell_3", "TemperatureC_Cell_4",
           "Ambient_TemperatureC", "CurrentA_Cell_1", "CurrentA_Cell_2", "CurrentA_Cell_3", "CurrentA_Cell_4"]
LABEL = re.compile(r"^M(?P<module>\d)_(?P<chem>NMC|NCA|Mixed)_(?P<age>Aged|Unaged)_R(?P<r>\d)_T(?P<T>\d+)$")

# SPEC 5.4: the interconnection resistance R by the nominal one of the test, and the contact resistance R_c, in ohm
R_LADDER = {0: 0.0054e-3, 1: 1.05e-3, 3: 3.02e-3}
R_CONTACT = 1.21e-3
TOL_K = 0.05            # SPEC 3.2
TIE = 1e-12             # SPEC 3.10
TAU_LO, TAU_HI = 1.0, 1e7   # SPEC 6.2


class Stop(Exception):
    """A stop of the run: code 3 for a manifest mismatch, 2 for a stop of the definitions."""

    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code
        self.msg = msg


# ================================================================================================ the MAT-file reader
# Level 5 MAT-files, from the published format: 128-byte header (text, the subsystem's offset at byte 116, version,
# endian), then data elements of an 8-byte tag (type, bytes) or a 4-byte small tag. miMATRIX (14) holds an array,
# miCOMPRESSED (15) a zlib stream of further elements. A MATLAB table is an opaque object (class 17) whose content is
# in the subsystem: a uint8 array whose bytes are another small MAT stream (8 bytes of header, then elements).
NUMERIC = {1: "<i1", 2: "<u1", 3: "<i2", 4: "<u2", 5: "<i4", 6: "<u4", 7: "<f4", 9: "<f8", 12: "<i8", 13: "<u8",
           16: "<u1", 17: "<u2", 18: "<u4"}
NUM_CLASSES = set(range(6, 16))     # double, single, int8 to uint64


def _tag(buf, pos):
    w0, w1 = struct.unpack_from("<II", buf, pos)
    if w0 >> 16:                                    # small data element: type in the low half, bytes in the high
        n = w0 >> 16
        return w0 & 0xFFFF, buf[pos + 4:pos + 4 + n], pos + 8
    dtype, n = w0, w1
    end = pos + 8 + n
    data = buf[pos + 8:end]
    if dtype != 15:
        end += (-n) % 8
    return dtype, data, end


def _elements(buf):
    """Every data element of a stream, compressed ones opened."""
    out, pos = [], 0
    while pos + 8 <= len(buf):
        dtype, data, pos = _tag(buf, pos)
        if dtype == 15:
            out.extend(_elements(zlib.decompress(data)))
        elif dtype == 14:
            out.append(_matrix(data))
        else:
            out.append({"cls": "raw", "dtype": dtype, "data": data})
    return out


def _numeric(dtype, data):
    if dtype not in NUMERIC:
        raise Stop(2, "unknown MAT data type %d" % dtype)
    return np.frombuffer(data, dtype=NUMERIC[dtype]).astype(np.float64)


def _text(dtype, data):
    if dtype in (4, 17):
        return data.decode("utf-16-le", errors="replace")
    if dtype in (2, 16, 1):
        return data.decode("utf-8", errors="replace")
    if dtype in (6, 18):
        return "".join(chr(c) for c in struct.unpack("<%dI" % (len(data) // 4), data))
    return ""


def _matrix(data):
    """One miMATRIX element's content as a small tree: cell, struct, char, numeric, opaque; others kept as 'other'."""
    if len(data) == 0:
        return {"cls": "empty"}
    pos = 0
    _, flags, pos = _tag(data, pos)
    mclass = struct.unpack_from("<I", flags, 0)[0] & 0xFF
    if mclass == 17:                                  # opaque: name, type system, class name, then one array
        _, name, pos = _tag(data, pos)
        _, tsys, pos = _tag(data, pos)
        _, cname, pos = _tag(data, pos)
        inner = _elements(data[pos:])
        return {"cls": "opaque", "name": name.decode(errors="replace"), "class_name": cname.decode(errors="replace"),
                "children": inner}
    dt, dims_b, pos = _tag(data, pos)
    dims = list(np.frombuffer(dims_b, dtype="<i4")) if dt == 5 else []
    _, name, pos = _tag(data, pos)
    node = {"dims": [int(d) for d in dims], "name": name.decode(errors="replace")}
    count = int(np.prod(dims)) if dims else 0
    if mclass == 1:                                   # cell
        node["cls"] = "cell"
        node["children"] = _elements(data[pos:])[:count] if count else []
    elif mclass in (2, 3):                            # struct, object
        if mclass == 3:
            _, _, pos = _tag(data, pos)
        _, flen, pos = _tag(data, pos)
        flen = struct.unpack("<i", flen[:4])[0]
        _, fnames, pos = _tag(data, pos)
        names = [fnames[i:i + flen].split(b"\0")[0].decode(errors="replace") for i in range(0, len(fnames), flen)] if flen else []
        node["cls"] = "struct"
        node["fields"] = names
        node["children"] = _elements(data[pos:])
    elif mclass == 4:                                 # char
        dtype, payload, pos = _tag(data, pos) if pos + 8 <= len(data) else (4, b"", pos)
        node["cls"] = "char"
        node["text"] = _text(dtype, payload)
    elif mclass in NUM_CLASSES:
        node["cls"] = "numeric"
        if pos + 4 <= len(data):
            dtype, payload, pos = _tag(data, pos)
            node["values"] = _numeric(dtype, payload)
        else:
            node["values"] = np.zeros(0)
    else:
        node["cls"] = "other"
    return node


def subsystem_tree(blob):
    """The subsystem of a MAT-file (header offset at byte 116), parsed; None if the file has none."""
    if len(blob) < 128:
        raise Stop(2, "MAT-file shorter than its header")
    raw_off = blob[116:124]
    if raw_off in (b"\0" * 8, b" " * 8):
        return None
    off = struct.unpack("<q", raw_off)[0]
    if off <= 0 or off >= len(blob):
        return None
    els = _elements(blob[off:])
    if not els or els[0].get("cls") != "numeric":
        raise Stop(2, "the subsystem is not a uint8 array")
    # the uint8 payload, as bytes again (it was read as uint8 values)
    payload = els[0]["values"].astype(np.uint8).tobytes()
    if payload[2:4] != b"IM":
        raise Stop(2, "the subsystem's own header is not little-endian 'IM'")
    return _elements(payload[8:])


def _walk(nodes, out_cells):
    for nd in nodes:
        if not isinstance(nd, dict):
            continue
        if nd.get("cls") == "cell":
            out_cells.append(nd)
        if "children" in nd:
            _walk(nd["children"], out_cells)


def read_table_columns(blob):
    """SPEC 1.2: the table Data's fifteen columns from the subsystem, matched to its fifteen variable names by count
    and length. Returns {name: float64 array}. Stops on anything else."""
    tree = subsystem_tree(blob)
    if tree is None:
        raise Stop(2, "processed file without a subsystem")
    cells = []
    _walk(tree, cells)
    want = set(COLUMNS)
    names_c, cols_c = [], []
    for c in cells:
        ch = c.get("children", [])
        if len(ch) != len(COLUMNS):
            continue
        if all(x.get("cls") == "char" for x in ch):
            txt = [x["text"] for x in ch]
            if set(txt) == want and len(set(txt)) == len(txt):
                names_c.append((c, txt))
        elif all(x.get("cls") == "numeric" for x in ch):
            lens = {x["values"].size for x in ch}
            if len(lens) == 1 and lens.pop() > 0:
                cols_c.append(c)
    if len(names_c) != 1:
        raise Stop(2, "expected one cell of the fifteen variable names, found %d" % len(names_c))
    if len(cols_c) != 1:
        raise Stop(2, "expected one cell of fifteen columns of one length, found %d" % len(cols_c))
    names = names_c[0][1]
    return {nm: np.ascontiguousarray(col["values"], dtype=np.float64) for nm, col in zip(names, cols_c[0]["children"])}


# ================================================================================================ the .xlsx reader
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NSR = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
NSP = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def _col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def read_xlsx_columns(blob, sheet_name, wanted):
    """SPEC 1.4: the sheet's header row and the wanted columns as float arrays (empty cells NaN); standard library."""
    z = zipfile.ZipFile(io.BytesIO(blob))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rid = None
    for s in wb.iter(NS + "sheet"):
        if s.get("name") == sheet_name:
            rid = s.get(NSR + "id")
    if rid is None:
        raise Stop(2, "sheet %r not found" % sheet_name)
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = None
    for r in rels.iter(NSP + "Relationship"):
        if r.get("Id") == rid:
            target = r.get("Target")
    target = target.lstrip("/")
    path = target if target.startswith("xl/") else "xl/" + target
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(NS + "si"):
            shared.append("".join(t.text or "" for t in si.iter(NS + "t")))
    header, cols, idx = None, {w: [] for w in wanted}, {}
    with z.open(path) as f:
        for ev, el in ET.iterparse(f, events=("end",)):
            if el.tag != NS + "row":
                continue
            vals, k = {}, -1
            for c in el.iter(NS + "c"):
                ref = c.get("r")
                k = _col_index(ref) if ref else k + 1
                t = c.get("t")
                v = c.find(NS + "v")
                if t == "s":
                    vals[k] = shared[int(v.text)] if v is not None else None
                elif t == "inlineStr":
                    vals[k] = "".join(x.text or "" for x in c.iter(NS + "t"))
                else:
                    vals[k] = v.text if v is not None else None
            if header is None:
                header = [vals.get(i) for i in range(max(vals) + 1 if vals else 0)]
                for w in wanted:
                    if header.count(w) != 1:
                        raise Stop(2, "raw sheet: column %r found %d times" % (w, header.count(w)))
                    idx[w] = header.index(w)
            else:
                for w in wanted:
                    x = vals.get(idx[w])
                    try:
                        cols[w].append(float(x))
                    except (TypeError, ValueError):
                        cols[w].append(float("nan"))
            el.clear()
    return header, {w: np.array(v, dtype=np.float64) for w, v in cols.items()}


# ================================================================================================ means and windows
def trapz(y, t):
    """Trapezoidal integral of y over t."""
    return float(np.sum((y[1:] + y[:-1]) * np.diff(t)) * 0.5)


def cumtrapz(y, t):
    return np.concatenate([[0.0], np.cumsum((y[1:] + y[:-1]) * np.diff(t) * 0.5)])


def tmean(y, t, what="a mean"):
    """SPEC 2: the time-weighted mean (trapezoid over the rows' times over the last time less the first)."""
    if y.size < 2 or not (t[-1] - t[0] > 0):
        raise Stop(2, "%s over fewer than two rows or zero length in time" % what)
    return trapz(y, t) / (t[-1] - t[0])


def steps_of(step, cyc, t):
    """SPEC 2: step k = rows with Cycle_Index 1 and Step_Index k, each one unbroken run, together every row."""
    if np.any(np.diff(t) < 0):
        raise Stop(2, "test time decreases")
    out, total = {}, 0
    for k in range(1, 9):
        rows = np.nonzero((cyc == 1) & (step == k))[0]
        if rows.size == 0:
            raise Stop(2, "step %d has no row" % k)
        if rows[-1] - rows[0] + 1 != rows.size:
            raise Stop(2, "step %d is not one unbroken run of rows" % k)
        out[k] = slice(int(rows[0]), int(rows[-1]) + 1)
        total += rows.size
    if total != t.size:
        raise Stop(2, "%d rows belong to no step 1 to 8 of cycle 1" % (t.size - total))
    return out


def last10(t, sl):
    """SPEC 2: the rows of the step with t >= t_end - 600 s, as indices."""
    idx = np.arange(sl.start, sl.stop)
    return idx[t[idx] >= t[sl.stop - 1] - 600.0]


def before10(t, sl):
    """SPEC 2: the rows of the step with t_end - 1200 <= t <= t_end - 600."""
    idx = np.arange(sl.start, sl.stop)
    te = t[sl.stop - 1]
    return idx[(t[idx] >= te - 1200.0) & (t[idx] <= te - 600.0)]


def argmax_tie(v):
    """SPEC 3.10: position (1 to 4) of the largest; a tie for the largest within 1e-12 counts as none."""
    if v is None or any(x is None or not math.isfinite(x) for x in v):
        return None
    i = int(np.argmax(v))
    if any(v[j] >= v[i] - TIE for j in range(len(v)) if j != i):
        return None
    return i + 1


def ols_slope(t, y):
    tc = t - t.mean()
    return float(np.sum(tc * (y - y.mean())) / np.sum(tc * tc))


# ================================================================================================ section 3
def temperatures(t, col, st):
    """SPEC 3: rest readings, resolution, tolerance, settled flags, scatter, rises, spreads, means, floor, Eq. 7."""
    T = np.column_stack([col["TemperatureC_Cell_%d" % i] for i in (1, 2, 3, 4)])
    Ta = col["Ambient_TemperatureC"]
    w = last10(t, st[1])
    wb = before10(t, st[1])
    R = [tmean(T[w, i], t[w], "rest reading") for i in range(4)]
    Ra = tmean(Ta[w], t[w], "rest reading")
    # 3.2 resolution step over the whole of step 1, five channels
    steps = []
    s1 = st[1]
    for x in [T[s1, i] for i in range(4)] + [Ta[s1]]:
        d = np.diff(np.unique(x))
        d = d[d > 1e-9]
        steps.append(float(d.min()) if d.size else None)
    found = [s for s in steps if s is not None]
    step = max(found) if found else None
    tol = max(TOL_K, step) if step is not None else TOL_K
    # 3.3 fitted change; 3.4 flags
    fc = [ols_slope(t[w], T[w, i]) * 600.0 for i in range(4)]
    amb_change = tmean(Ta[w], t[w]) - tmean(Ta[wb], t[wb], "the ten minutes before")
    settled_rises = all(abs(x) <= tol + 1e-9 for x in fc) and abs(amb_change) <= tol + 1e-9
    settled_spread = (max(fc) - min(fc)) <= tol + 1e-9
    # 3.5 scatter at rest (population, unweighted)
    scatter = [float(np.std(T[w, i] - Ta[w])) for i in range(4)]
    # 3.6 rises, spreads
    theta = (T - Ta[:, None]) - (np.array(R) - Ra)[None, :]
    S = theta.max(axis=1) - theta.min(axis=1)
    U = T.max(axis=1) - T.min(axis=1)
    d5 = st[5]
    td = t[d5]
    cyc = slice(st[2].start, st[8].stop)
    f6 = last10(t, st[6])
    raw = T - Ta[:, None]

    def eq7(x):
        printed = np.sqrt(np.sum(x * x, axis=1) / 3.0)
        dev = x - x.mean(axis=1, keepdims=True)
        drawn = np.sqrt(np.sum(dev * dev, axis=1) / 3.0)
        return tmean(printed, td), tmean(drawn, td)

    e_p, e_d = eq7(theta[d5])
    e_pu, e_du = eq7(raw[d5])
    c = [tmean(theta[cyc, i], t[cyc], "cycle") for i in range(4)]
    dd = [tmean(theta[d5, i], td, "discharge") for i in range(4)]
    return {
        "rest_C": R, "rest_ambient_C": Ra, "resolution_steps_K": steps, "resolution_step_K": step, "tol_K": tol,
        "fitted_change_K": fc, "ambient_change_K": amb_change, "settled_rises": bool(settled_rises),
        "settled_spread": bool(settled_spread), "scatter_K": scatter,
        "S_mean_K": tmean(S[d5], td), "S_max_K": float(S[d5].max()), "U_mean_K": tmean(U[d5], td),
        "U_max_K": float(U[d5].max()), "F_K": tmean(S[f6], t[f6], "rest floor"),
        "eq7_printed_K": e_p, "eq7_drawn_K": e_d, "eq7_printed_uncorrected_K": e_pu, "eq7_drawn_uncorrected_K": e_du,
        "cycle_mean_rise_K": c, "discharge_mean_rise_K": dd,
        "warmest": argmax_tie(c), "warmest_discharge": argmax_tie(dd),
        "ambient_discharge_mean_C": tmean(Ta[d5], td), "theta": theta,
    }


# ================================================================================================ section 4
def currents(t, col, st, module, cal):
    """SPEC 4: signs, zeros, k, residual, closures, tolerances, flags, usability, throughputs, shares, settling."""
    Im = -col["CurrentA"]
    F = np.column_stack([col["CurrentA_Cell_%d" % i] for i in (1, 2, 3, 4)])     # the file's values
    I = -F
    w = last10(t, st[1])
    zero = np.array([tmean(I[w, i], t[w], "zero") for i in range(4)])
    Ip = I - zero[None, :]
    d5 = st[5]
    td = t[d5]
    Imd, Ipd = Im[d5], Ip[d5]
    Ssum = Ipd.sum(axis=1)
    k = float(np.sum(Imd * Ssum) / np.sum(Ssum * Ssum))
    r = float(np.sqrt(np.mean((k * Ssum - Imd) ** 2)))
    before = float(np.sqrt(np.mean((I[d5].sum(axis=1) - Imd) ** 2)))
    after = float(np.sqrt(np.mean((Ssum - Imd) ** 2)))
    sensors = [4 * (module - 1) + i for i in (1, 2, 3, 4)]
    tol_reg = 3.0 * math.sqrt(sum(cal[s]["rms_A"] ** 2 for s in sensors))
    Im_mean = tmean(Imd, td, "module current")
    tol_1 = 0.01 * abs(Im_mean)
    flag_reg, flag_1 = bool(r > tol_reg), bool(r > tol_1)
    # 4.5 flat or saturated, on the file's values
    flat, sat = [], []
    for i in range(4):
        sd_dis = float(np.std(F[d5, i]))
        sd_rest = float(np.std(F[w, i]))
        flat.append(bool(sd_dis <= sd_rest))
        hi, lo = F[:, i].max(), F[:, i].min()
        n_at = int(np.sum((F[d5, i] == hi) | (F[d5, i] == lo)))
        sat.append(bool(n_at >= 0.1 * F[d5, i].size))
    usable = not (any(flat) or any(sat))
    out = {"Im": Im, "Ip": Ip, "zero_A": zero.tolist(), "k": k, "residual_rms_A": r, "closure_before_A": before,
           "closure_after_A": after, "tol_registered_A": tol_reg, "tol_1pct_A": tol_1, "flag_registered": flag_reg,
           "flag_1pct": flag_1, "usable": bool(usable), "flat": flat, "saturated": sat, "Im_discharge_mean_A": Im_mean,
           "sd_discharge": [float(np.std(F[d5, i])) for i in range(4)], "sd_rest": [float(np.std(F[w, i])) for i in range(4)]}
    if not usable:
        out.update({"throughput_Ah": [None] * 4, "share_measured": [None] * 4, "share_scaled": [None] * 4,
                    "share_registered": [None] * 4, "share_1pct": [None] * 4, "share_spread_registered": None,
                    "share_spread_1pct": None, "largest_carrier_registered": None, "largest_carrier_1pct": None,
                    "settle_s": [None] * 4})
        return out
    thr = np.array([trapz(k * Ipd[:, i], td) / 3600.0 for i in range(4)])
    share_m = thr / thr.sum()
    scaled = Ipd * (Imd / Ssum)[:, None]
    thr_s = np.array([trapz(scaled[:, i], td) / 3600.0 for i in range(4)])
    share_s = thr_s / thr_s.sum()
    sh_reg = share_s if flag_reg else share_m
    sh_1 = share_s if flag_1 else share_m
    # 4.8 settling, after the discharge's last row
    te = t[d5.stop - 1]
    s6 = st[6]
    settle = []
    for i in range(4):
        thr_i = 0.1 * tmean(np.abs(Ipd[:, i]), td)
        below = np.abs(Ip[s6, i]) < thr_i
        if not below[-1]:
            settle.append(None)
            continue
        bad = np.nonzero(~below)[0]
        first = int(bad[-1]) + 1 if bad.size else 0
        settle.append(float(t[s6][first] - te))
    out.update({"throughput_Ah": thr.tolist(), "share_measured": share_m.tolist(), "share_scaled": share_s.tolist(),
                "share_registered": sh_reg.tolist(), "share_1pct": sh_1.tolist(),
                "share_spread_registered": float(sh_reg.max() - sh_reg.min()),
                "share_spread_1pct": float(sh_1.max() - sh_1.min()),
                "largest_carrier_registered": argmax_tie(sh_reg.tolist()),
                "largest_carrier_1pct": argmax_tie(sh_1.tolist()), "settle_s": settle})
    return out


# ================================================================================================ section 5
def ocv_curve(T, I, U):
    """SPEC 5.1: the C/20 discharge's rows, Q from its first row in Ah, rows whose Q does not exceed the last kept
    row's dropped."""
    T, I, U = (np.asarray(x, dtype=np.float64).ravel() for x in (T, I, U))
    a = np.abs(I)
    sel = a > 0.5 * np.median(a)
    first = int(np.argmax(sel))
    Qall = cumtrapz(a[first:], T[first:]) / 3600.0           # integrated over every row from the first such row
    rows = np.nonzero(sel)[0]
    contiguous = bool(rows[-1] - rows[0] + 1 == rows.size)
    Q, Uc = Qall[rows - first], U[rows]
    keep = [0]
    for j in range(1, Q.size):
        if Q[j] > Q[keep[-1]]:
            keep.append(j)
    keep = np.array(keep)
    return {"Q": Q[keep], "U": Uc[keep], "contiguous": contiguous, "rows": int(rows.size), "kept": int(keep.size)}


def start_charge(curve, v_rest):
    """SPEC 5.2: Q0 from the module's voltage at rest."""
    Q, U = curve["Q"], curve["U"]
    if v_rest >= U[0]:
        return 0.0
    if np.all(v_rest < U):
        return float(Q[-1])
    k = int(np.argmax(U <= v_rest))
    return float(Q[k - 1] + (v_rest - U[k - 1]) * (Q[k] - Q[k - 1]) / (U[k] - U[k - 1]))


def heats(t, col, st, cur, curves, r_mohm):
    """SPEC 5.2 to 5.6, computed for every test with usable currents; the workspace keeps those not flagged under the
    registered tolerance (SPEC 5, first paragraph)."""
    w4 = last10(t, st[4])
    v_rest = tmean(col["VoltageV"][w4], t[w4], "second rest")
    d5 = st[5]
    td = t[d5]
    I = cur["k"] * cur["Ip"][d5]                    # I_i = k I'_i
    Vm = col["VoltageV"][d5]
    R = R_LADDER[r_mohm]
    J = np.cumsum(I[:, ::-1], axis=1)[:, ::-1]       # J_k = I_k + ... + I_4
    W = Vm[:, None] + 2.0 * R * np.cumsum(J, axis=1)
    Vk = W + R_CONTACT * I
    dur = td[-1] - td[0]
    res = {"Q0_Ah": [], "heat_kJ": [], "heat_Vm_kJ": [], "heat_contact_kJ": [], "heat_full_kJ": [], "heat_W": [],
           "held_rows": [], "held_rows_full": [], "curve_contiguous": [], "curve_rows": []}
    for i in range(4):
        cv = curves[i]
        q0 = start_charge(cv, v_rest)
        z = q0 + cumtrapz(I[:, i], td) / 3600.0
        Ui = np.interp(z, cv["Q"], cv["U"])
        held = int(np.sum(z < cv["Q"][0]) + np.sum(z > cv["Q"][-1]))
        E = trapz(I[:, i] * (Ui - Vk[:, i]), td) / 1e3
        E_vm = trapz(I[:, i] * (Ui - Vm), td) / 1e3
        E_c = E + trapz(R_CONTACT * I[:, i] ** 2, td) / 1e3
        zf = cumtrapz(I[:, i], td) / 3600.0
        Uf = np.interp(zf, cv["Q"], cv["U"])
        E_f = trapz(I[:, i] * (Uf - Vk[:, i]), td) / 1e3
        res["Q0_Ah"].append(q0)
        res["heat_kJ"].append(E)
        res["heat_Vm_kJ"].append(E_vm)
        res["heat_contact_kJ"].append(E_c)
        res["heat_full_kJ"].append(E_f)
        res["heat_W"].append(E * 1e3 / dur)
        res["held_rows"].append(held)
        res["held_rows_full"].append(int(np.sum(zf < cv["Q"][0]) + np.sum(zf > cv["Q"][-1])))
        res["curve_contiguous"].append(cv["contiguous"])
        res["curve_rows"].append(cv["kept"])
    res["largest_heat"] = argmax_tie(res["heat_kJ"])
    res["V_rest_V"] = v_rest
    return res


def v_rest_only(t, col, st):
    w4 = last10(t, st[4])
    return tmean(col["VoltageV"][w4], t[w4], "second rest")


# ================================================================================================ section 6
def _profile(s, y, tau, free):
    e = np.exp(-s / tau)
    if free:
        X = np.column_stack([e, np.ones_like(e)])
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        r = y - X @ beta
        return float(beta[0]), float(beta[1]), r, e
    ee = float(e @ e)
    A = float(e @ y) / ee if ee > 0 else 0.0
    return A, 0.0, y - A * e, e


def exp_fit(t, y, free):
    """SPEC 6.2 to 6.4: theta = A exp(-(t - t_w)/tau) (+ c), A (and c) at their least-squares values for each tau,
    the global minimum over tau in [1 s, 1e7 s] of the sum of squares: a log-spaced grid of 4001 points finds the
    basin, then the root of the derivative (A sum r e s, with A and c optimal) is found by brentq to a relative
    precision below 1e-12. Reported only if A > 0 and tau lies more than 1e-6 relative inside the bounds."""
    s = t - t[0]
    grid = np.exp(np.linspace(math.log(TAU_LO), math.log(TAU_HI), 4001))
    ssr = np.array([float(np.sum(_profile(s, y, g, free)[2] ** 2)) for g in grid])
    kmin = int(np.argmin(ssr))

    def g(tau):
        A, c, r, e = _profile(s, y, tau, free)
        return float(np.sum(r * e * s))

    tau = float(grid[kmin])
    for a, b in ((kmin - 1, kmin), (kmin, kmin + 1)):
        if a < 0 or b >= grid.size:
            continue
        ga, gb = g(grid[a]), g(grid[b])
        if ga == 0.0:
            tau = float(grid[a])
            break
        if gb == 0.0:
            tau = float(grid[b])
            break
        if (ga > 0) != (gb > 0):
            cand = optimize.brentq(g, grid[a], grid[b], xtol=1e-300, rtol=1e-14, maxiter=500)
            if float(np.sum(_profile(s, y, cand, free)[2] ** 2)) <= ssr[kmin] * (1 + 1e-12) + 1e-300:
                tau = float(cand)
                break
    A, c, r, e = _profile(s, y, tau, free)
    inside = tau > TAU_LO * (1 + 1e-6) and tau < TAU_HI * (1 - 1e-6)
    out = {"tau_s": None, "lo_s": None, "hi_s": None, "half_s": None, "A": A, "c": c, "tau_at_min_s": tau,
           "n": int(y.size), "inside": bool(inside)}
    if not (A > 0 and inside):
        return out
    p = 3 if free else 2
    n = y.size
    cols = [e, A * e * s / tau ** 2] + ([np.ones_like(e)] if free else [])
    Jm = np.column_stack(cols)
    s2 = float(r @ r) / (n - p)
    try:
        cov = s2 * np.linalg.inv(Jm.T @ Jm)
        half = float(stats.t.ppf(0.975, n - p) * math.sqrt(max(cov[1, 1], 0.0)))
    except np.linalg.LinAlgError:
        half = None
    out.update({"tau_s": tau, "half_s": half, "lo_s": None if half is None else tau - half,
                "hi_s": None if half is None else tau + half})
    return out


def cooling(t, theta, st):
    """SPEC 6.1 to 6.5 (all but h, which the workspace computes): three fits for each cell, and the disagreement flag."""
    te = t[st[5].stop - 1]
    idx6 = np.arange(st[6].start, st[6].stop)
    res = []
    for i in range(4):
        fits = {}
        for name, start, free in (("reg", 1200.0, False), ("free", 1200.0, True), ("600", 600.0, False)):
            w = idx6[t[idx6] >= te + start]
            if w.size < (4 if free else 3):
                fits[name] = {"tau_s": None, "lo_s": None, "hi_s": None, "half_s": None}
                continue
            fits[name] = exp_fit(t[w], theta[w, i], free)
        pairs = [("reg", "free"), ("reg", "600"), ("free", "600")]
        verdicts = []
        for a, b in pairs:
            fa, fb = fits[a], fits[b]
            if fa["tau_s"] is None or fb["tau_s"] is None or fa["half_s"] is None or fb["half_s"] is None:
                continue
            verdicts.append(abs(fa["tau_s"] - fb["tau_s"]) > fa["half_s"] + fb["half_s"])
        res.append({"tau_s": fits["reg"]["tau_s"], "tau_lo_s": fits["reg"]["lo_s"], "tau_hi_s": fits["reg"]["hi_s"],
                    "tau_free_s": fits["free"]["tau_s"], "tau_free_lo_s": fits["free"]["lo_s"],
                    "tau_free_hi_s": fits["free"]["hi_s"], "tau_600_s": fits["600"]["tau_s"],
                    "tau_600_lo_s": fits["600"]["lo_s"], "tau_600_hi_s": fits["600"]["hi_s"],
                    "fits_disagree": (any(verdicts) if verdicts else None), "fit_pairs_compared": len(verdicts)})
    return res


# ================================================================================================ section 8
def raw_check(t, col, raw_blob, module, cal):
    """SPEC 8: the currents' check against the raw Hall voltages, both forms, both signs, every cell and channel."""
    wanted = ["Test_Time(s)"] + ["Aux_Voltage(V)_%d" % j for j in (1, 2, 3, 4, 5)]
    header, rc = read_xlsx_columns(raw_blob, "Data", wanted)
    tr = rc["Test_Time(s)"]
    out = {"raw_rows": int(tr.size), "processed_rows": int(t.size), "rms": {}}
    if tr.size != t.size:
        out["status"] = "row count differs: raw %d, processed %d" % (tr.size, t.size)
        return out
    dt = float(np.nanmax(np.abs(tr - t))) if tr.size else 0.0
    if not (dt <= 1e-6) or np.any(np.isnan(tr)):
        out["status"] = "test times differ by up to %r s" % dt
        return out
    out["status"] = "ok"
    v5 = rc["Aux_Voltage(V)_5"]
    for i in (1, 2, 3, 4):
        s = cal[4 * (module - 1) + i]
        target = col["CurrentA_Cell_%d" % i]
        for j in (1, 2, 3, 4):
            v = rc["Aux_Voltage(V)_%d" % j]
            forms = {"line": s["slope_A_per_V"] * v + s["intercept_A"],
                     "ratio": s["ratio_slope_A"] * (v / v5) + s["ratio_intercept_A"]}
            for form, conv in forms.items():
                for sign, sg in (("plus", 1.0), ("minus", -1.0)):
                    out["rms"]["%d/%d/%s/%s" % (i, j, form, sign)] = float(np.sqrt(np.mean((sg * conv - target) ** 2)))
    return out


# ================================================================================================ the run
def read_entry(zf, name, manifest):
    """Read an entry into memory and check its size and SHA-256 against the manifest (SPEC 1.1)."""
    if name not in manifest:
        raise Stop(3, "entry not in the manifest: %s" % name)
    data = zf.read(name)
    nbytes, sha = manifest[name]
    if len(data) != nbytes or hashlib.sha256(data).hexdigest() != sha:
        raise Stop(3, "entry differs from the manifest: %s" % name)
    return data


def finite(x):
    if x is None:
        return None
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    x = float(x)
    return x if math.isfinite(x) else None


def one_test(job):
    """Everything of sections 3 to 6 and 8 for one test. Runs in a worker; returns derived numbers only."""
    try:
        with zipfile.ZipFile(job["archive"]) as zf:
            blob = read_entry(zf, job["processed"], job["manifest"])
            raw_blob = read_entry(zf, job["raw"], job["manifest"]) if job["raw"] else None
        col = read_table_columns(blob)
        t = col["Test_Times"]
        st = steps_of(col["Step_Index"], col["Cycle_Index"], t)
        tem = temperatures(t, col, st)
        cur = currents(t, col, st, job["module"], job["cal"])
        theta = tem.pop("theta")
        cool = cooling(t, theta, st)
        curves = [job["curves"][c] for c in job["cells"]]
        heat = heats(t, col, st, cur, curves, job["r_mohm"]) if cur["usable"] else None
        rc = raw_check(t, col, raw_blob, job["module"], job["cal"]) if raw_blob is not None else {"status": "no raw file"}
        d5 = st[5]
        res = {"label": job["label"], "number": job["number"], "module": job["module"], "chemistry": job["chemistry"],
               "ageing": job["ageing"], "r_mohm": job["r_mohm"], "temp_c": job["temp_c"], "cells": job["cells"],
               "rows": int(t.size), "steps": {str(k): [int(v.start), int(v.stop)] for k, v in st.items()},
               "t_start_discharge_s": float(t[d5.start]), "t_end_discharge_s": float(t[d5.stop - 1]),
               "V_rest_V": v_rest_only(t, col, st), "temperatures": tem,
               "currents": {k: v for k, v in cur.items() if k not in ("Im", "Ip")},
               "heats": heat, "cooling": cool, "raw_check": rc}
        return {"ok": True, "result": res}
    except Stop as e:
        return {"ok": False, "code": e.code, "msg": "%s: %s" % (job["label"], e.msg)}


def load_manifest(path):
    with open(path, newline="", encoding="utf-8") as f:
        first = f.readline()
        m_b, m_h = re.search(r"bytes=(\d+)", first), re.search(r"sha256=([0-9a-fA-F]{64})", first)
        if not first.startswith("#") or not m_b or not m_h:
            raise Stop(3, "the manifest's first line does not give the archive's bytes and sha256")
        rows = {}
        for r in csv.DictReader(f):
            rows[r["path"]] = (int(r["bytes"]), r["sha256"].lower())
    return int(m_b.group(1)), m_h.group(1).lower(), rows


def load_table5(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            rows.append(r)
    return rows


def load_cal(path):
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[int(r["sensor"])] = {k: float(r[k]) for k in ("slope_A_per_V", "intercept_A", "ratio_slope_A",
                                                               "ratio_intercept_A", "rms_A")}
    if sorted(out) != list(range(1, 9)):
        raise Stop(2, "calibration.csv does not hold sensors 1 to 8")
    return out


def sha_file(path):
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
            n += len(chunk)
    return n, h.hexdigest()


def plain(x):
    """JSON-safe: numpy to Python, non-finite to null."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, np.ndarray):
        return [plain(v) for v in x.tolist()]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if math.isfinite(float(x)) else None
    return x


def run(args):
    t0 = time.time()
    # SPEC 1.1: the archive against the manifest's first line
    z_bytes, z_sha, manifest = load_manifest(args.manifest)
    n, h = sha_file(args.archive)
    if n != z_bytes or h != z_sha:
        raise Stop(3, "the archive differs from the manifest: %d bytes, sha256 %s" % (n, h))
    table5 = load_table5(args.table5)
    cal = load_cal(args.calibration)
    with zipfile.ZipFile(args.archive) as zf:
        names = [x for x in zf.namelist() if not x.endswith("/")]
        for x in names:
            if x not in manifest:
                raise Stop(3, "entry not in the manifest: %s" % x)
        processed = [x for x in names if "/Processed_data/" in x and x.endswith(".mat") and "3_Module_level" in x]
        raws = [x for x in names if "/Raw_data/" in x and x.endswith(".xlsx") and "3_Module_level" in x]
        ocv = [x for x in names if re.search(r"(^|/)OCVDis_[^/]+\.mat$", x) and "1_Single_cell" in x]
        # the 39 C/20 curves (SPEC 1.3), read with scipy.io.loadmat from the bytes
        curves, curve_info = {}, {}
        for x in sorted(ocv):
            cell = re.search(r"OCVDis_([^/]+)\.mat$", x).group(1)
            if cell in curves:
                raise Stop(2, "two OCVDis files for cell %s" % cell)
            m = scipy.io.loadmat(io.BytesIO(read_entry(zf, x, manifest)))
            cv = ocv_curve(m["TimeData"], m["CurrentData"], m["OCV"])
            curves[cell] = cv
            curve_info[cell] = {"entry": x, "rows_kept": cv["kept"], "contiguous": cv["contiguous"],
                                "Q_end_Ah": float(cv["Q"][-1]), "U_first_V": float(cv["U"][0]), "U_last_V": float(cv["U"][-1])}
    # SPEC 1.2: the 54 processed files matched to Table 5 by their labels
    jobs, used = [], set()
    raw_by_label = {os.path.basename(x)[:-5]: x for x in raws}
    if len(processed) != 54:
        raise Stop(2, "expected 54 processed module files, found %d" % len(processed))
    for x in sorted(processed):
        lab = os.path.basename(x)[:-4]
        m = LABEL.match(lab)
        if not m:
            raise Stop(2, "unexpected processed file name: %s" % lab)
        hit = [r for r in table5 if int(r["module_no"]) == int(m["module"]) and r["chemistry"] == m["chem"]
               and r["ageing"] == m["age"] and int(r["r_int_mohm"]) == int(m["r"]) and int(r["temp_c"]) == int(m["T"])]
        if len(hit) != 1 or hit[0]["test_no"] in used:
            raise Stop(2, "%s matches %d rows of Table 5" % (lab, len(hit)))
        r = hit[0]
        used.add(r["test_no"])
        cells = [r["pos%d" % i] for i in (1, 2, 3, 4)]
        for c in cells:
            if c not in curves:
                raise Stop(2, "no OCVDis file for cell %s" % c)
        entries = [x] + ([raw_by_label[lab]] if lab in raw_by_label else [])
        jobs.append({"archive": args.archive, "manifest": {e: manifest[e] for e in entries}, "processed": x,
                     "raw": raw_by_label.get(lab), "label": lab, "number": int(r["test_no"]), "module": int(r["module_no"]),
                     "chemistry": r["chemistry"], "ageing": r["ageing"], "r_mohm": int(r["r_int_mohm"]),
                     "temp_c": int(r["temp_c"]), "cells": cells, "cal": cal,
                     "curves": {c: curves[c] for c in cells}})
    if len(used) != 54:
        raise Stop(2, "Table 5's 54 tests are not all matched")
    workers = max(1, min(4, args.workers))
    if workers == 1:
        results = [one_test(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(one_test, jobs))
    bad = [r for r in results if not r["ok"]]
    if bad:
        code = 3 if any(r["code"] == 3 for r in bad) else 2
        raise Stop(code, "; ".join(r["msg"] for r in bad))
    tests = {r["result"]["label"]: r["result"] for r in results}
    out = {"meta": {"spec": "verification/stage8/SPEC.md", "archive_bytes": n, "archive_sha256": h,
                    "table5_sha256": sha_file(args.table5)[1], "calibration_sha256": sha_file(args.calibration)[1],
                    "raw_files": len(raws), "raw_present": len(raws) > 0, "processed_files": len(processed),
                    "ocv_files": len(ocv), "python": platform.python_version(), "numpy": np.__version__,
                    "scipy": scipy.__version__, "workers": workers},
           "curves": curve_info, "tests": tests}
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "laptop.json"), "w") as f:
        json.dump(plain(out), f, indent=0, sort_keys=True)
    write_csvs(args.out, tests)
    meta = dict(out["meta"])
    meta["seconds"] = round(time.time() - t0, 3)
    with open(os.path.join(args.out, "run.json"), "w") as f:
        json.dump(plain(meta), f, indent=1, sort_keys=True)
    return meta


def write_csvs(outdir, tests):
    """SPEC 8: one row a test, one row a cell a test, the raw check."""
    order = sorted(tests.values(), key=lambda r: r["number"])
    tkeys = ["settled_rises", "settled_spread", "tol_K", "resolution_step_K", "ambient_change_K", "S_mean_K", "S_max_K",
             "U_mean_K", "U_max_K", "F_K", "eq7_printed_K", "eq7_drawn_K", "eq7_printed_uncorrected_K",
             "eq7_drawn_uncorrected_K", "warmest", "warmest_discharge"]
    ckeys = ["usable", "k", "residual_rms_A", "closure_before_A", "closure_after_A", "tol_registered_A", "tol_1pct_A",
             "flag_registered", "flag_1pct", "share_spread_registered", "share_spread_1pct", "largest_carrier_registered",
             "largest_carrier_1pct"]
    with open(os.path.join(outdir, "tests.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["number", "label", "rows", "V_rest_V"] + tkeys + ["currents_" + k for k in ckeys] + ["largest_heat", "raw_check"])
        for r in order:
            h = r["heats"]
            w.writerow([r["number"], r["label"], r["rows"], fmt(r["V_rest_V"])] +[fmt(r["temperatures"][k]) for k in tkeys]
                       + [fmt(r["currents"][k]) for k in ckeys] + [fmt(h["largest_heat"] if h else None), r["raw_check"]["status"]])
    per_cell_t = ["rest_C", "fitted_change_K", "scatter_K", "cycle_mean_rise_K", "discharge_mean_rise_K"]
    per_cell_c = ["zero_A", "throughput_Ah", "share_registered", "share_1pct", "settle_s"]
    per_cell_h = ["Q0_Ah", "heat_kJ", "heat_Vm_kJ", "heat_contact_kJ", "heat_full_kJ", "heat_W", "held_rows"]
    per_cell_f = ["tau_s", "tau_lo_s", "tau_hi_s", "tau_free_s", "tau_600_s", "fits_disagree"]
    with open(os.path.join(outdir, "cells.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["number", "label", "position", "cell"] + per_cell_t + per_cell_c + per_cell_h + per_cell_f)
        for r in order:
            for i in range(4):
                h = r["heats"]
                w.writerow([r["number"], r["label"], i + 1, r["cells"][i]]
                           + [fmt(r["temperatures"][k][i]) for k in per_cell_t]
                           + [fmt(r["currents"][k][i]) for k in per_cell_c]
                           + [fmt(h[k][i] if h else None) for k in per_cell_h]
                           + [fmt(r["cooling"][i][k]) for k in per_cell_f])
    with open(os.path.join(outdir, "raw_check.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["number", "label", "status", "cell", "raw_channel", "form", "sign", "rms_A"])
        for r in order:
            rc = r["raw_check"]
            if not rc.get("rms"):
                w.writerow([r["number"], r["label"], rc["status"], "", "", "", "", ""])
                continue
            for key, v in sorted(rc["rms"].items()):
                i, j, form, sign = key.split("/")
                w.writerow([r["number"], r["label"], rc["status"], i, j, form, sign, fmt(v)])


def fmt(x):
    if x is None:
        return ""
    if isinstance(x, (bool, np.bool_)):
        return str(bool(x))
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    return repr(float(x))


def main():
    ap = argparse.ArgumentParser(description="Stage 8 V2, the part that runs where the archive is")
    ap.add_argument("--archive", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--table5", default=DEFAULT_TABLE5)
    ap.add_argument("--calibration", default=DEFAULT_CAL)
    args = ap.parse_args()
    try:
        meta = run(args)
    except Stop as e:
        print("STOP: " + e.msg, flush=True)
        sys.exit(e.code)
    print("done: %d processed files, %d raw files, %.1f s" % (meta["processed_files"], meta["raw_files"], meta["seconds"]))


if __name__ == "__main__":
    main()
