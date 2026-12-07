"""Independent checker of Stage 7, Part A: the reader, check V1, the lifetimes, the levers, their intervals and the
power (DECISIONS.md D101 to D105, and V1 of D108). This checker's own code, written from the decisions alone.

Signs: s = -d ln L / dT, positive when the warmer cell lives shorter; levers are carried per K internally and
written in % per K (keys ending in _pct_per_K).
"""
import math
import os

import numpy as np
import scipy.io as sio

import ind7_common as CM
import ind7_stats as ST

Z196 = 1.96
T3 = 3.182                        # D103 (3): t(3) as registered
N_BOOT = 100_000                  # D103 (2)
N_BATCH = 20                      # Monte Carlo standard deviation of every interval end from 20 batches
NGRID = np.arange(CM.N_CYCLES + 1, dtype=float)


class V1Stop(Exception):
    pass


# ================================================================================================ files and V1
SUBDIRS = ("", "Data", os.path.join("Cycling_Characterisation", "Data"))


def find_files(data_dir):
    out = {}
    for name in CM.DATA_FILES:
        hits = [os.path.join(data_dir, s, name) for s in SUBDIRS if os.path.isfile(os.path.join(data_dir, s, name))]
        if len(hits) != 1:
            raise V1Stop(f"V1: {name} found {len(hits)} times under {data_dir} (looked in {SUBDIRS})")
        out[name] = hits[0]
    return out


def manifest(paths, synthetic):
    """D108 V1: every file's size and SHA-256 against inputs/naylor2024/MANIFEST.md before it is read. With
    synthetic files (--synthetic-files) a mismatch is recorded and does not stop the run."""
    CM.check_manifest_md()
    rec, ok_all = {}, True
    for name, fn in paths.items():
        size, sha = os.path.getsize(fn), CM.sha256_file(fn)
        want_size, want_sha = CM.DATA_FILES[name]
        ok = size == want_size and sha == want_sha
        rec[name] = {"path": fn, "bytes": size, "sha256": sha, "manifest_bytes": want_size, "manifest_sha256": want_sha, "match": ok}
        ok_all = ok_all and ok
    rec["all_match"] = ok_all
    rec["synthetic_files_flag"] = bool(synthetic)
    if not ok_all and not synthetic:
        raise V1Stop("V1: a file's size or SHA-256 differs from inputs/naylor2024/MANIFEST.md")
    return rec


def _get(obj, name, where):
    if not hasattr(obj, name):
        raise V1Stop(f"V1: {where}.{name} not found")
    return getattr(obj, name)


def _arr(x, where):
    try:
        return np.array(x, dtype=float)
    except (TypeError, ValueError):
        raise V1Stop(f"V1: {where} is not a numeric array")


def load(paths):
    """Reads output_data_cell.(pack).closs01C, Ah_Throughput.(pack).throughput_tot_cumsum and
    throughput_dch_cumsum, and Ah_Break.(pack) (for V1 only). loadmat loads each struct whole; nothing else of it
    is used, printed or written."""
    kw = dict(squeeze_me=True, struct_as_record=False)
    cl = sio.loadmat(paths["Cell_Capacity_Loss_Data.mat"], variable_names=["output_data_cell"], **kw)
    th = sio.loadmat(paths["Ah_Throughput.mat"], variable_names=["Ah_Throughput"], **kw)
    br = sio.loadmat(paths["Ah_Break.mat"], variable_names=["Ah_Break"], **kw)
    for d, v, f in ((cl, "output_data_cell", "Cell_Capacity_Loss_Data.mat"), (th, "Ah_Throughput", "Ah_Throughput.mat"),
                    (br, "Ah_Break", "Ah_Break.mat")):
        if v not in d:
            raise V1Stop(f"V1: variable {v} not in {f}")
    data = {}
    for p in CM.PACKS:
        f = p["folder"]
        cpk = _get(cl["output_data_cell"], f, "output_data_cell")
        tpk = _get(th["Ah_Throughput"], f, "Ah_Throughput")
        data[p["id"]] = {
            "closs01C": _arr(_get(cpk, "closs01C", f"output_data_cell.{f}"), f"output_data_cell.{f}.closs01C"),
            "tot": _arr(_get(tpk, "throughput_tot_cumsum", f"Ah_Throughput.{f}"), f"Ah_Throughput.{f}.throughput_tot_cumsum"),
            "dch": _arr(_get(tpk, "throughput_dch_cumsum", f"Ah_Throughput.{f}"), f"Ah_Throughput.{f}.throughput_dch_cumsum"),
            "brk": _arr(_get(br["Ah_Break"], f, "Ah_Break"), f"Ah_Break.{f}"),
        }
    return data


def v1(data):
    """D108 V1 and D102 (1). Stops (V1Stop) on: closs01C not 17 by 3; a non-finite value or mixed signs (a zero
    counts as not of the column's sign) in a cell's column (columns 2 and 3); throughput_tot_cumsum not 2000 by 4,
    or its columns 2 and 3 non-finite or decreasing; Ah_Break not 17 by 4 or not equal, to 1e-9 Ah in every pack
    and column, to a row of zeros and rows 125, 250, ..., 2000 of throughput_tot_cumsum. Column 1 of closs01C is
    recorded. Returns the record and the arrays Q (12 x 17, Ah), A (12 x 2001, Ah, A[i, n] = row n, A[i, 0] = 0)
    and the last rows of throughput_dch_cumsum."""
    rec = {"packs": {}}
    Q = np.full((12, CM.CHECKS), np.nan)
    A = np.full((12, CM.N_CYCLES + 1), np.nan)
    dch_last = np.full(12, np.nan)
    for p in CM.PACKS:
        d = data[p["id"]]
        r = {"folder": p["folder"], "name": p["name"]}
        cl = d["closs01C"]
        if cl.shape != (17, 3):
            raise V1Stop(f"V1: closs01C of {p['name']} is {cl.shape}, not 17 by 3")
        c1 = cl[:, 0]
        # Column 1 is recorded, not checked (FLAGS.md): D102 (1) ties the stops to a cell's column; the two
        # booleans say whether column 1 would also pass the finiteness and one-sign rules read over all of closs01C.
        r["closs01C_col1"] = c1.tolist()
        r["closs01C_col1_summary"] = {"finite": int(np.isfinite(c1).sum()), "negative": int((c1 < 0).sum()),
                                      "zero": int((c1 == 0).sum()), "positive": int((c1 > 0).sum())}
        r["closs01C_col1_all_finite"] = bool(np.all(np.isfinite(c1)))
        r["closs01C_col1_one_sign"] = bool(np.all(c1 < 0) or np.all(c1 > 0))
        for j, pos in ((1, "B1"), (2, "B2")):
            col = cl[:, j]
            i = CM.cell_index(p["id"], pos)
            if not np.all(np.isfinite(col)):
                raise V1Stop(f"V1: closs01C of {p['name']} {pos} ({CM.CELL_NAMES[i]}) holds a non-finite value")
            if np.all(col < 0):
                Q[i] = -col
                r[f"closs01C_sign_{pos}"] = "negative: Q = -closs01C"
            elif np.all(col > 0):
                Q[i] = col
                r[f"closs01C_sign_{pos}"] = "positive: Q = closs01C"
            else:
                raise V1Stop(f"V1: closs01C of {p['name']} {pos} ({CM.CELL_NAMES[i]}) has mixed signs "
                             f"(a zero counts as a sign of its own)")
        tot = d["tot"]
        if tot.shape != (CM.N_CYCLES, 4):
            raise V1Stop(f"V1: throughput_tot_cumsum of {p['name']} is {tot.shape}, not 2000 by 4")
        for j, pos in ((1, "B1"), (2, "B2")):
            col = tot[:, j]
            i = CM.cell_index(p["id"], pos)
            if not np.all(np.isfinite(col)):
                raise V1Stop(f"V1: throughput_tot_cumsum of {p['name']} {pos} holds a non-finite value")
            if not np.all(np.diff(col) >= -1e-9):          # D111 (amended after the first V1 stop)
                raise V1Stop(f"V1: throughput_tot_cumsum of {p['name']} {pos} decreases")
            A[i, 0] = 0.0
            A[i, 1:] = col
        r["throughput_tot_cumsum_first_row_nonnegative"] = bool(tot[0, 1] >= 0 and tot[0, 2] >= 0)
        dch = d["dch"]
        if dch.ndim != 2 or dch.shape[1] != 4:
            raise V1Stop(f"V1: throughput_dch_cumsum of {p['name']} is {dch.shape}, not N by 4")
        r["throughput_dch_cumsum_rows"] = int(dch.shape[0])
        r["throughput_dch_cumsum_rows_as_structure_json"] = int(dch.shape[0]) == CM.DCH_ROWS[p["folder"]]
        for j, pos in ((1, "B1"), (2, "B2")):
            dch_last[CM.cell_index(p["id"], pos)] = dch[-1, j]
        brk = d["brk"]
        if brk.shape != (17, 4):
            raise V1Stop(f"V1: Ah_Break of {p['name']} is {brk.shape}, not 17 by 4")
        cons = np.vstack([np.zeros((1, 4)), tot[124::125, :]])
        both_nan = np.isnan(brk) & np.isnan(cons)
        diff = np.abs(brk - cons)
        diff[both_nan] = 0.0
        if not np.all(np.isfinite(diff)) or diff.max() > 1e-9:
            raise V1Stop(f"V1: Ah_Break of {p['name']} differs from the authors' construction "
                         f"(largest difference {np.nanmax(diff) if np.any(np.isfinite(diff)) else 'nan'} Ah)")
        r["ah_break_max_abs_diff_Ah"] = float(diff.max())
        r["ah_break_positions_nan_in_both"] = int(both_nan.sum())
        rec["packs"][p["id"]] = r
    rec["pass"] = True
    return rec, Q, A, dch_last


# ================================================================================================ definitions
def common_level(m):
    """D102 (3): c = floor(100 m + 1e-9) / 100."""
    return math.floor(100.0 * m + 1e-9) / 100.0


def crossing(l, c, k0):
    """D102 (4): the first check k >= k0 + 1 with l[k] >= c, f = (c - l[k - 1]) / (l[k] - l[k - 1]); returns
    (k*, f, 125 (k* - 1 + f)), the cycle count at the crossing; None if no check reaches c."""
    for k in range(k0 + 1, CM.CHECKS):
        if l[k] >= c:
            den = l[k] - l[k - 1]
            if not den > 0:
                return k, float("nan"), float("nan")
            f = (c - l[k - 1]) / den
            return k, f, CM.CYC_PER_CHECK * (k - 1 + f)
    return None


def A_checkgrid(Ai, k, f):
    """D102 (4): A(i, 125 (k - 1)) + f [A(i, 125 k) - A(i, 125 (k - 1))]."""
    a0, a1 = Ai[CM.CYC_PER_CHECK * (k - 1)], Ai[CM.CYC_PER_CHECK * k]
    return a0 + f * (a1 - a0)


def A_wholecycle(Ai, x, extrapolate=False):
    """D103 (2): A(i, n) interpolated linearly between whole cycles; beyond cycle 2000 numpy's interp holds A(2000)
    (registered reading here), or, beside, extends A linearly at the mean rate of the last check interval."""
    v = np.interp(x, NGRID, Ai)
    if extrapolate:
        slope = (Ai[CM.N_CYCLES] - Ai[CM.N_CYCLES - CM.CYC_PER_CHECK]) / CM.CYC_PER_CHECK
        v = np.where(np.asarray(x) > CM.N_CYCLES, Ai[CM.N_CYCLES] + (np.asarray(x) - CM.N_CYCLES) * slope, v)
    return v


def _M(T, m20, m32, m45):
    """The uniform packs' mean ln L interpolated linearly in T between 20, 32.5 and 45 C (D102 (10), beside)."""
    if T == 20.0:
        return m20
    if T == 32.5:
        return m32
    if T == 45.0:
        return m45
    if 20.0 < T < 32.5:
        return m20 + (T - 20.0) / 12.5 * (m32 - m20)
    if 32.5 < T < 45.0:
        return m32 + (T - 32.5) / 12.5 * (m45 - m32)
    raise ValueError("temperature outside 20 to 45 C")


def derive(y, cycles=False):
    """Every derived number of D102 (8) to (12) from a 12-vector (or an N x 12 array) y in the place of ln L.
    Levers per K. With cycles=True, exp(y) is a lifetime in cycles and the warm-minus-cool differences in cycles
    are added."""
    y = np.asarray(y, dtype=float)
    g = lambda pid, pos: y[..., CM.cell_index(pid, pos)]
    TP = {pid: CM.PACK_BY_ID[pid]["T"][0] for pid in CM.UNIFORM_IDS}
    m = {pid: 0.5 * (g(pid, "B1") + g(pid, "B2")) for pid in CM.UNIFORM_IDS}
    m20, m32, m45 = m["P20"], m["P32p5"], m["P45"]
    out = {"m20": m20, "m32p5": m32, "m45": m45,
           "s1": -(m32 - m20) / (TP["P32p5"] - TP["P20"]),
           "s2": -(m45 - m32) / (TP["P45"] - TP["P32p5"]),
           "sb": -(m45 - m20) / (TP["P45"] - TP["P20"])}
    d, dT, pint = {}, {}, {}
    for pid in CM.HELD_IDS:
        w, c, Tw, Tc = CM.held_roles(pid)
        d[pid] = y[..., w] - y[..., c]
        dT[pid] = Tw - Tc
        pint[pid] = _M(Tw, m20, m32, m45) - _M(Tc, m20, m32, m45)
        out[f"{pid}.d"] = d[pid]
        out[f"{pid}.s"] = -d[pid] / dT[pid]
        out[f"{pid}.p_registered"] = -out["sb"] * dT[pid]
        out[f"{pid}.p_interp"] = pint[pid]
        if cycles:
            out[f"{pid}.dL_cycles"] = np.exp(y[..., w]) - np.exp(y[..., c])
    S_dd = sum(dT[p] * d[p] for p in CM.HELD_IDS)
    S_TT = sum(dT[p] ** 2 for p in CM.HELD_IDS)
    out["sw"] = -S_dd / S_TT
    num = sum(out[f"{p}.p_registered"] * d[p] for p in CM.HELD_IDS)
    den = sum(out[f"{p}.p_registered"] ** 2 for p in CM.HELD_IDS)
    numi = sum(pint[p] * d[p] for p in CM.HELD_IDS)
    deni = sum(pint[p] ** 2 for p in CM.HELD_IDS)
    with np.errstate(invalid="ignore", divide="ignore"):
        out["beta"] = np.where(den != 0, num / np.where(den != 0, den, 1.0), np.nan) if np.ndim(den) else (num / den if den != 0 else float("nan"))
        out["beta_interp"] = np.where(deni != 0, numi / np.where(deni != 0, deni, 1.0), np.nan) if np.ndim(deni) else (numi / deni if deni != 0 else float("nan"))
    out["tau"] = 0.5 * (d["Pp25"] + d["Pm25"])
    out["pi"] = 0.5 * (d["Pm25"] - d["Pp25"])
    out["spf"] = -out["tau"] / 25.0
    for pid in CM.UNIFORM_IDS:
        a, b = g(pid, "B1"), g(pid, "B2")
        out[f"{pid}.pi_u"] = a - b
        out[f"{pid}.pair_diff"] = 2.0 * np.abs(np.tanh(0.5 * (a - b)))     # = |L1 - L2| / mean(L1, L2)
    return out


def sigma_uniform(y):
    """D103 (1): sigma^2 = sum over the three uniform packs of (y_B1 - y_B2)^2 / 6; sd(e)_u = sqrt(2) sigma."""
    s2 = sum((y[CM.cell_index(p, "B1")] - y[CM.cell_index(p, "B2")]) ** 2 for p in CM.UNIFORM_IDS) / 6.0
    return math.sqrt(s2)


LEVERS = ("s1", "s2", "sb", "sw", "spf")


def interval(x, nb=N_BATCH):
    """The 2.5th and 97.5th percentiles (numpy's linear interpolation) over the finite draws, and the Monte Carlo
    standard deviation of each end from nb equal batches (the batch ends' standard deviation over sqrt(nb))."""
    x = np.asarray(x, dtype=float)
    ok = np.isfinite(x)
    if ok.sum() < 10:
        return {"ci95": [float("nan"), float("nan")], "mc_sd": [float("nan"), float("nan")], "draws_used": int(ok.sum()),
                "draws_left_out": int((~ok).sum())}
    lo, hi = np.percentile(x[ok], [2.5, 97.5])
    bs = len(x) // nb
    ends = []
    for b in range(nb):
        xb = x[b * bs:(b + 1) * bs]
        xb = xb[np.isfinite(xb)]
        ends.append(np.percentile(xb, [2.5, 97.5]))
    ends = np.array(ends)
    mc = ends.std(axis=0, ddof=1) / math.sqrt(nb)
    return {"ci95": [float(lo), float(hi)], "mc_sd": [float(mc[0]), float(mc[1])], "draws_used": int(ok.sum()),
            "draws_left_out": int((~ok).sum())}


def _scale_pct(rec):
    return {"ci95": [100.0 * v for v in rec["ci95"]], "mc_sd": [100.0 * v for v in rec["mc_sd"]],
            "draws_used": rec["draws_used"], "draws_left_out": rec["draws_left_out"]}


def bootstrap(y, sigma, mode, gen, cycles=False, Ah=None, n=N_BOOT):
    """D103 (2) (mode 'chi2': sigma*^2 = 3 sigma^2 / X, X chi-square with 3 degrees of freedom) or D103 (3) (mode
    'fixed': sigma* = sigma, the floor's cell scale). Each cell's y* = y + sigma* z, z standard normal, independent
    across the twelve cells; every derived number recomputed; intervals with Monte Carlo standard deviations.
    Ah: the cells' A grids (12 x 2001), for the warm-minus-cool lifetime differences in Ah through each cell's own
    A(i, n) interpolated linearly between whole cycles."""
    if mode == "chi2":
        X = gen.chisquare(3.0, size=n)
        sig = np.sqrt(3.0 * sigma ** 2 / X)
    else:
        sig = np.full(n, float(sigma))
    z = gen.standard_normal((n, 12))
    ys = y[None, :] + sig[:, None] * z
    with np.errstate(over="ignore", invalid="ignore"):
        D = derive(ys, cycles=cycles)
    out = {"draws": n, "mode": mode, "sigma_cell": float(sigma) if mode != "chi2" else None,
           "sb_zero_draws_left_out_of_beta": int(np.sum(D["sb"] == 0.0))}
    for k in LEVERS:
        out[k + "_pct_per_K"] = _scale_pct(interval(D[k]))
    for k in ("beta", "beta_interp", "tau", "pi"):
        out[k] = interval(D[k])
    for pid in CM.HELD_IDS:
        out[pid] = {"d": interval(D[f"{pid}.d"]), "s_pct_per_K": _scale_pct(interval(D[f"{pid}.s"]))}
        if cycles:
            out[pid]["dL_cycles"] = interval(D[f"{pid}.dL_cycles"])
        if Ah is not None:
            w, c, _, _ = CM.held_roles(pid)
            with np.errstate(over="ignore", invalid="ignore"):
                Lw, Lc = np.exp(ys[:, w]), np.exp(ys[:, c])
            for ext, key in ((False, "dL_Ah"), (True, "dL_Ah_extrapolated_beyond_2000")):
                v = A_wholecycle(Ah[w], Lw, ext) - A_wholecycle(Ah[c], Lc, ext)
                out[pid][key] = interval(v)
            out[pid]["draws_beyond_2000_cycles"] = {"warm": int(np.sum(Lw > CM.N_CYCLES)), "cool": int(np.sum(Lc > CM.N_CYCLES))}
    for pid in CM.UNIFORM_IDS:
        out[pid] = {"pair_diff": interval(D[f"{pid}.pair_diff"]), "pi_u": interval(D[f"{pid}.pi_u"])}
    return out


def stage2_form(D, sigma):
    """D103 (3): s +- 1.96 se and +- 3.182 se, se = sigma sqrt(1/2 + 1/2) / dT, for the between-pack levers;
    beside (not registered), the same form for the within-pack levers: se(s_p) = sigma sqrt(2) / dT_p,
    se(s_w) = sigma sqrt(2 / sum dT^2), se(s_pf) = sigma / 25."""
    def iv(s, se):
        return {"value_pct_per_K": 100 * s, "se_pct_per_K": 100 * se,
                "ci95_z196_pct_per_K": [100 * (s - Z196 * se), 100 * (s + Z196 * se)],
                "ci95_t3_pct_per_K": [100 * (s - T3 * se), 100 * (s + T3 * se)]}
    out = {"s1": iv(D["s1"], sigma * math.sqrt(0.5 + 0.5) / 12.5),
           "s2": iv(D["s2"], sigma * math.sqrt(0.5 + 0.5) / 12.5),
           "sb": iv(D["sb"], sigma * math.sqrt(0.5 + 0.5) / 25.0)}
    S_TT = sum((CM.held_roles(p)[2] - CM.held_roles(p)[3]) ** 2 for p in CM.HELD_IDS)
    gen = {"sw": iv(D["sw"], sigma * math.sqrt(2.0 / S_TT)), "spf": iv(D["spf"], sigma / 25.0)}
    for p in CM.HELD_IDS:
        _, _, Tw, Tc = CM.held_roles(p)
        gen[p] = iv(D[f"{p}.s"], sigma * math.sqrt(2.0) / (Tw - Tc))
    out["beside_within_pack_generalised"] = gen
    return out


def point_record(D, cycles=False):
    rec = {k + "_pct_per_K": 100.0 * float(D[k]) for k in LEVERS}
    rec.update({"beta": float(D["beta"]), "beta_interp": float(D["beta_interp"]), "tau": float(D["tau"]),
                "pi": float(D["pi"]), "means": {"P20": float(D["m20"]), "P32p5": float(D["m32p5"]), "P45": float(D["m45"])}})
    for pid in CM.HELD_IDS:
        w, c, Tw, Tc = CM.held_roles(pid)
        rec[pid] = {"warm_cell": CM.CELL_NAMES[w], "cool_cell": CM.CELL_NAMES[c], "T_warm_C": Tw, "T_cool_C": Tc,
                    "dT_K": Tw - Tc, "d": float(D[f"{pid}.d"]), "s_pct_per_K": 100.0 * float(D[f"{pid}.s"]),
                    "p_registered": float(D[f"{pid}.p_registered"]), "p_interp": float(D[f"{pid}.p_interp"])}
        if cycles:
            rec[pid]["dL_cycles"] = float(D[f"{pid}.dL_cycles"])
    for pid in CM.UNIFORM_IDS:
        rec[pid] = {"B1": CM.PACK_BY_ID[pid]["cells"][0], "B2": CM.PACK_BY_ID[pid]["cells"][1],
                    "pi_u": float(D[f"{pid}.pi_u"]), "pair_diff": float(D[f"{pid}.pair_diff"])}
    return rec


def analyse_form(name, y, floors, cycles=False, Ah=None, n_boot=N_BOOT, do_boot=True):
    """One form (y in the place of ln L): point values, sigma, Stage 2's form, and the three bootstraps."""
    y = np.asarray(y, dtype=float)
    rec = {"y_by_cell": {CM.CELL_NAMES[i]: float(y[i]) for i in range(12)}}
    if not np.all(np.isfinite(y)):
        rec["defined"] = False
        rec["note"] = "a cell's value in this form is not finite; the form is not evaluated"
        return rec, None
    rec["defined"] = True
    D = derive(y, cycles=cycles)
    rec["point"] = point_record(D, cycles=cycles)
    sigma = sigma_uniform(y)
    rec["sigma"] = sigma
    rec["sd_e_u"] = math.sqrt(2.0) * sigma
    rec["stage2_form"] = stage2_form(D, sigma)
    if do_boot:
        rec["bootstrap_chi2"] = bootstrap(y, sigma, "chi2", CM.rng(f"boot_{name}_chi2"), cycles, Ah, n_boot)
        rec["bootstrap_chi2"]["seed"] = CM.seed_record(f"boot_{name}_chi2")
        for fl, key in (("Geslin", "geslin"), ("KIT", "kit")):
            sc = floors[fl]["sd_e"] / math.sqrt(2.0)
            b = bootstrap(y, sc, "fixed", CM.rng(f"boot_{name}_{key}"), cycles, Ah, n_boot)
            b["seed"] = CM.seed_record(f"boot_{name}_{key}")
            rec[f"bootstrap_fixed_{key}"] = b
    return rec, D


# ================================================================================================ Part A
def run(data_dir, synthetic, floors, n_boot=N_BOOT, v5_reps=20):
    out = {}
    CM.check_setpoints_csv()
    paths = find_files(data_dir)
    out["manifest"] = manifest(paths, synthetic)
    data = load(paths)
    v1rec, Q, A, dch_last = v1(data)
    out["V1"] = v1rec

    # ---- loss, level, lifetimes (D102 (1) to (5))
    l = 1.0 - Q / Q[:, :1]
    final = l[:, 16]
    m = float(np.min(final))
    c = common_level(m)
    finite_cols = [k for k in range(CM.CHECKS) if np.all(np.isfinite(l[:, k]))]
    J = max(finite_cols)
    lam = l[:, J]
    out["m"] = m
    out["c"] = c
    out["J"] = J
    out["fallback_applies"] = bool(c < 0.02)
    out["scored_form"] = "lambda" if c < 0.02 else "reg"
    cells = {}
    L = np.full(12, np.nan)
    LAh = np.full(12, np.nan)
    LAh_wc = np.full(12, np.nan)
    kst = [None] * 12
    fst = [float("nan")] * 12
    for i in range(12):
        r = crossing(l[i], c, 0)
        if r is None:
            raise SystemExit(f"cell {CM.CELL_NAMES[i]} does not reach c = {c}")
        k, f, x = r
        kst[i], fst[i] = k, f
        L[i] = x
        LAh[i] = A_checkgrid(A[i], k, f)
        LAh_wc[i] = float(A_wholecycle(A[i], x))
    # ---- without the first interval (D104 (2))
    lp = 1.0 - Q / Q[:, 1:2]
    mp = float(np.min(lp[:, 16]))
    cp = common_level(mp)
    Lp = np.full(12, np.nan)
    kp, fp = [None] * 12, [float("nan")] * 12
    for i in range(12):
        r = crossing(lp[i], cp, 1)
        if r is None:
            raise SystemExit(f"cell {CM.CELL_NAMES[i]} does not reach c' = {cp}")
        kp[i], fp[i] = r[0], r[1]
        Lp[i] = r[2] - CM.CYC_PER_CHECK
    out["without_first_interval"] = {"m_prime": mp, "c_prime": cp}
    A2000 = A[:, CM.N_CYCLES]
    for i in range(12):
        pid = CM.PACKS[i // 2]["id"]
        cells[CM.CELL_NAMES[i]] = {
            "pack": CM.PACKS[i // 2]["name"], "pack_id": pid, "position": "B1" if i % 2 == 0 else "B2",
            "T_set_C": float(CM.CELL_T[i]), "Q0_Ah": float(Q[i, 0]), "Q_Ah": Q[i].tolist(), "loss": l[i].tolist(),
            "l1": float(l[i, 1]), "final_loss": float(final[i]), "lambda": float(lam[i]),
            "neg_ln_lambda": float(-math.log(lam[i])) if lam[i] > 0 else float("nan"),
            "neg_ln_l1": float(-math.log(l[i, 1])) if l[i, 1] > 0 else float("nan"),
            "k_star": kst[i], "f": fst[i], "L_cycles": float(L[i]),
            "ln_L": float(math.log(L[i])) if L[i] > 0 else float("nan"),
            "L_Ah": float(LAh[i]), "L_Ah_wholecycle_at_L": float(LAh_wc[i]),
            "throughput_tot_Ah": float(A2000[i]), "throughput_dch_Ah": float(dch_last[i]),
            "k_star_prime": kp[i], "f_prime": fp[i], "L_prime_cycles_from_125": float(Lp[i]),
            "loss_prime": lp[i, 1:].tolist(),
        }
    out["cells"] = cells

    # ---- the forms
    with np.errstate(divide="ignore", invalid="ignore"):
        y_reg = np.where(L > 0, np.log(np.where(L > 0, L, 1.0)), np.nan)
        y_rate = np.where(l[:, 1] > 0, -np.log(np.where(l[:, 1] > 0, l[:, 1], 1.0)), np.nan)
        y_nof = np.where(Lp > 0, np.log(np.where(Lp > 0, Lp, 1.0)), np.nan)
        y_lam = np.where(lam > 0, -np.log(np.where(lam > 0, lam, 1.0)), np.nan)
    forms = {}
    D_by = {}
    forms["reg"], D_by["reg"] = analyse_form("reg", y_reg, floors, cycles=True, Ah=A, n_boot=n_boot)
    forms["rate"], D_by["rate"] = analyse_form("rate", y_rate, floors, n_boot=n_boot)
    forms["nofirst"], D_by["nofirst"] = analyse_form("nofirst", y_nof, floors, cycles=True, n_boot=n_boot)
    forms["lambda"], D_by["lambda"] = analyse_form("lambda", y_lam, floors, n_boot=n_boot)
    forms["reg"]["description"] = "registered: ln L, L in cycles to the common level c (D102 (4))"
    forms["rate"]["description"] = "rate form of the first interval: -ln l(i, 1) in the place of ln L (D104 (1))"
    forms["nofirst"]["description"] = "without the first interval: ln L', L' in cycles from 125 to c' (D104 (2))"
    forms["lambda"]["description"] = "-ln lambda(i), lambda = l(i, J), in the place of ln L (D102 (5))"
    out["forms"] = forms

    # ---- held-apart packs: lifetimes in cycles and Ah, shares (D102 (7), D103 (5))
    packs = {}
    sh = {"tot": {}, "dch": {}, "early": {}, "early_checkgrid": {}}

    def shares(i, j):
        """shares of cell i in the pack (i, j): total, discharge, up to the earlier crossing (whole cycles and,
        beside, the check grid of the earlier cell)."""
        st = A2000[i] / (A2000[i] + A2000[j])
        sd = dch_last[i] / (dch_last[i] + dch_last[j])
        x = min(L[i], L[j])
        ai, aj = float(A_wholecycle(A[i], x)), float(A_wholecycle(A[j], x))
        e = i if L[i] <= L[j] else j
        bi, bj = A_checkgrid(A[i], kst[e], fst[e]), A_checkgrid(A[j], kst[e], fst[e])
        return {"tot": st, "dch": sd, "early": ai / (ai + aj), "early_checkgrid": bi / (bi + bj),
                "earlier_crossing_cycles": x, "earlier_cell": CM.CELL_NAMES[e],
                "A_upto_earlier_wholecycle_Ah": [ai, aj], "A_upto_earlier_checkgrid_Ah": [bi, bj]}

    for pid in CM.UNIFORM_IDS:
        i, j = CM.cell_index(pid, "B1"), CM.cell_index(pid, "B2")
        s = shares(i, j)
        packs[pid] = {"name": CM.PACK_BY_ID[pid]["name"], "B1": CM.CELL_NAMES[i], "B2": CM.CELL_NAMES[j],
                      "share_B1": {k: s[k] for k in sh}, "earlier_crossing_cycles": s["earlier_crossing_cycles"],
                      "L_cycles": [float(L[i]), float(L[j])], "L_Ah": [float(LAh[i]), float(LAh[j])],
                      "final_loss": [float(final[i]), float(final[j])], "throughput_tot_Ah": [float(A2000[i]), float(A2000[j])]}
        for k in sh:
            sh[k][pid] = s[k]
    sd_sh = {k: math.sqrt(sum((sh[k][p] - 0.5) ** 2 for p in CM.UNIFORM_IDS) / 3.0) for k in sh}
    out["sd_sh"] = {"registered_from_total_shares": sd_sh["tot"], "beside_from_discharge_shares": sd_sh["dch"],
                    "beside_from_shares_upto_earlier_crossing": sd_sh["early"],
                    "beside_from_shares_upto_earlier_crossing_checkgrid": sd_sh["early_checkgrid"]}
    scored = out["scored_form"]
    y_sc = y_lam if scored == "lambda" else y_reg
    for pid in CM.HELD_IDS:
        w, c_, Tw, Tc = CM.held_roles(pid)
        s = shares(w, c_)
        rec = {"name": CM.PACK_BY_ID[pid]["name"], "warm_cell": CM.CELL_NAMES[w], "cool_cell": CM.CELL_NAMES[c_],
               "T_warm_C": Tw, "T_cool_C": Tc, "dT_K": Tw - Tc,
               "L_cycles": {"warm": float(L[w]), "cool": float(L[c_])},
               "L_Ah": {"warm": float(LAh[w]), "cool": float(LAh[c_])},
               "dL_cycles_warm_minus_cool": float(L[w] - L[c_]),
               "dL_Ah_warm_minus_cool": float(LAh[w] - LAh[c_]),
               "dL_Ah_wholecycle_at_L_warm_minus_cool": float(LAh_wc[w] - LAh_wc[c_]),
               "final_loss": {"warm": float(final[w]), "cool": float(final[c_])},
               "throughput_tot_Ah": {"warm": float(A2000[w]), "cool": float(A2000[c_])},
               "throughput_dch_Ah": {"warm": float(dch_last[w]), "cool": float(dch_last[c_])},
               "share_warm_tot": s["tot"], "share_warm_dch": s["dch"],
               "share_warm_upto_earlier_crossing": s["early"],
               "share_warm_upto_earlier_crossing_checkgrid": s["early_checkgrid"],
               "earlier_crossing_cycles": s["earlier_crossing_cycles"], "earlier_cell": s["earlier_cell"]}
        for key, kind in (("share_warm_tot", "tot"), ("share_warm_dch", "dch"),
                          ("share_warm_upto_earlier_crossing", "early"),
                          ("share_warm_upto_earlier_crossing_checkgrid", "early_checkgrid")):
            v = rec[key]
            rec[key + "_ci95_z196"] = [v - Z196 * sd_sh["tot"], v + Z196 * sd_sh["tot"]]
            rec[key + "_ci95_t3"] = [v - T3 * sd_sh["tot"], v + T3 * sd_sh["tot"]]
            if kind != "tot":
                rec[key + "_ci95_z196_own_kind_sd_sh"] = [v - Z196 * sd_sh[kind], v + Z196 * sd_sh[kind]]
                rec[key + "_ci95_t3_own_kind_sd_sh"] = [v - T3 * sd_sh[kind], v + T3 * sd_sh[kind]]
        # the ageing difference with or against throughput (registered: total shares; scored form's order, which is
        # the order of L unless the fallback of D102 (5) applies; the order of L in cycles is recorded beside)
        warm_first = bool(y_sc[w] < y_sc[c_])
        rec["warm_reaches_first_scored_form"] = warm_first
        rec["warm_reaches_first_by_L_cycles"] = bool(L[w] < L[c_])
        if s["tot"] == 0.5:
            rec["ageing_vs_throughput"] = "undefined (equal shares)"
        else:
            larger_is_warm = s["tot"] > 0.5
            rec["ageing_vs_throughput"] = "with" if (larger_is_warm == warm_first) else "against"
        packs[pid] = rec
    out["packs"] = packs

    # ---- each cell's own lifetime range (D103 (4))
    sig_reg = forms["reg"].get("sigma")
    for i in range(12):
        cr = cells[CM.CELL_NAMES[i]]
        if sig_reg is not None and np.isfinite(L[i]):
            cr["L_range_uniform_sigma"] = [float(L[i] * math.exp(-Z196 * sig_reg)), float(L[i] * math.exp(Z196 * sig_reg))]
            for fl in ("Geslin", "KIT"):
                sc = floors[fl]["sd_e"] / math.sqrt(2.0)
                cr[f"L_range_{fl}_cell_scale"] = [float(L[i] * math.exp(-Z196 * sc)), float(L[i] * math.exp(Z196 * sc))]

    # ---- power (D105 (5)) and V5
    out["power"] = power_section(forms, D_by, floors, scored, v5_reps)
    return out, D_by


def power_section(forms, D_by, floors, scored, v5_reps):
    dT_held = np.array([CM.held_roles(p)[2] - CM.held_roles(p)[3] for p in CM.HELD_IDS])
    S = float(dT_held @ dT_held)
    res = {"sum_dT2_K2": S, "nc_needed": {"t_df2": ST.nc_needed(2), "t_df3": ST.nc_needed(3), "normal": ST.nc_needed(math.inf)}}
    noises = {"Geslin": floors["Geslin"]["sd_e"], "KIT": floors["KIT"]["sd_e"]}
    for fname in ("reg", scored):
        if forms[fname].get("defined"):
            noises[f"uniform_pairs_{fname}"] = forms[fname]["sd_e_u"]
    sb = None
    if D_by.get(scored) is not None:
        sb = float(D_by[scored]["sb"])
    res["s_b_used_for_beta_pct_per_K"] = 100 * sb if sb is not None else None
    for name, sd in noises.items():
        r = {"sd_e": sd, "between": {}, "within": {}}
        for dT in (12.5, 25.0):
            r["between"][f"dT_{dT:g}"] = {"t_df3_pct_per_K": 100 * ST.detectable_between(sd, dT, 3),
                                         "normal_pct_per_K": 100 * ST.detectable_between(sd, dT, math.inf)}
        r["within"] = {"stage5_calc_df2_pct_per_K": 100 * ST.detectable_within(sd, dT_held, 2),
                       "t_df3_pct_per_K": 100 * ST.detectable_within(sd, dT_held, 3),
                       "normal_pct_per_K": 100 * ST.detectable_within(sd, dT_held, math.inf)}
        if name in ("Geslin", "KIT"):
            sh = floors[name]
            reps = []
            for k in range(v5_reps):
                sim = ST.WithinSim(dT_held, sh["mu"], sh["sigma"], CM.rng("v5_sim", 0 if name == "Geslin" else 1, k))
                reps.append(sim.detectable(r["within"]["stage5_calc_df2_pct_per_K"] / 100.0))
            v = 100.0 * np.array(reps)
            calc = r["within"]["stage5_calc_df2_pct_per_K"]
            r["within"]["stage5_sim_df2_lognormal_pct_per_K"] = float(v.mean())   # the mean over the replicates
            r["within"]["stage5_sim_df2_lognormal_replicate_0_pct_per_K"] = float(v[0])
            r["within"]["stage5_sim_df2_lognormal_replicate_sd_pct_per_K"] = float(v.std(ddof=1)) if v5_reps > 1 else None
            r["within"]["stage5_sim_df2_lognormal_mc_sd_of_mean_pct_per_K"] = \
                float(v.std(ddof=1) / math.sqrt(v5_reps)) if v5_reps > 1 else None
            r["within"]["stage5_sim_df2_lognormal_replicates_pct_per_K"] = v.tolist()
            r["within"]["stage5_sim_replicates"] = v5_reps
            r["within"]["stage5_sim_datasets"] = 10_000
            r["within"]["stage5_sim_seeds"] = [CM.seed_record("v5_sim", 0 if name == "Geslin" else 1, k)
                                               for k in range(v5_reps)]
            r["V5_rel_diff"] = (r["within"]["stage5_sim_df2_lognormal_pct_per_K"] - calc) / calc
            r["V5_pass_within_15pct"] = abs(r["V5_rel_diff"]) <= 0.15
            r["V5_replicates_passing_within_15pct"] = int(np.sum(np.abs(v - calc) / calc <= 0.15))
            r["V5_note"] = ("the simulated value is the mean over the replicates, each of 10,000 synthetic datasets; "
                            "the replicates' spread says how far the 15 % rule's verdict turns on the seed")
        if sb is not None and sb != 0:
            r["beta_min"] = {k.replace("_pct_per_K", ""): (v / 100.0) / abs(sb)
                             for k, v in r["within"].items()
                             if k.endswith("_pct_per_K") and isinstance(v, float) and "sd" not in k}
        res[name] = r
    return res
