#!/usr/bin/env python3
"""Stage 7: what Parts A to C share. The cells, their set points and roles (inputs/naylor2024/a0/setpoints.csv, D101),
the reader of the three processed files the analysis reads with its check V1 (D99 (2), D101 (3), D108), and small
helpers. Imported by s7_analysis.py, s7_partB.py, s7_partC.py, s7_score.py and s7_figure.py; nothing here is run alone.

The reader opens `Cell_Capacity_Loss_Data.mat` (`output_data_cell.<pack>.closs01C`), `Ah_Throughput.mat`
(`throughput_tot_cumsum`, `throughput_dch_cumsum`) and `Ah_Break.mat` (for V1 only), each only after its size and
SHA-256 equal the values recorded in Part A0 (`inputs/naylor2024/a0/structure.json`, the same as MANIFEST.md).
"""
import csv, hashlib, json, math, os, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
RESULTS = os.path.join(ROOT, "results")
A0 = os.path.join(ROOT, "inputs", "naylor2024", "a0")

SEED = 20261207                       # D103 (2): default_rng([SEED, k]), k fixed per group of quantities
N_BOOT = 100_000                      # D103 (2)
N_CHECKS = 17                         # checks k = 0 to 16 at cycle 125 k (D101 (2))
CYC_PER_CHECK = 125
N_CYC = 2000
FILES = ("Cell_Capacity_Loss_Data.mat", "Ah_Throughput.mat", "Ah_Break.mat")
T975_3 = None                         # filled lazily: the t quantile with 3 degrees of freedom (D103 (3))


def t975(df):
    from scipy import stats
    return float(stats.t.ppf(0.975, df))


def path(*p):
    return os.path.join(ROOT, *p)


def cells():
    """The twelve cells in the order of setpoints.csv (pack 1 B1, pack 1 B2, ..., pack 6 B2), with their set points."""
    rows = list(csv.DictReader(open(os.path.join(A0, "setpoints.csv"))))
    out = []
    for r in rows:
        out.append({"pair": int(r["pair"]), "folder": r["pack_folder"], "pack": r["pack"], "position": r["position"],
                    "cell": r["cell"], "T": float(r["set_point_C"]), "T_code": float(r["set_point_code_C"]),
                    "gradient": float(r["gradient_K"]), "pack_mean": float(r["pack_mean_C"]), "role": r["role"],
                    "col": 1 if r["position"] == "B1" else 2})
    if len(out) != 12 or any(c["T"] != c["T_code"] for c in out):
        raise SystemExit("setpoints.csv: twelve cells with Table 1 and the code agreeing expected")
    return out


def packs(cl):
    """Pack folder -> {'B1': index, 'B2': index} into the cell list, in pack order."""
    out = {}
    for i, c in enumerate(cl):
        out.setdefault(c["folder"], {})[c["position"]] = i
    return out


def pack_roles(cl):
    """The uniform packs by set point and the held-apart packs with their warm and cool cells (D101 (1))."""
    pk = packs(cl)
    uni, held = {}, []
    for folder, ix in pk.items():
        a, b = cl[ix["B1"]], cl[ix["B2"]]
        if a["T"] == b["T"]:
            uni[a["T"]] = {"folder": folder, "pack": a["pack"], "B1": ix["B1"], "B2": ix["B2"]}
        else:
            w, c = (ix["B1"], ix["B2"]) if a["T"] > b["T"] else (ix["B2"], ix["B1"])
            held.append({"folder": folder, "pack": a["pack"], "warm": w, "cool": c,
                         "dT": cl[w]["T"] - cl[c]["T"], "gradient": a["gradient"]})
    if sorted(uni) != [20.0, 32.5, 45.0] or len(held) != 3:
        raise SystemExit("three uniform packs at 20, 32.5 and 45 C and three held-apart packs expected")
    order = {"P32.5/+25.0": 0, "P32.5/-25.0": 1, "P32.5/-12.5": 2}
    held.sort(key=lambda h: order[h["pack"]])
    return uni, held


def expected_files():
    """Size and SHA-256 of each file as Part A0 recorded them (structure.json), cross-checked against MANIFEST.md."""
    s = json.load(open(os.path.join(A0, "structure.json")))
    man = open(path("inputs", "naylor2024", "MANIFEST.md")).read()
    out = {}
    for f in s["files"]:
        if f["file"] in FILES:
            if f["sha256"] not in man or f"{f['bytes']:,}" not in man:
                raise SystemExit(f"{f['file']}: structure.json and MANIFEST.md disagree")
            out[f["file"]] = {"bytes": f["bytes"], "sha256": f["sha256"]}
    if sorted(out) != sorted(FILES):
        raise SystemExit("an expected file is missing from structure.json")
    return out


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


AH_TOL = 1e-9          # Ah: V1's tolerance on Ah_Break (D108) and, after D111, on a throughput step


class Stop(SystemExit):
    pass


def _matrix(x, shape, what):
    a = np.asarray(x, dtype=float)
    if a.shape != shape:
        raise Stop(f"V1: {what} has shape {a.shape}, expected {shape}")
    return a


def read(data_dir, expected=None):
    """Read the three files after checking each against `expected` (default: Part A0's record). Returns the per-cell
    arrays and the V1 record; any failed check raises Stop with its reason (D108 V1)."""
    import scipy.io as sio
    cl = cells()
    expected = expected if expected is not None else expected_files()
    v1 = {"files": {}, "packs": {}}
    for name in FILES:
        p = os.path.join(data_dir, name)
        if not os.path.isfile(p):
            raise Stop(f"V1: {name} not found in {data_dir}")
        size, digest = os.path.getsize(p), sha256(p)
        ok = size == expected[name]["bytes"] and digest == expected[name]["sha256"]
        v1["files"][name] = {"bytes": size, "sha256": digest, "matches_manifest": ok}
        if not ok:
            raise Stop(f"V1: {name} differs from the manifest (size {size}, sha256 {digest})")
    cap = sio.loadmat(os.path.join(data_dir, "Cell_Capacity_Loss_Data.mat"), simplify_cells=True)["output_data_cell"]
    ah = sio.loadmat(os.path.join(data_dir, "Ah_Throughput.mat"), simplify_cells=True)["Ah_Throughput"]
    brk = sio.loadmat(os.path.join(data_dir, "Ah_Break.mat"), simplify_cells=True)["Ah_Break"]
    Q = np.full((12, N_CHECKS), np.nan)
    A = np.full((12, N_CYC), np.nan)
    Adch = np.full(12, np.nan)
    sign_used = {}
    for folder in packs(cl):
        closs = _matrix(cap[folder]["closs01C"], (N_CHECKS, 3), f"{folder} closs01C")
        tot = _matrix(ah[folder]["throughput_tot_cumsum"], (N_CYC, 4), f"{folder} throughput_tot_cumsum")
        dch = np.asarray(ah[folder]["throughput_dch_cumsum"], dtype=float)
        bk = _matrix(brk[folder], (N_CHECKS, 4), f"Ah_Break {folder}")
        rec = {"closs01C_rows": int(closs.shape[0]), "closs01C_column1": closs[:, 0].tolist(),
               "throughput_dch_cumsum_rows": int(dch.shape[0])}
        if not np.all(np.isfinite(closs)):
            raise Stop(f"V1: {folder} closs01C holds a non-finite value")
        for j in (1, 2):
            col = closs[:, j]
            if np.all(col < 0):
                sgn = -1.0
            elif np.all(col > 0):
                sgn = 1.0
            else:
                raise Stop(f"V1: {folder} closs01C column {j + 1} has no single sign")
            sign_used[(folder, j)] = sgn
            rec[f"closs01C_col{j + 1}_sign"] = "negative" if sgn < 0 else "positive"
        if not np.all(np.isfinite(tot)) or dch.ndim != 2 or dch.shape[1] != 4 or not np.all(np.isfinite(dch)):
            raise Stop(f"V1: {folder} throughput arrays malformed or non-finite")
        for j in (1, 2):
            dif = np.diff(tot[:, j])
            rec[f"tot_cumsum_col{j + 1}_min_step_Ah"] = float(dif.min())
            rec[f"tot_cumsum_col{j + 1}_negative_steps"] = int((dif < 0).sum())
            # D111: a step below -AH_TOL stops (V1's own Ah_Break tolerance); steps of rounding size are recorded
            if np.any(dif < -AH_TOL):
                raise Stop(f"V1: {folder} throughput_tot_cumsum column {j + 1} decreases (min step {dif.min()})")
        built = np.vstack([np.zeros((1, 4)), tot[[CYC_PER_CHECK * k - 1 for k in range(1, N_CHECKS)], :]])
        dev = float(np.abs(built - bk).max())
        rec["ah_break_max_abs_dev_Ah"] = dev
        if dev > AH_TOL:
            raise Stop(f"V1: {folder} Ah_Break differs from the authors' construction by {dev} Ah")
        rec["tot_cumsum_last_row"] = tot[-1, :].tolist()
        rec["dch_cumsum_last_row"] = dch[-1, :].tolist()
        v1["packs"][folder] = rec
        for i, c in enumerate(cl):
            if c["folder"] == folder:
                Q[i] = sign_used[(folder, c["col"])] * closs[:, c["col"]]
                A[i] = tot[:, c["col"]]
                Adch[i] = dch[-1, c["col"]]
    v1["pass"] = True
    return {"cells": cl, "Q": Q, "A": A, "Adch": Adch, "v1": v1}


def A_at(Arow, x):
    """A(i, x): the cell's cumulative throughput after x cycles, linear between whole cycles, A(i, 0) = 0 (D102 (4)).
    Beyond cycle 2000 numpy's interpolation holds the last value (the registered reading; D103 (2) gives no rule)."""
    grid = np.arange(0, N_CYC + 1, dtype=float)
    vals = np.concatenate([[0.0], Arow])
    return np.interp(x, grid, vals)


def A_at_extended(Arow, x):
    """Beside A_at: beyond cycle 2000 the throughput grows at the cell's mean rate over its last 125 cycles."""
    x = np.asarray(x, dtype=float)
    y = A_at(Arow, x)
    rate = (Arow[-1] - Arow[-1 - CYC_PER_CHECK]) / CYC_PER_CHECK
    return np.where(x > N_CYC, Arow[-1] + rate * (x - N_CYC), y)


def dump(obj, name):
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, name), "w") as fh:
        json.dump(obj, fh, indent=1, default=_default)
    return os.path.join(RESULTS, name)


def _default(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(type(o))
