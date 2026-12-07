#!/usr/bin/env python3
"""Synthetic test of the independent checker of Stage 7 (V4's sense, for this checker's own code).

Builds .mat files with the real layout of the three files the analysis reads (the variable paths, struct nesting,
field order, pack folder names and dimensions of inputs/naylor2024/a0/structure.json, checked here by this test's
own walk over the written files; 17 checks; the rows per pack of throughput_dch_cumsum), filled with capacities
planted from known lifetimes, runs ind7.py on them, and checks every deterministic planted value against this test's
own closed forms to 1e-9 relative, and that the planted levers of noisy datasets fall inside their intervals. It
also builds one file set for each stop of V1 (mixed signs in a capacity column, a zero in one, a non-finite value in
a capacity column and in a throughput column, a decreasing throughput column, an Ah_Break mismatch, and a size or
hash that differs from the manifest) and checks that each stops the run for its own reason; a set whose capacity
columns are all positive (Q = closs01C, D102 (1)) under a Data/ subfolder; and the fallback of D102 (5).

The plant. The loss is linear in cycles, l(i, k) = r_i 125 k with r_i = c / L_i, so that
  - the crossing of the common level c falls exactly at L_i;
  - the rate form (-ln l(i, 1)) and the -ln lambda form are ln L plus a constant, so their levers equal the
    registered ones exactly;
  - L'(i) of the record without the first interval is exactly (c' / c) (L_i - 125 c).
The planted ln L carry a between-pack lever (s1 and s2 chosen, so s_b = (s1 + s2) / 2), a within-pack lever s_w in
all three held-apart packs (so beta = s_w / s_b exactly), a position advantage q of B1 over B2 in the uniform packs
and the two 25 K packs (so pi = q and tau = -25 s_w), an extra within-pair difference u_p in each uniform pack (so
sigma^2 = sum (q + u_p)^2 / 6), and planted throughput shares with a slope change at cycle 1000, so that the share
up to the earlier crossing differs from the share over the whole test.

Usage: python3 -I verification/stage7/independent/synthetic_test.py [--keep DIR] [--quick] [--v7-experiments N]
       [--json-out FILE]
"""
import argparse
import csv
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from decimal import Decimal, getcontext

import numpy as np
import scipy.io as sio
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import ind7_common as CM          # noqa: E402

IND7 = os.path.join(HERE, "ind7.py")
N_CYC = CM.N_CYCLES
SLOPE_CHANGE = 1000               # the cycle at which each cell's throughput rate changes (a multiple of 125)
SD_E = {"Geslin": 0.04454298465298393, "KIT": 0.10412996462328801}     # D99 (3)
REL = 1e-9                        # the tolerance of every deterministic comparison, relative
NOISE_SEED = 5190731              # this checker's own seed base (not the main analysis's)

# ---------------------------------------------------------------------------------------------- the plant
PLANT = {
    "s1": 0.015, "s2": 0.062, "s_w": 0.030, "q": 0.030,
    "u": {"P20": 0.000, "P32p5": -0.020, "P45": 0.010},
    "c": 0.04, "L_max": 1800.0,
    "share_warm_tot": {"Pp25": 0.57, "Pm25": 0.58, "Pm12p5": 0.53},
    "share_B1_tot": {"P20": 0.505, "P32p5": 0.495, "P45": 0.510},
    "share_split": 0.02,          # first segment target - 0.02, second + 0.02, so the total share is the target
    "share_dch_offset": 0.01,     # the discharge share is the total share plus this
    "pack_rate_tot": {"P20": 9.6, "P45": 9.7, "Pp25": 9.8, "P32p5": 9.9, "Pm25": 10.0, "Pm12p5": 10.1},
    "pack_rate_dch": {"P20": 4.8, "P45": 4.85, "Pp25": 4.9, "P32p5": 4.95, "Pm25": 5.0, "Pm12p5": 5.05},
    "Q0": [4.90, 4.91, 4.92, 4.93, 4.94, 4.95, 4.96, 4.97, 4.98, 4.99, 5.00, 5.01],
}


def planted_lnL(p):
    """The twelve planted ln L, up to the additive constant that sets L_max."""
    y = np.zeros(12)
    m32 = 0.0
    m = {"P20": m32 + 12.5 * p["s1"], "P32p5": m32, "P45": m32 - 12.5 * p["s2"]}
    for pid in CM.UNIFORM_IDS:
        h = 0.5 * (p["q"] + p["u"][pid])
        y[CM.cell_index(pid, "B1")] = m[pid] + h
        y[CM.cell_index(pid, "B2")] = m[pid] - h
    for pid in CM.HELD_IDS:
        w, c, Tw, Tc = CM.held_roles(pid)
        dT = Tw - Tc
        pos = 0.5 * p["q"] if pid in ("Pp25", "Pm25") else 0.0     # none in the 12.5 K pack, so s_w stays exact
        y[w] = m32 - 0.5 * p["s_w"] * dT + (pos if CM.PACK_BY_ID[pid]["warm"] == "B1" else -pos)
        y[c] = m32 + 0.5 * p["s_w"] * dT + (pos if CM.PACK_BY_ID[pid]["warm"] == "B2" else -pos)
    return y - y.max() + math.log(p["L_max"])


def rate_pieces(total_rate, share_target, split):
    """The two throughput rates of each cell of a pack: share_target -+ split before and after cycle 1000, so the
    share over the whole test is exactly share_target."""
    s_a, s_b = share_target - split, share_target + split
    return {"a": (total_rate * s_a, total_rate * (1.0 - s_a)), "b": (total_rate * s_b, total_rate * (1.0 - s_b)),
            "share_a": s_a, "share_b": s_b}


def A_of(n, ra, rb):
    """Cumulative throughput after cycle n of a cell whose rate is ra up to cycle 1000 and rb after it."""
    n = np.asarray(n, dtype=float)
    return np.where(n <= SLOPE_CHANGE, ra * n, ra * SLOPE_CHANGE + rb * (n - SLOPE_CHANGE))


def build_plant(p=PLANT, y=None):
    """Every planted quantity: the cells' L, loss rates, capacities and throughput grids. y replaces the planted
    ln L (the noisy cases)."""
    y = planted_lnL(p) if y is None else np.asarray(y, dtype=float)
    L = np.exp(y)
    c = p["c"]
    m_final = 2000.0 * c / L.max()
    if not (c <= m_final < c + 0.01):
        raise SystemExit(f"the plant is not consistent: m = {m_final} does not round down to c = {c}")
    r = c / L                                          # loss per cycle
    Q0 = np.array(p["Q0"], dtype=float)
    k = np.arange(CM.CHECKS)
    Q = Q0[:, None] * (1.0 - r[:, None] * 125.0 * k[None, :])
    ra = np.zeros(12)
    rb = np.zeros(12)
    rd = np.zeros(12)
    shares = {}
    for pid in [q["id"] for q in CM.PACKS]:
        pk = CM.PACK_BY_ID[pid]
        if pk["kind"] == "uniform":
            tgt = p["share_B1_tot"][pid]
            first, second = "B1", "B2"
        else:
            tgt = p["share_warm_tot"][pid]
            first = pk["warm"]
            second = "B2" if first == "B1" else "B1"
        rp = rate_pieces(p["pack_rate_tot"][pid], tgt, p["share_split"])
        i, j = CM.cell_index(pid, first), CM.cell_index(pid, second)
        ra[i], ra[j] = rp["a"]
        rb[i], rb[j] = rp["b"]
        dsh = tgt + p["share_dch_offset"]
        rd[i] = p["pack_rate_dch"][pid] * dsh
        rd[j] = p["pack_rate_dch"][pid] * (1.0 - dsh)
        shares[pid] = {"target_tot": tgt, "share_a": rp["share_a"], "share_b": rp["share_b"], "dch": dsh,
                       "first_cell": CM.CELL_NAMES[i], "second_cell": CM.CELL_NAMES[j], "i": i, "j": j}
    A = np.vstack([A_of(np.arange(N_CYC + 1), ra[i], rb[i]) for i in range(12)])
    return {"plant": p, "y": y, "L": L, "c": c, "m": m_final, "r": r, "Q": Q, "Q0": Q0, "A": A,
            "ra": ra, "rb": rb, "rd": rd, "shares": shares}


# ---------------------------------------------------------------------------------------------- the files
STOPS = {   # mode: (what, the words the stop message must hold)
    "mixed": ("mixed signs in a capacity column", "mixed signs"),
    "zero": ("a zero in a capacity column", "mixed signs"),
    "nonfinite": ("a non-finite value in a capacity column", "closs01C"),
    "nonfinite_tot": ("a non-finite value in a throughput column", "throughput_tot_cumsum"),
    "decreasing": ("a decreasing throughput column", "decreases"),
    "ahbreak": ("an Ah_Break mismatch", "Ah_Break"),
}


def write_files(d, P, break_mode=None, positive_pack=None):
    """Writes the three .mat files with the real layout. break_mode triggers one stop of V1 (STOPS);
    positive_pack writes that pack's capacity columns as +Q (all positive), which D102 (1) reads as Q = closs01C."""
    os.makedirs(d, exist_ok=True)
    Q, A = P["Q"], P["A"]
    cl_packs, th_packs, br_packs = {}, {}, {}
    for pk in CM.PACKS:
        pid, f = pk["id"], pk["folder"]
        i, j = CM.cell_index(pid, "B1"), CM.cell_index(pid, "B2")
        cl = np.empty((CM.CHECKS, 3))
        cl[:, 0] = 125.0 * np.arange(CM.CHECKS)        # column 1: not used by the authors, recorded by V1
        sign = 1.0 if pid == positive_pack else -1.0
        cl[:, 1] = sign * Q[i]
        cl[:, 2] = sign * Q[j]
        if break_mode == "mixed" and pid == "P45":
            cl[5, 1] = -cl[5, 1]
        if break_mode == "zero" and pid == "P32p5":
            cl[8, 1] = 0.0
        if break_mode == "nonfinite" and pid == "Pm12p5":
            cl[9, 2] = np.nan
        tot = np.empty((N_CYC, 4))
        n = np.arange(1, N_CYC + 1, dtype=float)
        tot[:, 0] = n
        tot[:, 1] = A[i, 1:]
        tot[:, 2] = A[j, 1:]
        tot[:, 3] = A[i, 1:] + A[j, 1:]
        if break_mode == "nonfinite_tot" and pid == "Pm25":
            tot[1500, 1] = np.inf                       # cycle 1501, not a check row
        if break_mode == "decreasing" and pid == "Pp25":
            tot[700, 2] = tot[699, 2] - 0.5             # cycle 701 below cycle 700, not a check row
        nd = CM.DCH_ROWS[f]
        dch = np.empty((nd, 4))
        nn = np.arange(1, nd + 1, dtype=float)
        dch[:, 0] = nn
        dch[:, 1] = P["rd"][i] * nn
        dch[:, 2] = P["rd"][j] * nn
        dch[:, 3] = dch[:, 1] + dch[:, 2]
        brk = np.vstack([np.zeros((1, 4)), tot[124::125, :]])      # the authors' construction, from tot as written
        if break_mode == "ahbreak" and pid == "P32p5":
            brk[7, 2] += 1e-6
        cl_packs[f] = {"closs2C": cl.copy(), "closs1C": cl.copy(), "closs01C": cl}
        th_packs[f] = {"throughput_dch": np.zeros((nd, 3)), "throughput_chr": np.zeros((nd, 3)),
                       "throughput_tot": np.zeros((nd, 4)), "throughput_dch_cumsum": dch,
                       "throughput_chr_cumsum": np.zeros((nd, 4)), "throughput_tot_cumsum": tot}
        br_packs[f] = brk
    sio.savemat(os.path.join(d, "Cell_Capacity_Loss_Data.mat"), {"output_data_cell": cl_packs})
    sio.savemat(os.path.join(d, "Ah_Throughput.mat"), {"Ah_Throughput": th_packs}, do_compression=True)
    sio.savemat(os.path.join(d, "Ah_Break.mat"), {"Ah_Break": br_packs})
    return d


def layout_of(fn):
    """This test's own walk over a .mat file it wrote: every array's path, class, dims and struct fields, in order."""
    d = sio.loadmat(fn, squeeze_me=False, struct_as_record=False)
    recs = []

    def walk(path, x):
        if isinstance(x, np.ndarray) and x.dtype == object and x.size == 1 and \
                isinstance(x.flat[0], sio.matlab.mat_struct):
            el = x.flat[0]
            recs.append({"path": path, "class": "struct", "dims": list(x.shape), "fields": list(el._fieldnames)})
            for f in el._fieldnames:
                walk(path + "." + f, getattr(el, f))
        else:
            recs.append({"path": path, "class": "double" if x.dtype == np.float64 else str(x.dtype),
                         "dims": list(x.shape)})

    for k in [k for k in d if not k.startswith("__")]:
        walk(k, d[k])
    with open(fn, "rb") as f:
        head = f.read(128)
    return recs, head


def check_layout(ck, d):
    """The written files against inputs/naylor2024/a0/structure.json: the same arrays in the same order, with the
    same class, dimensions and field names; and a MATLAB 5.0 header, little-endian."""
    ref = {f["file"]: f["arrays"] for f in json.load(open(CM.path("inputs/naylor2024/a0/structure.json")))["files"]}
    for name in CM.DATA_FILES:
        got, head = layout_of(os.path.join(d, name))
        want = [{k: a[k] for k in ("path", "class", "dims", "fields") if k in a} for a in ref[name]]
        ck.ok(f"layout of {name} equals structure.json ({len(want)} arrays)", got == want,
              f"first difference: {next(((g, w) for g, w in zip(got, want) if g != w), (len(got), len(want)))}")
        ck.ok(f"{name} has a MATLAB 5.0 header, version 0x0100, little-endian",
              head.startswith(b"MATLAB 5.0 MAT-file") and head[124:128] == b"\x00\x01IM", repr(head[120:128]))


# ---------------------------------------------------------------------------------------------- expectations
def levers_of(y):
    """This test's own D102 (8) to (11), per K, from a 12-vector y in the place of ln L."""
    g = lambda pid, pos: float(y[CM.cell_index(pid, pos)])
    m = {pid: 0.5 * (g(pid, "B1") + g(pid, "B2")) for pid in CM.UNIFORM_IDS}
    out = {"s1": -(m["P32p5"] - m["P20"]) / 12.5, "s2": -(m["P45"] - m["P32p5"]) / 12.5,
           "sb": -(m["P45"] - m["P20"]) / 25.0, "d": {}, "dT": {}}
    for pid in CM.HELD_IDS:
        pk = CM.PACK_BY_ID[pid]
        jw = 0 if pk["warm"] == "B1" else 1
        out["d"][pid] = g(pid, pk["warm"]) - g(pid, "B2" if jw == 0 else "B1")
        out["dT"][pid] = pk["T"][jw] - pk["T"][1 - jw]
    S = sum(t * t for t in out["dT"].values())
    out["sw"] = -sum(out["dT"][p] * out["d"][p] for p in CM.HELD_IDS) / S
    out["beta"] = out["sw"] / out["sb"]
    out["tau"] = 0.5 * (out["d"]["Pp25"] + out["d"]["Pm25"])
    out["pi"] = 0.5 * (out["d"]["Pm25"] - out["d"]["Pp25"])
    out["spf"] = -out["tau"] / 25.0
    out["pi_u"] = {pid: g(pid, "B1") - g(pid, "B2") for pid in CM.UNIFORM_IDS}
    return out


def expectations(P):
    """Every deterministic planted value, from this test's own closed forms."""
    p = P["plant"]
    L, c, r, A = P["L"], P["c"], P["r"], P["A"]
    s1, s2, s_w, q = p["s1"], p["s2"], p["s_w"], p["q"]
    s_b = 0.5 * (s1 + s2)
    e = {"c": c, "m": P["m"], "J": 16, "s1": s1, "s2": s2, "s_b": s_b, "s_w": s_w, "s_pf": s_w,
         "tau": -25.0 * s_w, "pi": q, "beta": s_w / s_b, "cells": {}, "packs": {}}
    e["sigma"] = math.sqrt(sum((q + p["u"][pid]) ** 2 for pid in CM.UNIFORM_IDS) / 6.0)
    e["sd_e_u"] = math.sqrt(2.0) * e["sigma"]
    # the 12.5 K pack: M(T) linear in T between the uniform packs' means, M(38.8) - M(26.3)
    #   = [M(32.5) - M(26.3)] + [M(38.8) - M(32.5)] = -s1 (32.5 - 26.3) - s2 (38.8 - 32.5) = -6.2 s1 - 6.3 s2
    e["p_interp_Pm12p5"] = -6.2 * s1 - 6.3 * s2
    e["p_registered_25"] = -s_b * 25.0
    e["p_registered_12.5"] = -s_b * 12.5
    num = sum(ei * di for ei, di in ((e["p_interp_Pm12p5"], -12.5 * s_w),
                                     (e["p_registered_25"], -25.0 * s_w - q),
                                     (e["p_registered_25"], -25.0 * s_w + q)))
    den = 2 * e["p_registered_25"] ** 2 + e["p_interp_Pm12p5"] ** 2
    e["beta_interp"] = num / den
    mp = min(r[i] * 1875.0 / (1.0 - 125.0 * r[i]) for i in range(12))
    cp = math.floor(100.0 * mp + 1e-9) / 100.0
    e["c_prime"] = cp
    e["m_prime"] = mp
    Lp = (cp / c) * (L - 125.0 * c)
    e["nofirst"] = levers_of(np.log(Lp))
    for i in range(12):
        name = CM.CELL_NAMES[i]
        kstar = math.ceil(L[i] / 125.0)
        f = L[i] / 125.0 - (kstar - 1)
        kp = 1 + math.ceil(Lp[i] / 125.0)
        e["cells"][name] = {
            "L_cycles": L[i], "ln_L": math.log(L[i]), "k_star": kstar, "f": f,
            "final_loss": 2000.0 * r[i], "lambda": 2000.0 * r[i], "l1": 125.0 * r[i],
            "neg_ln_lambda": -math.log(2000.0 * r[i]), "neg_ln_l1": -math.log(125.0 * r[i]),
            "L_Ah": float(A_of(L[i], P["ra"][i], P["rb"][i])),
            "throughput_tot_Ah": float(A[i, N_CYC]), "throughput_dch_Ah": P["rd"][i] * CM.DCH_ROWS[CM.PACKS[i // 2]["folder"]],
            "Q0_Ah": P["Q0"][i], "L_prime_cycles_from_125": Lp[i], "k_star_prime": kp,
        }
    for pid in [x["id"] for x in CM.PACKS]:
        sh = P["shares"][pid]
        i, j = sh["i"], sh["j"]
        x = min(L[i], L[j])
        ai, aj = float(A_of(x, P["ra"][i], P["rb"][i])), float(A_of(x, P["ra"][j], P["rb"][j]))
        rec = {"share_first_tot": sh["target_tot"], "share_first_dch": sh["dch"],
               "share_first_upto_earlier": ai / (ai + aj), "earlier_crossing_cycles": x,
               "first_cell": sh["first_cell"], "second_cell": sh["second_cell"]}
        if CM.PACK_BY_ID[pid]["kind"] == "held":
            w, cc, Tw, Tc = CM.held_roles(pid)
            rec["d"] = -s_w * (Tw - Tc) + (q if pid == "Pm25" else (-q if pid == "Pp25" else 0.0))
            rec["s_p"] = -rec["d"] / (Tw - Tc)
            rec["dL_cycles"] = L[w] - L[cc]
            rec["dL_Ah"] = float(A_of(L[w], P["ra"][w], P["rb"][w]) - A_of(L[cc], P["ra"][cc], P["rb"][cc]))
        else:
            rec["pi_u"] = q + p["u"][pid]
            rec["pair_diff"] = 2.0 * abs(math.tanh(0.5 * rec["pi_u"]))
        e["packs"][pid] = rec

    def share_B1(pid):
        sh = P["shares"][pid]
        return sh["target_tot"] if sh["first_cell"] == CM.PACK_BY_ID[pid]["cells"][0] else 1.0 - sh["target_tot"]

    e["sd_sh"] = math.sqrt(sum((share_B1(pid) - 0.5) ** 2 for pid in CM.UNIFORM_IDS) / 3.0)
    return e


# ---------------------------------------------------------------------------------------------- the checks
class Checker:
    def __init__(self):
        self.passed = 0
        self.failed = []

    def ok(self, name, cond, detail=""):
        if cond:
            self.passed += 1
        else:
            self.failed.append(f"{name}: {detail}")
            print(f"  FAIL {name}: {detail}", flush=True)

    def close(self, name, got, want, rel=REL, abs_=0.0):
        """|got - want| <= rel |want| (or abs_ where that is larger, used only where want is zero or where a
        floating-point floor is named)."""
        if got is None or (isinstance(got, float) and not math.isfinite(got)):
            self.ok(name, False, f"got {got}, wanted {want}")
            return
        tol = max(abs_, rel * abs(want))
        self.ok(name, abs(got - want) <= tol, f"got {got!r}, wanted {want!r}, difference {got - want:.3e} > {tol:.3e}")

    def inside(self, name, value, lo, hi):
        self.ok(name, lo <= value <= hi, f"{value} not in [{lo}, {hi}]")

    def report(self):
        print(f"\n{self.passed} checks passed, {len(self.failed)} failed")
        for f in self.failed:
            print("  " + f)
        return len(self.failed) == 0


def run_ind7(data_dir, out, extra=(), synthetic=True):
    cmd = [sys.executable, "-I", IND7, "--data", data_dir, "--out", out] + (["--synthetic-files"] if synthetic else []) \
        + list(extra)
    return subprocess.run(cmd, capture_output=True, text=True)


def check_forms_equal(ck, A, e, form, label):
    """Under a linear loss the rate form and the -ln lambda form are ln L plus a constant: every lever, d_p, pi_u
    and pair difference equals the registered planted value, and so does sigma."""
    q = A["forms"][form]["point"]
    for k, want in (("s1", e["s1"]), ("s2", e["s2"]), ("sb", e["s_b"]), ("sw", e["s_w"]), ("spf", e["s_pf"])):
        ck.close(f"{label}: {k}", q[k + "_pct_per_K"] / 100.0, want)
    for k, want in (("beta", e["beta"]), ("beta_interp", e["beta_interp"]), ("tau", e["tau"]), ("pi", e["pi"])):
        ck.close(f"{label}: {k}", q[k], want)
    for pid in CM.HELD_IDS:
        ck.close(f"{label}: {pid} d", q[pid]["d"], e["packs"][pid]["d"])
    for pid in CM.UNIFORM_IDS:
        ck.close(f"{label}: {pid} pi_u", q[pid]["pi_u"], e["packs"][pid]["pi_u"])
        ck.close(f"{label}: {pid} pair difference", q[pid]["pair_diff"], e["packs"][pid]["pair_diff"])
    ck.close(f"{label}: sigma", A["forms"][form]["sigma"], e["sigma"])


def check_main(ck, J, e, P):
    A = J["partA"]
    ck.close("c", A["c"], e["c"])
    ck.close("m", A["m"], e["m"])
    ck.ok("J", A["J"] == e["J"], f"J = {A['J']}")
    ck.ok("fallback does not apply", A["fallback_applies"] is False, str(A["fallback_applies"]))
    ck.ok("scored form is the registered one", A["scored_form"] == "reg", A["scored_form"])
    ck.ok("V1 passed", A["V1"]["pass"] is True)
    ck.ok("V1 recorded column 1 of closs01C", all(len(A["V1"]["packs"][p]["closs01C_col1"]) == 17 for p in A["V1"]["packs"]))
    ck.ok("V1 read every capacity column as negative (Q = -closs01C)",
          all(A["V1"]["packs"][p][f"closs01C_sign_{b}"].startswith("negative") for p in A["V1"]["packs"] for b in ("B1", "B2")))
    ck.ok("V1 saw the Ah_Break construction exactly",
          max(A["V1"]["packs"][p]["ah_break_max_abs_diff_Ah"] for p in A["V1"]["packs"]) == 0.0)
    ck.ok("V1 saw the rows of throughput_dch_cumsum of structure.json",
          all(A["V1"]["packs"][p]["throughput_dch_cumsum_rows_as_structure_json"] for p in A["V1"]["packs"]))
    ck.ok("the manifest mismatch of synthetic files is recorded, not a stop",
          A["manifest"]["all_match"] is False and A["manifest"]["synthetic_files_flag"] is True)
    for name, c in e["cells"].items():
        g = A["cells"][name]
        ck.close(f"{name} L", g["L_cycles"], c["L_cycles"])
        ck.close(f"{name} ln L", g["ln_L"], c["ln_L"])
        ck.ok(f"{name} k*", g["k_star"] == c["k_star"], f"{g['k_star']} against {c['k_star']}")
        ck.close(f"{name} f", g["f"], c["f"])
        ck.close(f"{name} L_Ah", g["L_Ah"], c["L_Ah"])
        ck.close(f"{name} L_Ah at L by whole cycles", g["L_Ah_wholecycle_at_L"], c["L_Ah"])
        for k in ("final_loss", "lambda", "l1", "neg_ln_lambda", "neg_ln_l1", "Q0_Ah", "throughput_tot_Ah",
                  "throughput_dch_Ah", "L_prime_cycles_from_125"):
            ck.close(f"{name} {k}", g[k], c[k])
        ck.ok(f"{name} k*'", g["k_star_prime"] == c["k_star_prime"], f"{g['k_star_prime']} against {c['k_star_prime']}")
        ck.close(f"{name} own range, upper end", g["L_range_uniform_sigma"][1], c["L_cycles"] * math.exp(1.96 * e["sigma"]))
        ck.close(f"{name} own range at the Geslin cell scale, lower end", g["L_range_Geslin_cell_scale"][0],
                 c["L_cycles"] * math.exp(-1.96 * SD_E["Geslin"] / math.sqrt(2.0)))
    pt = A["forms"]["reg"]["point"]
    for k, want in (("s1", e["s1"]), ("s2", e["s2"]), ("sb", e["s_b"]), ("sw", e["s_w"]), ("spf", e["s_pf"])):
        ck.close(k, pt[k + "_pct_per_K"] / 100.0, want)
    for k in ("tau", "pi", "beta", "beta_interp"):
        ck.close(k, pt[k], e[k])
    ck.close("sigma of the uniform pairs", A["forms"]["reg"]["sigma"], e["sigma"])
    ck.close("sd(e)_u", A["forms"]["reg"]["sd_e_u"], e["sd_e_u"])
    ck.close("sd_sh", A["sd_sh"]["registered_from_total_shares"], e["sd_sh"])
    ck.close("p of the 12.5 K pack, interpolated", pt["Pm12p5"]["p_interp"], e["p_interp_Pm12p5"])
    ck.close("p of the 12.5 K pack, registered", pt["Pm12p5"]["p_registered"], e["p_registered_12.5"])
    ck.close("p of the +25 pack, interpolated (equal to the registered)", pt["Pp25"]["p_interp"], e["p_registered_25"])
    ck.close("c'", A["without_first_interval"]["c_prime"], e["c_prime"])
    ck.close("m'", A["without_first_interval"]["m_prime"], e["m_prime"])
    for pid, c in e["packs"].items():
        g = A["packs"][pid]
        if CM.PACK_BY_ID[pid]["kind"] == "held":
            ck.close(f"{pid} d", pt[pid]["d"], c["d"])
            ck.close(f"{pid} s_p", pt[pid]["s_pct_per_K"] / 100.0, c["s_p"])
            ck.close(f"{pid} lifetime difference in cycles", g["dL_cycles_warm_minus_cool"], c["dL_cycles"])
            ck.close(f"{pid} lifetime difference in cycles (form record)", pt[pid]["dL_cycles"], c["dL_cycles"])
            ck.close(f"{pid} lifetime difference in Ah", g["dL_Ah_warm_minus_cool"], c["dL_Ah"])
            ck.close(f"{pid} lifetime difference in Ah by whole cycles", g["dL_Ah_wholecycle_at_L_warm_minus_cool"], c["dL_Ah"])
            ck.close(f"{pid} warm share of throughput", g["share_warm_tot"], c["share_first_tot"])
            ck.close(f"{pid} warm share of discharge throughput", g["share_warm_dch"], c["share_first_dch"])
            ck.close(f"{pid} warm share up to the earlier crossing", g["share_warm_upto_earlier_crossing"],
                     c["share_first_upto_earlier"])
            ck.close(f"{pid} warm share up to the earlier crossing, check grid",
                     g["share_warm_upto_earlier_crossing_checkgrid"], c["share_first_upto_earlier"])
            ck.close(f"{pid} earlier crossing", g["earlier_crossing_cycles"], c["earlier_crossing_cycles"])
            ck.close(f"{pid} share interval at 1.96 sd_sh, upper end", g["share_warm_tot_ci95_z196"][1],
                     c["share_first_tot"] + 1.96 * e["sd_sh"])
            ck.close(f"{pid} share interval at t(3), lower end", g["share_warm_tot_ci95_t3"][0],
                     c["share_first_tot"] - 3.182 * e["sd_sh"])
            ck.ok(f"{pid} ageing goes with throughput", g["ageing_vs_throughput"] == "with", g["ageing_vs_throughput"])
            ck.ok(f"{pid} warm cell first, by L and by the scored form",
                  g["warm_reaches_first_by_L_cycles"] is True and g["warm_reaches_first_scored_form"] is True)
        else:
            ck.close(f"{pid} pi_u", pt[pid]["pi_u"], c["pi_u"])
            ck.close(f"{pid} pair difference", pt[pid]["pair_diff"], c["pair_diff"])
            ck.close(f"{pid} share of B1", g["share_B1"]["tot"],
                     c["share_first_tot"] if c["first_cell"] == CM.PACK_BY_ID[pid]["cells"][0] else 1 - c["share_first_tot"])
    check_forms_equal(ck, A, e, "rate", "rate form")
    check_forms_equal(ck, A, e, "lambda", "-ln lambda form")
    # the record without the first interval, against this test's own levers of ln L' = ln((c'/c)(L - 125 c))
    nf, q = e["nofirst"], A["forms"]["nofirst"]["point"]
    for k in ("s1", "s2", "sb", "sw", "spf"):
        ck.close(f"without the first interval: {k}", q[k + "_pct_per_K"] / 100.0, nf[k])
    for k in ("beta", "tau", "pi"):
        ck.close(f"without the first interval: {k}", q[k], nf[k])
    for pid in CM.HELD_IDS:
        ck.close(f"without the first interval: {pid} d", q[pid]["d"], nf["d"][pid])
    # the registered bootstrap: the planted point values lie inside their own intervals, with Monte Carlo sds
    b = A["forms"]["reg"]["bootstrap_chi2"]
    ck.ok("the registered bootstrap has 100,000 draws", b["draws"] == 100_000, str(b["draws"]))
    for k, v in (("s1", e["s1"]), ("s2", e["s2"]), ("sb", e["s_b"]), ("sw", e["s_w"]), ("spf", e["s_pf"])):
        lo, hi = [x / 100.0 for x in b[k + "_pct_per_K"]["ci95"]]
        ck.inside(f"bootstrap interval of {k} holds the planted value", v, lo, hi)
        ck.ok(f"bootstrap interval of {k} carries a Monte Carlo sd",
              all(x > 0 for x in b[k + "_pct_per_K"]["mc_sd"]), str(b[k + "_pct_per_K"]["mc_sd"]))
    for k in ("beta", "tau", "pi"):
        ck.inside(f"bootstrap interval of {k} holds the planted value", e[k], *b[k]["ci95"])
    for pid in CM.HELD_IDS:
        ck.inside(f"{pid} bootstrap interval of d holds the planted value", e["packs"][pid]["d"], *b[pid]["d"]["ci95"])
        ck.inside(f"{pid} bootstrap interval of the lifetime difference in cycles holds the planted value",
                  e["packs"][pid]["dL_cycles"], *b[pid]["dL_cycles"]["ci95"])
        ck.inside(f"{pid} bootstrap interval of the lifetime difference in Ah holds the planted value",
                  e["packs"][pid]["dL_Ah"], *b[pid]["dL_Ah"]["ci95"])
    for pid in CM.UNIFORM_IDS:
        ck.inside(f"{pid} bootstrap interval of the pair difference holds the planted value",
                  e["packs"][pid]["pair_diff"], *b[pid]["pair_diff"]["ci95"])
    for key in ("bootstrap_fixed_geslin", "bootstrap_fixed_kit"):
        bb = A["forms"]["reg"][key]
        ck.ok(f"{key} is there, at its floor's cell scale and without a chi-square draw",
              bb["mode"] == "fixed" and bb["sigma_cell"] is not None and bb["draws"] == 100_000)
    # Stage 2's form: the interval ends are s +- 1.96 se and +- 3.182 se, se = sigma / dT
    f2 = A["forms"]["reg"]["stage2_form"]
    for k, dT, want in (("s1", 12.5, e["s1"]), ("s2", 12.5, e["s2"]), ("sb", 25.0, e["s_b"])):
        se = e["sigma"] * math.sqrt(0.5 + 0.5) / dT
        ck.close(f"Stage 2's form: se of {k}", f2[k]["se_pct_per_K"] / 100.0, se)
        ck.close(f"Stage 2's form: the lower end of {k} at 1.96", f2[k]["ci95_z196_pct_per_K"][0] / 100.0, want - 1.96 * se)
        ck.close(f"Stage 2's form: the upper end of {k} at t(3)", f2[k]["ci95_t3_pct_per_K"][1] / 100.0, want + 3.182 * se)
    # power (D105 (5)) with the uniform pairs' noise, against scipy's noncentral t in this test
    pw = A["power"]["uniform_pairs_reg"]
    ck.close("the uniform pairs' sd(e) in the power table", pw["sd_e"], e["sd_e_u"])
    for key, df in (("stage5_calc_df2_pct_per_K", 2), ("t_df3_pct_per_K", 3)):
        s = pw["within"][key] / 100.0
        ck.close(f"the power at the detectable within-pack |s| ({key}) is 0.80",
                 power_nct(df, s * math.sqrt(1406.25) / e["sd_e_u"]), 0.80, rel=1e-8)
    s = pw["between"]["dT_25"]["t_df3_pct_per_K"] / 100.0
    ck.close("the power at the detectable between-pack |s| at 25 K is 0.80",
             power_nct(3, s * 25.0 / (e["sd_e_u"] / math.sqrt(2.0))), 0.80, rel=1e-8)
    for fl in ("Geslin", "KIT"):
        ck.ok(f"V5 under the {fl} floor is computed, with its replicates, within 20 % of the calculation",
              abs(A["power"][fl]["V5_rel_diff"]) <= 0.20 and
              len(A["power"][fl]["within"]["stage5_sim_df2_lognormal_replicates_pct_per_K"]) == 20,
              str(A["power"][fl]["V5_rel_diff"]))
    ck.close("beta_min with the uniform pairs' noise",
             A["power"]["uniform_pairs_reg"]["beta_min"]["stage5_calc_df2"],
             pw["within"]["stage5_calc_df2_pct_per_K"] / 100.0 / e["s_b"])


def power_nct(df, nc):
    """Two-sided 5 % power of the t test with df degrees of freedom at noncentrality nc (scipy's noncentral t)."""
    tc = stats.t.ppf(0.975, df)
    up = float(stats.nct.sf(tc, df, nc))
    lo = float(stats.nct.cdf(-tc, df, nc))
    if not math.isfinite(lo):
        lo = 0.0
    return up + lo


def check_scorecard(ck, J, full):
    v = J["scorecard"]["verdicts"]
    want = ("P1", "P2", "P3", "P4", "P5") + (("P6", "P7") if full else ())
    for k in want:
        ck.ok(f"the planted case gives {k} = True", v.get(k) is True, str(v.get(k)))
    sc = J["scorecard"]
    ck.ok("P3 carries its bootstrap interval beside the verdict", sc["P3"]["intervals"]["beta"]["ci95"] is not None)
    ck.ok("P1 carries the intervals of s1 and s2 beside the verdict",
          all(sc["P1"]["intervals"][k]["bootstrap_chi2_pct_per_K"] is not None for k in ("s1", "s2")))
    ck.ok("P4 carries the share intervals beside the verdict",
          all(len(sc["P4"]["intervals"][p]["share_warm_tot_z196"]) == 2 for p in CM.HELD_IDS))


def check_partB(ck, J):
    B = J["partB"]
    R = 0.02664699559562891
    ck.ok("V6: the resolved cell reproduces Stage 4's row to 1e-9 K", B["V6_stage4_rerun"]["pass_within_1e-9_K"] is True
          and abs(B["V6_stage4_rerun"]["difference_K"]) < 1e-9, str(B["V6_stage4_rerun"]["difference_K"]))
    for key, I in (("registered_1C_5Ah", 5.0), ("beside_1C_4.85Ah", 4.85), ("beside_C3_charge_5Ah", 5.0 / 3.0)):
        ck.close(f"Part B: the heat {key}", B["heats"][key]["q_W"], I * I * R)
    ck.close("Part B: the beside heat is 0.9409 of the registered", B["heats"]["beside_1C_4.85Ah"]["q_W"] /
             B["heats"]["registered_1C_5Ah"]["q_W"], 0.9409)
    for key in B["resolved"]:
        for h in ("h_5", "h_10", "h_25"):
            r = B["resolved"][key][h]
            ck.close(f"Part B: {key} {h} hottest minus coldest", r["dT_cell_K"], r["T_max_C"] - r["T_min_C"], rel=1e-12)
            ck.close(f"Part B: {key} {h} ratio to 0.471", r["ratio_over_0.471"], r["dT_cell_K"] / 0.471)
            ck.close(f"Part B: {key} {h} ratio to 0.227", r["ratio_over_0.227"], r["dT_cell_K"] / 0.227)
            ck.ok(f"Part B: {key} {h} energy balance closes", abs(r["energy_residual_rel"]) < 1e-8,
                  str(r["energy_residual_rel"]))
    reg = B["resolved"]["registered_1C_5Ah"]
    ck.ok("Part B: the within-cell difference falls as h rises",
          reg["h_5"]["dT_cell_K"] > reg["h_10"]["dT_cell_K"] > reg["h_25"]["dT_cell_K"] > 0)
    ck.close("Part B: the reading is the h = 10 case", B["reading"]["registered_within_cell_difference_K"],
             reg["h_10"]["dT_cell_K"])
    if "radial_beside" in B:
        ck.ok("V6: the radial field agrees with analytic_steady within 1e-3 K", B["V6_radial_pass_all"] is True)
        for key in B["radial_beside"]:
            for h in ("h_5", "h_10", "h_25"):
                rr = B["radial_beside"][key][h]
                fac = rr["beta_W_per_m3K"] * rr["H_m"] ** 2 / (8.0 * rr["k_z_W_per_mK"])
                hc = (rr["T_core_C"] + fac * (rr["T_core_C"] - 25.0) / 3.0) - \
                     (rr["T_surface_C"] - 2.0 * fac * (rr["T_surface_C"] - 25.0) / 3.0)
                ck.close(f"Part B: the radial field's hottest minus coldest by D18's parabola ({key} {h})",
                         rr["dT_hot_minus_cold_K"], hc)
                ck.close(f"Part B: the radial field's heat density ({key} {h})", rr["q_W_per_m3"],
                         B["heats"][key]["q_W"] / (math.pi * rr["R_m"] ** 2 * rr["H_m"]))
    ck.ok("P6 is scored", "P6" in J["scorecard"]["verdicts"])


def measure_ii_exact(s, o1, o2):
    """mean exp(s t) at 0.471 over the same at 0.227, minus one, in 50-digit decimals."""
    getcontext().prec = 50
    S = Decimal(repr(s))
    m1 = sum((S * Decimal(repr(float(t)))).exp() for t in o1) / len(o1)
    m2 = sum((S * Decimal(repr(float(t)))).exp() for t in o2) / len(o2)
    return float(m1 / m2 - 1)


def check_partC(ck, J, e):
    C = J["partC"]
    ck.ok("Part C: the band holds Part A's five levers and the archived ones (24 + 5 + 6)",
          C["band_levers"] == 5 + 24 + 5 + 6, str(C["band_levers"]))
    ck.ok("Part C: Part A's levers entered the band", C["part_A_levers_in_band"] is True)
    band = {l["label"]: l for l in C["band"]}
    partA = [l for l in C["band"] if l["source"] == "Stage 7 Part A"]
    for l, want in zip(partA, (e["s1"], e["s2"], e["s_b"], e["s_w"], e["s_pf"])):
        ck.close(f"Part C: {l['label']} equals the planted lever", l["s"], want)
    off = 0.471 * np.array([-0.5, -1.0 / 6.0, 1.0 / 6.0, 0.5])
    off2 = 0.227 * np.array([-0.5, -1.0 / 6.0, 1.0 / 6.0, 0.5])
    vT = float(np.mean(off ** 2))
    arr = C["arrangements"]["registered_equally_spaced"]
    ck.close("Part C: the registered offsets", arr["offsets_0.471_K"][3], 0.2355)
    ck.close("Part C: the registered offsets, inner", arr["offsets_0.471_K"][2], 0.0785)
    ck.close("Part C: v_T at 0.471 K", arr["v_T_K2_at_0.471"], vT)
    ck.close("Part C: v_T at 0.471 K against the registered 0.030811 K^2", arr["v_T_K2_at_0.471"], 0.030811, rel=0, abs_=5e-7)
    for name, shape in (("bracket_two_at_each_end", [-0.5, -0.5, 0.5, 0.5]),
                        ("bracket_one_at_each_end_two_at_the_mean", [-0.5, 0.0, 0.0, 0.5])):
        ck.ok(f"Part C: the bracket {name} is there", name in C["arrangements"])
        ck.close(f"Part C: v_T of the bracket {name}", C["arrangements"][name]["v_T_K2_at_0.471"],
                 float(np.var(0.471 * np.array(shape))))
    # deterministic Part C numbers, every lever, against this test's closed forms
    for noise in ("Geslin", "KIT"):
        g = C["gaps"][noise]["arrangements"]["registered_equally_spaced"]["levers"]
        for lab, l in band.items():
            a = l["s"] ** 2 * vT
            ck.close(f"Part C: analytic thermal share ({noise}, {lab})", g[lab]["thermal_share_analytic"],
                     a / (a + SD_E[noise] ** 2 / 2.0))
    for lab, l in band.items():
        ck.close(f"Part C: divergence ({lab})", C["divergence"][lab]["divergence_pct"], 100.0 * abs(l["s"]) * 0.471)
        m = C["measures_52"]["levers"][lab]
        ck.close(f"Part C: measure (i) ({lab})", m["measure_i_change_in_hot_cold_lnL_difference_pct"],
                 100.0 * abs(l["s"]) * 0.244)
        ck.close(f"Part C: measure (ii) ({lab})", m["measure_ii_relative_change_in_mean_ageing_rate_pct"],
                 100.0 * measure_ii_exact(l["s"], off, off2))
    g = C["gaps"]["Geslin"]["arrangements"]["registered_equally_spaced"]["levers"]
    lab_w, lab_c = C["band_median_labels"]["warm"], C["band_median_labels"]["cold"]
    for lab, want in ((lab_w, 0.0052), (lab_c, 0.0383)):
        ck.close(f"Part C: the analytic thermal share at {lab} against the predictions' value",
                 g[lab]["thermal_share_analytic"], want, rel=0, abs_=5e-5)
        ck.ok(f"Part C: the gap with the thermal term is the larger at {lab}",
              g[lab]["with_thermal"]["median"] >= g[lab]["without_thermal"]["median"])
    bad = [lab for lab, v in g.items() if v["V7_share_pass"] is not None
           and not (v["V7_share_pass"] or abs(v["thermal_share_simulated"] - v["thermal_share_analytic"])
                    <= 3.0 * v["thermal_share_simulated_mc_sd"])]
    ck.ok("V7: every scored lever's simulated thermal share agrees with the analytic one within 2 % or three "
          "Monte Carlo standard deviations", not bad, str(bad))
    ck.ok("V7: the thermal shares' Monte Carlo deviations are recorded",
          all(v["thermal_share_simulated_mc_sd"] > 0 for v in g.values()))
    ck.ok("Part C: the gap statistics carry Monte Carlo standard deviations",
          all(len(v["mc_sd"]["increase_pct_points"]) == 3 and min(v["mc_sd"]["with"]) > 0 for v in g.values()))
    for lab in (C["band_median_labels"]["warm"], C["band_median_labels"]["cold"]):
        v = g[lab]
        ck.ok(f"Part C: the median gap increase at {lab} is below one percentage point, as P7 (a) asks of the plant",
              v["increase_median_pct_points"] < 1.0, str(v["increase_median_pct_points"]))
    # the pairs needed: n is the smallest n >= 2 at which the paired t-test reaches 0.80 (this test's own power)
    for noise in ("Geslin", "KIT"):
        pn = C["pairs_needed"][noise]["levers"]
        for lab in (lab_w, lab_c):
            r = pn[lab]
            n = r["pairs_needed"]
            ok = n is not None and n >= 2 and power_nct(n - 1, math.sqrt(n) * r["delta"] / r["sd_pair_difference"]) >= 0.8 \
                and (n == 2 or power_nct(n - 2, math.sqrt(n - 1) * r["delta"] / r["sd_pair_difference"]) < 0.8)
            ck.ok(f"Part C: the pairs needed at {lab} ({noise}) is the smallest n with power 0.80", ok,
                  f"n = {n}, delta = {r['delta']}, sd = {r['sd_pair_difference']}")
            ck.ok(f"Part C: the modules needed at {lab} ({noise}) are 2n", r["modules_needed"] == 2 * n)
    pn = C["pairs_needed"]["Geslin"]["levers"]
    ck.ok("Part C: more than 1,000 pairs at both band medians",
          pn[lab_w]["pairs_needed"] > 1000 and pn[lab_c]["pairs_needed"] > 1000,
          f"{pn[lab_w]['pairs_needed']}, {pn[lab_c]['pairs_needed']}")
    ck.ok("Part C: the largest measure (ii) is below 0.1 %",
          C["measures_52"]["largest_measure_ii_pct"] < 0.1, str(C["measures_52"]["largest_measure_ii_pct"]))
    if "V7_power" in C:
        for k in ("warm", "cold"):
            r = C["V7_power"][k]
            ck.ok(f"V7: the simulated power at the {k} median is computed at the calculated n",
                  r["pairs"] == pn[C["band_median_labels"][k]]["pairs_needed"] and 0.0 <= r["simulated_power"] <= 1.0)
            ck.ok(f"V7: the simulated power at the {k} median lies within three Monte Carlo sds of 0.80 or in "
                  f"[0.75, 0.85]", r["pass_0.75_to_0.85"] or abs(r["simulated_power"] - 0.8) <= 3 * r["mc_sd_of_power"],
                  str(r["simulated_power"]))
    p7 = J["scorecard"]["P7"]
    for k in ("warm", "cold"):
        lab = C["band_median_labels"][k]
        ck.close(f"P7 reads the {k} median's share from Part C", p7["band_medians"][k]["thermal_share_analytic"],
                 g[lab]["thermal_share_analytic"], rel=0)
        ck.ok(f"P7 reads the {k} median's pairs from Part C", p7["band_medians"][k]["pairs_needed"] == pn[lab]["pairs_needed"])
    ck.ok("P7 is scored", "P7" in J["scorecard"]["verdicts"])


def check_stops(ck, P, tmp):
    for mode, (what, words) in STOPS.items():
        d = write_files(os.path.join(tmp, "stop_" + mode), P, break_mode=mode)
        out = os.path.join(tmp, f"stop_{mode}.json")
        r = run_ind7(d, out, ["--partA", "--boot", "200", "--v5-replicates", "1"])
        j = json.load(open(out)) if os.path.exists(out) else {}
        msg = j.get("V1_stop", "")
        ck.ok(f"V1 stops on {what}", r.returncode == 3 and j.get("stopped") is True and words in msg,
              f"return code {r.returncode}, message {msg!r}, stderr {r.stderr.strip()[-200:]}")
        print(f"   V1 stop ({mode}): {msg}")
    d = write_files(os.path.join(tmp, "stop_manifest"), P)
    out = os.path.join(tmp, "stop_manifest.json")
    r = run_ind7(d, out, ["--partA", "--boot", "200", "--v5-replicates", "1"], synthetic=False)
    j = json.load(open(out)) if os.path.exists(out) else {}
    ck.ok("V1 stops when a file's size or hash differs from the manifest",
          r.returncode == 3 and "MANIFEST" in j.get("V1_stop", ""), f"return code {r.returncode}, {j.get('V1_stop')}")
    print(f"   V1 stop (manifest): {j.get('V1_stop')}")


def check_positive(ck, P, tmp, main_json):
    """A pack whose capacity columns are all positive is read as Q = closs01C (D102 (1)), here under Data/."""
    d = write_files(os.path.join(tmp, "positive", "Data"), P, positive_pack="P20")
    out = os.path.join(tmp, "positive.json")
    r = run_ind7(os.path.join(tmp, "positive"), out, ["--partA", "--boot", "200", "--v5-replicates", "1"])
    ck.ok("the positive-column case runs (files found under Data/)", r.returncode == 0, r.stderr.strip()[-300:])
    if r.returncode != 0:
        return
    A = json.load(open(out))["partA"]
    ck.ok("V1 reads the positive columns as Q = closs01C",
          A["V1"]["packs"]["P20"]["closs01C_sign_B1"].startswith("positive") and
          A["V1"]["packs"]["P20"]["closs01C_sign_B2"].startswith("positive"))
    for name in CM.CELL_NAMES:
        ck.close(f"the positive-column case: {name} L as in the main case", A["cells"][name]["L_cycles"],
                 main_json["partA"]["cells"][name]["L_cycles"], rel=1e-15)


def check_fallback(ck, tmp):
    p = dict(PLANT)
    p["c"] = 0.01
    P = build_plant(p)
    d = write_files(os.path.join(tmp, "fallback"), P)
    out = os.path.join(tmp, "fallback.json")
    r = run_ind7(d, out, ["--partA", "--boot", "2000", "--v5-replicates", "1"])
    ck.ok("the fallback case runs", r.returncode == 0, r.stderr.strip()[-300:])
    if r.returncode != 0:
        return
    J = json.load(open(out))
    A = J["partA"]
    e = expectations(P)
    ck.close("the fallback case: c", A["c"], 0.01)
    ck.ok("the fallback applies", A["fallback_applies"] is True)
    ck.ok("the fallback case is scored on -ln lambda", A["scored_form"] == "lambda", A["scored_form"])
    ck.ok("the scorecard says the fallback was used", "fallback" in J["scorecard"]["P1"]["note"],
          J["scorecard"]["P1"]["note"])
    check_forms_equal(ck, A, e, "lambda", "the fallback case, -ln lambda form")
    ck.ok("the fallback case: the power table carries the scored form's noise", "uniform_pairs_lambda" in A["power"])
    for k in ("P1", "P2", "P3", "P4", "P5"):
        ck.ok(f"the fallback case gives {k} = True", J["scorecard"]["verdicts"].get(k) is True,
              str(J["scorecard"]["verdicts"].get(k)))


def check_noise_coverage(ck, tmp, draws=12, boot=20000):
    """Noisy datasets: the planted levers lie inside the registered bootstrap interval in most draws (a 95 %
    interval cannot be promised in one draw, as Stage 2's D36 (1) records). Each cell's ln L moves by a draw of the
    Geslin floor's log-normal shape at the cell scale; the level is set again, which no lever depends on."""
    mu, sig = -3.907825821759782, 0.8924826121449437         # the Geslin floor's shape (D61; ind7_selfcheck.py)
    inside = {"sb": 0, "sw": 0, "beta": 0, "d": 0}
    n_d, used = 0, 0
    e0 = expectations(build_plant(PLANT))                     # the planted values before the noise
    for k in range(draws):
        gen = np.random.Generator(np.random.SFC64(np.random.SeedSequence([NOISE_SEED, 909, k])))
        mag = np.exp(mu + sig * gen.standard_normal(12))
        sign = np.where(gen.random(12) < 0.5, -1.0, 1.0)
        y = planted_lnL(PLANT) + sign * mag / math.sqrt(2.0)
        y = y - y.max() + math.log(PLANT["L_max"])
        try:
            P = build_plant(PLANT, y)
        except SystemExit:
            continue
        e = expectations(P)
        d = write_files(os.path.join(tmp, f"noisy_{k}"), P)
        out = os.path.join(tmp, f"noisy_{k}.json")
        r = run_ind7(d, out, ["--partA", "--boot", str(boot), "--v5-replicates", "1"])
        if r.returncode != 0:
            ck.ok(f"the noisy draw {k} runs", False, r.stderr.strip()[-200:])
            continue
        used += 1
        J = json.load(open(out))
        A = J["partA"]
        # the noisy lifetimes themselves are deterministic: recovered exactly
        worst = max(abs(A["cells"][n]["L_cycles"] - e["cells"][n]["L_cycles"]) / e["cells"][n]["L_cycles"]
                    for n in CM.CELL_NAMES)
        ck.ok(f"the noisy draw {k}: every L recovered to 1e-9", worst <= REL, f"{worst:.3e}")
        lv = levers_of(np.log(P["L"]))
        ck.close(f"the noisy draw {k}: s_w as computed from the noisy lifetimes", A["forms"]["reg"]["point"]["sw_pct_per_K"] / 100.0,
                 lv["sw"])
        b = A["forms"]["reg"]["bootstrap_chi2"]
        sb0 = 0.5 * (PLANT["s1"] + PLANT["s2"])
        for key, want in (("sb", sb0), ("sw", PLANT["s_w"])):
            lo, hi = [x / 100.0 for x in b[key + "_pct_per_K"]["ci95"]]
            inside[key] += int(lo <= want <= hi)
        lo, hi = b["beta"]["ci95"]
        inside["beta"] += int(lo <= PLANT["s_w"] / sb0 <= hi)
        for pid in CM.HELD_IDS:
            lo, hi = b[pid]["d"]["ci95"]
            inside["d"] += int(lo <= e0["packs"][pid]["d"] <= hi)
            n_d += 1
        shutil.rmtree(d, ignore_errors=True)
    ck.ok(f"the noisy draws ran ({used} of {draws})", used >= draws - 1, str(used))
    for key in ("sb", "sw", "beta"):
        ck.ok(f"the planted {key} lies inside the interval in at least {used - 3} of {used} noisy draws",
              inside[key] >= used - 3, f"{inside[key]} of {used}")
    ck.ok(f"the planted d_p lie inside their intervals in at least {n_d - 6} of {n_d} pack draws",
          inside["d"] >= n_d - 6, f"{inside['d']} of {n_d}")
    print("  noisy coverage:", inside, f"of {used} draws ({n_d} pack draws for d)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", default=None, help="write the files and outputs here and keep them")
    ap.add_argument("--quick", action="store_true", help="Part A only, no noisy coverage")
    ap.add_argument("--json-out", default=None, help="also copy the main case's JSON here")
    ap.add_argument("--v7-experiments", type=int, default=2000,
                    help="experiments in V7's simulated power for the main case (the registered 10,000 takes about "
                         "four minutes more at the warm median; every other setting is ind7.py's default)")
    a = ap.parse_args()
    t0 = time.time()
    tmp = a.keep or tempfile.mkdtemp(prefix="ind7_synth_")
    os.makedirs(tmp, exist_ok=True)
    ck = Checker()
    P = build_plant()
    e = expectations(P)
    print(f"planted: c = {P['c']}, lifetimes {P['L'].min():.1f} to {P['L'].max():.1f} cycles, "
          f"s1 {100 * e['s1']:.3f}, s2 {100 * e['s2']:.3f}, s_b {100 * e['s_b']:.3f}, s_w {100 * e['s_w']:.3f} % per K, "
          f"beta {e['beta']:.6f}")
    d = write_files(os.path.join(tmp, "main"), P)
    check_layout(ck, d)
    out = os.path.join(tmp, "main.json")
    extra = ["--partA"] if a.quick else ["--parts", "all", "--v7-experiments", str(a.v7_experiments)]
    print("running ind7.py on the planted files ...", flush=True)
    r = run_ind7(d, out, extra)
    print(r.stdout.strip()[-2000:])
    if r.returncode != 0:
        print(r.stderr.strip()[-4000:])
        ck.ok("the main case runs", False, f"return code {r.returncode}")
        ck.report()
        return 1
    J = json.load(open(out))
    check_main(ck, J, e, P)
    check_scorecard(ck, J, full=not a.quick)
    if not a.quick:
        check_partB(ck, J)
        check_partC(ck, J, e)
    check_stops(ck, P, tmp)
    check_positive(ck, P, tmp, J)
    check_fallback(ck, tmp)
    if not a.quick:
        check_noise_coverage(ck, tmp)
    if a.json_out:
        shutil.copy(out, a.json_out)
        print("the main case's JSON copied to", a.json_out)
    good = ck.report()
    if not a.keep:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"SYNTHETIC TEST {'PASSED' if good else 'FAILED'} in {time.time() - t0:.0f} s")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
