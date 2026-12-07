#!/usr/bin/env python3
"""Stage 7, check V4 (DECISIONS.md D108): synthetic files of the real layout, with planted capacities and throughput,
through the reader and Part A (src/stage7/s7_analysis.py). Run before any outcome of the dataset is opened.

Cases:
  1. exact plant: linear fade through zero, so each cell's L is planted exactly; known levers between packs, a known
     within-pack lever and recovery coefficient with a position term, known throughput shares and Ah. Every
     deterministic quantity must be recovered to 1e-9 relative (absolute 1e-12 near zero).
  2. noisy plants: the same structure with independent normal deviations in each cell's ln L; the registered
     bootstrap interval must cover the planted s_b, s_w, beta, s_pf and each d_p in most datasets (at least 9 of 12).
  3. V1 stops: mixed signs in a capacity column, a non-finite capacity, an Ah_Break mismatch of 1e-6 Ah, a decreasing
     throughput column, and a manifest mismatch must each stop the run.

The layout (variable paths, struct nesting, pack folders, dimensions, rows per pack) is read from
inputs/naylor2024/a0/structure.json, which Part A0 wrote without opening any value.

Usage: python3 -I tests/stage7_synthetic.py [--quick]
"""
import argparse, copy, hashlib, json, math, os, shutil, sys, tempfile

import numpy as np
import scipy.io as sio

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src", "stage7"))
import s7_common as C                       # noqa: E402
import s7_analysis as SA                    # noqa: E402

FAILS = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def close(a, b, rel=1e-9, ab=1e-12):
    return abs(a - b) <= max(ab, rel * max(abs(a), abs(b)))


def layout():
    s = json.load(open(os.path.join(C.A0, "structure.json")))
    rows = {}
    for f in s["files"]:
        if f["file"] == "Ah_Throughput.mat":
            for a in f["arrays"]:
                parts = a["path"].split(".")
                if len(parts) == 3 and a["class"] == "double":
                    rows.setdefault(parts[1], {})[parts[2]] = a["dims"]
    return rows


def plant(noise=None, rng=None):
    """Planted ln L per cell (setpoints.csv order) and per-cycle throughput per cell."""
    cl = C.cells()
    uni_L = {20.0: 1700.0, 32.5: 1450.0, 45.0: 620.0}
    uni_dev = {20.0: 0.03, 32.5: 0.02, 45.0: 0.04}               # B1 = mean + dev, B2 = mean - dev (ln L)
    beta, pi0, level = 0.8, -0.05, math.log(1000.0)
    sb = -(math.log(uni_L[45.0]) - math.log(uni_L[20.0])) / 25.0   # per K
    lnL = np.zeros(12)
    a = np.zeros(12)
    for i, c in enumerate(cl):
        if c["role"] == "uniform":
            lnL[i] = math.log(uni_L[c["T"]]) + (uni_dev[c["T"]] if c["position"] == "B1" else -uni_dev[c["T"]])
            a[i] = 9.8 if c["position"] == "B1" else 10.2
    for folder, ix in C.packs(cl).items():
        b1, b2 = cl[ix["B1"]], cl[ix["B2"]]
        if b1["T"] == b2["T"]:
            continue
        dT = abs(b1["T"] - b2["T"])
        warm_b1 = b1["T"] > b2["T"]
        d = -beta * sb * dT + (pi0 if warm_b1 else -pi0)          # ln L_warm - ln L_cool
        lw, lc = level + d / 2, level - d / 2
        lnL[ix["B1"]], lnL[ix["B2"]] = (lw, lc) if warm_b1 else (lc, lw)
        sw, sc = (11.4, 8.6) if dT > 20 else (10.6, 9.4)
        a[ix["B1"]], a[ix["B2"]] = (sw, sc) if warm_b1 else (sc, sw)
    if noise is not None:
        lnL = lnL + noise * rng.standard_normal(12)
    return cl, lnL, a, {"beta": beta, "pi0": pi0, "s_b": 100 * sb}


def build(dirpath, cl, lnL, a, c_target=0.04, tamper=None):
    """Write the three files with linear fade through zero: l(i, k) = r_i 125 k, r_i = c / L_i."""
    rows = layout()
    L = np.exp(lnL)
    if np.max(L) > 2000 * c_target / c_target or 2000 * c_target / L.max() >= c_target + 0.01:
        raise SystemExit("plant: the longest-lived cell must give c = c_target")
    out_cap, out_ah, out_brk = {}, {}, {}
    for folder, ix in C.packs(cl).items():
        closs = np.zeros((17, 3))
        tot = np.zeros((2000, 4))
        N = rows[folder]["throughput_dch_cumsum"][0]
        dch = np.zeros((N, 4))
        n = np.arange(1, 2001, dtype=float)
        tot[:, 0] = n
        dch[:, 0] = np.arange(1, N + 1)
        for pos, col in (("B1", 1), ("B2", 2)):
            i = ix[pos]
            Q0 = 4.90 + 0.01 * i
            r = c_target / L[i]
            Q = Q0 * (1.0 - r * 125.0 * np.arange(17))
            closs[:, col] = -Q
            tot[:, col] = a[i] * n
            dch[:, col] = 0.5 * a[i] * np.arange(1, N + 1)
        closs[:, 0] = closs[:, 1] + closs[:, 2]
        tot[:, 3] = tot[:, 1] + tot[:, 2]
        dch[:, 3] = dch[:, 1] + dch[:, 2]
        brk = np.vstack([np.zeros((1, 4)), tot[[125 * k - 1 for k in range(1, 17)], :]])
        if tamper == "mixed_sign" and folder == "Pack_2_08_19":
            closs[5, 1] = -closs[5, 1]
        if tamper == "nan" and folder == "Pack_3_09_03":
            closs[7, 2] = np.nan
        if tamper == "ah_break" and folder == "Pack_4_04_17":
            brk[9, 2] += 1e-6
        if tamper == "decreasing" and folder == "Pack_5_05_11":
            # a drop larger than any planted per-cycle step (8.6 to 11.4 Ah), so the column falls at row 1500
            tot[1500:, 1] -= 50.0
            brk = np.vstack([np.zeros((1, 4)), tot[[125 * k - 1 for k in range(1, 17)], :]])
        out_cap[folder] = {"closs2C": closs * 0.97, "closs1C": closs * 0.99, "closs01C": closs}
        out_ah[folder] = {"throughput_dch": np.diff(dch[:, :3], axis=0, prepend=0.0),
                          "throughput_chr": np.diff(dch[:, :3], axis=0, prepend=0.0),
                          "throughput_tot": np.diff(np.vstack([np.zeros((1, 4)), dch]), axis=0) * 2.0,
                          "throughput_dch_cumsum": dch, "throughput_chr_cumsum": dch.copy(),
                          "throughput_tot_cumsum": tot}
        out_brk[folder] = brk
    os.makedirs(dirpath, exist_ok=True)
    sio.savemat(os.path.join(dirpath, "Cell_Capacity_Loss_Data.mat"), {"output_data_cell": out_cap})
    sio.savemat(os.path.join(dirpath, "Ah_Throughput.mat"), {"Ah_Throughput": out_ah})
    sio.savemat(os.path.join(dirpath, "Ah_Break.mat"), {"Ah_Break": out_brk})
    exp = {}
    for name in C.FILES:
        p = os.path.join(dirpath, name)
        exp[name] = {"bytes": os.path.getsize(p), "sha256": C.sha256(p)}
    return exp


def layout_matches(dirpath):
    """The synthetic files have the real paths and dimensions of the arrays the analysis reads."""
    s = json.load(open(os.path.join(C.A0, "structure.json")))
    want = {}
    for f in s["files"]:
        if f["file"] in C.FILES:
            for a in f["arrays"]:
                if a["class"] == "double":
                    want[(f["file"], a["path"])] = a["dims"]
    got = {}
    for name in C.FILES:
        m = sio.loadmat(os.path.join(dirpath, name), squeeze_me=False, struct_as_record=False)
        top = [k for k in m if not k.startswith("__")][0]

        def walk(o, p):
            if isinstance(o, np.ndarray) and o.dtype == object and o.size == 1:
                o = o.flat[0]
            if hasattr(o, "_fieldnames"):
                for fn in o._fieldnames:
                    walk(getattr(o, fn), p + "." + fn)
            elif isinstance(o, np.ndarray) and o.dtype.kind == "f":
                got[(name, p)] = list(o.shape)
        walk(m[top], top)
    return all(got.get(k) == v for k, v in want.items()), len(want)


def expected_values(cl, lnL, a):
    """Independent arithmetic on the plant (no call into s7_analysis)."""
    ix = C.packs(cl)
    uni = {}
    held = {}
    for folder, p in ix.items():
        b1, b2 = p["B1"], p["B2"]
        if cl[b1]["T"] == cl[b2]["T"]:
            uni[cl[b1]["T"]] = (b1, b2)
        else:
            w, c = (b1, b2) if cl[b1]["T"] > cl[b2]["T"] else (b2, b1)
            held[cl[b1]["pack"]] = (w, c, cl[w]["T"] - cl[c]["T"])
    m = {T: (lnL[i] + lnL[j]) / 2 for T, (i, j) in uni.items()}
    e = {"s1": -100 * (m[32.5] - m[20.0]) / 12.5, "s2": -100 * (m[45.0] - m[32.5]) / 12.5,
         "s_b": -100 * (m[45.0] - m[20.0]) / 25.0}
    num = den = 0.0
    for name, (w, c, dT) in held.items():
        d = lnL[w] - lnL[c]
        e[f"d|{name}"] = d
        e[f"s_p|{name}"] = -100 * d / dT
        num += dT * d
        den += dT * dT
        e[f"dL_cycles|{name}"] = math.exp(lnL[w]) - math.exp(lnL[c])
        e[f"dL_Ah|{name}"] = a[w] * math.exp(lnL[w]) - a[c] * math.exp(lnL[c])
        e[f"share|{name}"] = a[w] / (a[w] + a[c])
    e["s_w"] = -100 * num / den
    e["beta"] = e["s_w"] / e["s_b"]
    e["tau"] = 0.5 * (e["d|P32.5/+25.0"] + e["d|P32.5/-25.0"])
    e["pi"] = 0.5 * (e["d|P32.5/-25.0"] - e["d|P32.5/+25.0"])
    e["s_pf"] = -100 * e["tau"] / 25.0
    sig2 = sum((lnL[i] - lnL[j]) ** 2 for (i, j) in uni.values()) / 6.0
    e["sigma"] = math.sqrt(sig2)
    for T, (i, j) in uni.items():
        Li, Lj = math.exp(lnL[i]), math.exp(lnL[j])
        pk = cl[i]["pack"]
        e[f"pair_diff|{pk}"] = abs(Li - Lj) / ((Li + Lj) / 2)
        e[f"pi_u|{pk}"] = lnL[i] - lnL[j]
    return e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="fewer bootstrap draws and noisy datasets")
    a = ap.parse_args()
    nboot = 20000 if a.quick else C.N_BOOT
    tmp = tempfile.mkdtemp(prefix="s7v4_")
    print("synthetic files in", tmp)
    # ---- case 1: exact plant
    cl, lnL, thr, truth = plant()
    d1 = os.path.join(tmp, "exact")
    exp = build(d1, cl, lnL, thr)
    ok, nw = layout_matches(d1)
    check(ok, f"the synthetic files carry the real paths and dimensions ({nw} arrays, from structure.json)")
    res = SA.run(d1, n_boot=nboot, expected=exp, power_sim=True)
    e = expected_values(cl, lnL, thr)
    check(res["c"] == 0.04, f"common level c = 0.04 (got {res['c']})")
    check(not res["fallback_used"], "the fallback is not used")
    allL = all(close(x["L_cycles"], math.exp(lnL[i])) for i, x in enumerate(res["cells"]))
    check(allL, "every cell's L recovered to 1e-9 relative")
    allAh = all(close(x["L_Ah"], thr[i] * math.exp(lnL[i])) for i, x in enumerate(res["cells"]))
    check(allAh, "every cell's L_Ah (check interpolation) recovered to 1e-9 relative")
    allAh2 = all(close(x["A_at_L_whole_cycles"], thr[i] * math.exp(lnL[i])) for i, x in enumerate(res["cells"]))
    check(allAh2, "every cell's throughput at L (whole-cycle interpolation) recovered")
    p = res["registered"]["point"]
    for k in ("s1", "s2", "s_b", "s_w", "beta", "tau", "pi", "s_pf"):
        check(close(p[k], e[k]), f"{k} = {e[k]:.10g} recovered (got {p[k]:.10g})")
    check(close(res["registered"]["sigma"], e["sigma"]), "the uniform pairs' sigma recovered")
    check(close(p["pi"], truth["pi0"]), "the planted position term pi recovered")
    check(close(p["tau"], -truth["beta"] * truth["s_b"] / 100 * 25), "tau equals -beta s_b 25 of the plant")
    for h in res["held"]:
        n = h["pack"]
        for k in ("d", "s_p", "dL_cycles", "dL_Ah"):
            check(close(h[k], e[f"{k}|{n}"]), f"{n}: {k} recovered")
        check(close(h["share_total"], e[f"share|{n}"]) and close(h["share_discharge"], e[f"share|{n}"])
              and close(h["share_to_first_crossing"], e[f"share|{n}"]), f"{n}: the three throughput shares recovered")
        check(h["warm_first"] and h["ageing_goes_with_throughput"], f"{n}: warm cell first, ageing with throughput")
    for k in [x for x in e if x.startswith("pair_diff|") or x.startswith("pi_u|")]:
        check(close(p[k], e[k]), f"{k} recovered")
    rf = res["rate_form"]["point"]
    check(all(close(rf[k], p[k]) for k in ("s1", "s2", "s_b", "s_w", "beta")),
          "rate form: with linear fade through zero the levers equal the registered ones")
    lf = res["lambda_form"]["point"]
    check(all(close(lf[k], p[k]) for k in ("s1", "s2", "s_b", "s_w", "beta")),
          "loss form: with linear fade through zero the levers equal the registered ones")
    # without the first interval: l'(k) = 125 r (k - 1) / (1 - 125 r)
    c_ = 0.04
    rp = [(c_ / math.exp(lnL[i])) / (1 - 125 * c_ / math.exp(lnL[i])) for i in range(12)]
    mp = min(1875 * x for x in rp)
    cp = math.floor(100 * mp + 1e-9) / 100
    Lp = [cp / x for x in rp]
    check(close(res["without_first"]["c_prime"], cp), f"without the first interval: c' = {cp} recovered")
    check(all(close(res["without_first"]["cells"][i]["L_prime_cycles_from_125"], Lp[i]) for i in range(12)),
          "without the first interval: every L' recovered")
    ew = expected_values(cl, np.log(Lp), thr)
    check(all(close(res["without_first"]["point"][k], ew[k]) for k in ("s1", "s2", "s_b", "s_w", "beta")),
          "without the first interval: levers, s_w and beta recovered")
    b = res["registered"]["bootstrap"]["q"]
    check(all(b[k]["ci95"][0] <= p[k] <= b[k]["ci95"][1] for k in ("s1", "s2", "s_b", "s_w", "beta")),
          "the registered intervals contain their point values")
    sf = res["registered"]["stage2_form"]["s_b"]
    check(close(sf["se"], 100 * e["sigma"] / 25.0), "Stage 2's form: se = sigma / dT")
    check(res["v1"]["pass"] and all(v["ah_break_max_abs_dev_Ah"] <= 1e-9 for v in res["v1"]["packs"].values()),
          "V1 passes on the synthetic files")
    check(close(res["power_uniform_pairs"]["sd_e"], math.sqrt(2) * e["sigma"]), "the power is evaluated at sd(e)_u")
    # ---- case 2: noisy plants
    ndata = 12
    cover = {k: 0 for k in ("s_b", "s_w", "beta", "s_pf", "d")}
    rng = np.random.default_rng(777)
    base_cl, base_lnL, base_thr, base_truth = plant()
    true = expected_values(base_cl, base_lnL, base_thr)
    # the planted (noise-free) values are the truth; noise sd 0.04 per cell, the pairs' spread planted beside it
    for j in range(ndata):
        cl, lnL, thr, _ = plant(noise=0.04, rng=rng)
        L = np.exp(lnL)
        scale = 1.0
        if 2000 * 0.04 / L.max() >= 0.05:                       # keep c = 0.04: stretch every L by one factor
            scale = (2000 * 0.04 / 0.0499) / L.max()
        lnL = lnL + math.log(scale)
        dj = os.path.join(tmp, f"noisy{j}")
        exp = build(dj, cl, lnL, thr)
        r = SA.run(dj, n_boot=nboot // 2, expected=exp, power_sim=False)
        q = r["registered"]["bootstrap"]["q"]
        for k in ("s_b", "s_w", "beta", "s_pf"):
            lo, hi = q[k]["ci95"]
            cover[k] += lo <= true[k] <= hi
        for h in r["held"]:
            lo, hi = q[f"d|{h['pack']}"]["ci95"]
            cover["d"] += lo <= true[f"d|{h['pack']}"] <= hi
        shutil.rmtree(dj)
    for k in ("s_b", "s_w", "beta", "s_pf"):
        check(cover[k] >= 9, f"noisy plants: the interval of {k} covers the planted value in {cover[k]} of {ndata}")
    check(cover["d"] >= 27, f"noisy plants: the intervals of d_p cover the planted values in {cover['d']} of {3 * ndata}")
    # ---- case 3: V1 stops
    cl, lnL, thr, _ = plant()
    for tamper in ("mixed_sign", "nan", "ah_break", "decreasing"):
        dt = os.path.join(tmp, tamper)
        exp = build(dt, cl, lnL, thr, tamper=tamper)
        try:
            SA.run(dt, n_boot=1000, expected=exp, power_sim=False)
            check(False, f"V1 stops on {tamper}")
        except SystemExit as ex:
            check(str(ex).startswith("V1:"), f"V1 stops on {tamper}: {ex}")
    exp = build(os.path.join(tmp, "manifest"), cl, lnL, thr)
    exp = copy.deepcopy(exp)
    exp["Ah_Break.mat"]["sha256"] = "0" * 64
    try:
        SA.run(os.path.join(tmp, "manifest"), n_boot=1000, expected=exp, power_sim=False)
        check(False, "V1 stops on a manifest mismatch")
    except SystemExit as ex:
        check(str(ex).startswith("V1:"), f"V1 stops on a manifest mismatch: {ex}")
    shutil.rmtree(tmp)
    print(f"\n{'ALL PASS' if not FAILS else 'FAILED: ' + str(len(FAILS))} (bootstrap draws {nboot})")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
