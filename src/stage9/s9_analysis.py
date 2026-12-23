#!/usr/bin/env python3
"""Stage 9: the workspace part (verification/stage9/SPEC.md sections 3 to 7 and 9), Parts A, B and C and the scorecard.

Reads the laptop part's windows.csv, cells.csv and tests.csv (derived numbers only) and this study's records, and
writes one flat JSON file with SPEC 7's keys.

Usage: python3 -I src/stage9/s9_analysis.py --laptop DIR --out RESULTS.json [--workers 4] [--quick] [--replicate r]
                                            [--no-stage8-check]
--quick: 4,000 modules for the gap, 20,000 for the pairs, 400 experiments (recorded); --replicate r: SPEC 8.3's seeds;
--no-stage8-check: without SPEC 2.7, for the made-up archive. At most 4 worker processes, one thread each.
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s9_core as K                                        # noqa: E402
import a0_design as D                                      # noqa: E402  (the seeds of D156 (7))

WINDOWS = list(D.WINDOW_NO)
SCORED = [w for w in WINDOWS if w != "throughput_module"]
WEIGHTED = ("throughput_own", "throughput_module")
FLOORS = ("point", "lo", "hi", "KIT")
N_MAX = 20_000                                             # SPEC 5.2
TOP, LOW = "M1_NMC_Unaged_R3_T10", "M2_NMC_Unaged_R1_T25"
P8_CASES = ((TOP, "cycle", 0.75, 0.85), (LOW, "cycle", 0.75, 0.85), (TOP, "discharge", 0.80, 0.90),
            ("M2_NMC_Unaged_R1_T40", "discharge", 0.75, 0.85))


class Stop(Exception):
    pass


def num(x):
    return None if x == "" else float(x)


def read_laptop(folder):
    def rows(name):
        with open(os.path.join(folder, name), newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    T = {}
    for r in rows("tests.csv"):
        T[r["label"]] = {"number": int(r["number"]), "F_K": float(r["F_K"]), "cells": [None] * 4, "w": {},
                         **{k: r[k] == "True" for k in ("settled_rises", "flag_registered", "usable")}}
    for r in rows("cells.csv"):
        T[r["label"]]["cells"][int(r["position"]) - 1] = {k: num(r[k]) for k in ("rest_C", "scatter_K")}
    for r in rows("windows.csv"):
        w = T[r["label"]]["w"].setdefault(r["window"], [None] * 4)
        w[int(r["position"]) - 1] = {k: num(r[k]) for k in ("mean_rise_K", "mean_uncorrected_K", "length_s",
                                                             "effective_s", "rest_part_of_weight")}
    if len(T) != 54 or any(sorted(t["w"]) != sorted(WINDOWS) or None in t["cells"] or any(None in x for x in t["w"].values())
                           for t in T.values()):
        raise Stop("the laptop tables do not hold 54 tests of four cells and eight windows")
    for t in T.values():                                   # SPEC 3.1
        own = t["usable"] and not t["flag_registered"]
        t["source"] = "own" if own else "module"
        if not own:
            t["w"]["throughput_own"] = [dict(x) for x in t["w"]["throughput_module"]]
    return T


def check_stage8(T):
    """SPEC 2.7."""
    _, cells = K.stage8_tables()
    worst = max(abs(T[l]["w"][w][i]["mean_rise_K"] - float(cells[l][i][w + "_mean_rise_K"]))
                for l in T for w in ("cycle", "discharge") for i in range(4))
    if not worst <= 1e-9:
        raise Stop("a cell's mean over the cycle or the discharge differs from Stage 8's by %g K" % worst)
    return worst


def warmest(x):
    j = int(np.argmax(x))
    return None if np.any(np.abs(np.delete(x, j) - x[j]) <= 1e-12) else j + 1


def median(v):
    return None if not v or any(x is None for x in v) else float(np.median(v))


# ------------------------------------------------------------------------------------------------- the simulations
def _sim(a):
    return K.gap_and_pairs(a)


def _power(a):
    return K.within_sim(a)


# ------------------------------------------------------------------------------------------------------ scorecard
def verdict(ok):
    return None if ok is None else "holds" if ok else "fails"


def joint(vs):
    """D159 (4): a failed part decides; else a part without a verdict leaves none."""
    return "fails" if "fails" in vs else None if None in vs else "holds"


def between(x, lo, hi):
    return None if x is None else lo <= x <= hi


def scorecard(out, T, corr, own, only=None):
    """D159's rules and SPEC 6 for one set of means: corr `cor` or `unc`, own the throughput window that scores, only
    the labels in the set (None: all). Returns keys without their first part."""
    P = {}
    labels = [l for l in T if only is None or l in only]
    nine = [l for l in K.NINE if l in labels]
    wins = [w for w in SCORED if w != "throughput_own"] + [own]
    unseen = [w for w in wins if w not in ("cycle", "discharge")]

    def g(l, w, k):
        return out["t/%s/%s/%s/%s" % (l, w, corr, k)]

    def v(l, w):
        return g(l, w, "v_T_K2")

    def med(l):
        return K.MEDIAN[K.band_of(l.rsplit("_T", 1)[1])]

    def put(n, part, value=None, ok="none", **kw):
        if value is not None or "value" in kw:
            P["%d/%s/value" % (n, part)] = kw.pop("value", value)
        for k, x in kw.items():
            P["%d/%s/%s" % (n, part, k)] = x
        if ok != "none":
            P["%d/%s/verdict" % (n, part)] = verdict(ok)
            return verdict(ok)

    def close(n, parts):
        P["%d/verdict" % n] = joint(parts)

    # P1
    c = {}
    for part, w, k9, k54 in (("a", "loaded", 6, 36), ("b", "repeated", 8, 45)):
        got = {s: sum(v(l, "cycle") < v(l, w) < v(l, "discharge") for l in ls) for s, ls in (("nine", nine), ("54", labels))}
        a = put(1, part + "_nine", ok=got["nine"] >= k9, count=got["nine"], of=len(nine))
        b = put(1, part + "_54", ok=got["54"] >= k54, count=got["54"], of=len(labels))
        c[part] = P["1/%s/verdict" % part] = joint([a, b])
    close(1, list(c.values()))
    # P2
    m = median([v(l, "charge_after") / v(l, "discharge") if v(l, "discharge") > 0 else None for l in labels])
    a = put(2, "a", ok=None if m is None else m < 0.15, value=m, of=len(labels))
    n = sum(g(l, "discharge", "warmest") is not None and g(l, "discharge", "warmest") == g(l, "charge_after", "warmest") for l in labels)
    close(2, [a, put(2, "b", ok=n >= 27, count=n, of=len(labels))])
    # P3
    m = median([v(l, own) / v(l, "cycle") if v(l, "cycle") > 0 else None for l in labels])
    a = put(3, "a", ok=between(m, 1.3, 3.5), value=m, of=len(labels))
    n = sum(v(l, own) > v(l, "cycle") for l in nine)
    close(3, [a, put(3, "b", ok=n >= 7, count=n, of=len(nine))])
    # P4 and P6
    below = {f: {w: sum(g(l, w, "share/%s/%d" % (f, med(l))) < K.P11_SHARE for l in nine) for w in wins} for f in FLOORS}
    allc = {w: sum(all(g(l, w, "sim/point/%d/clause_%s" % (med(l), k)) for k in ("share", "gap", "pairs")) for l in nine) for w in wins}
    for w in wins:
        put(4, "a/" + w, count=below["point"][w], of=len(nine))
        put(4, "b/" + w, count=allc[w], of=len(nine))
        for f in FLOORS:
            put(6, f + "/" + w, count=below[f][w], of=len(nine))
    four = ("charge_after", "charges", "loaded", "repeated")
    P["4/a/verdict"] = verdict(all(below["point"][w] == 9 for w in four) and below["point"][own] >= 8)
    P["4/b/verdict"] = verdict(all(allc[w] == 9 for w in four))
    close(4, [P["4/a/verdict"], P["4/b/verdict"]])
    P["6/a/verdict"] = verdict(below["lo"]["repeated"] < below["point"]["repeated"]
                               and all(below["lo"][w] == below["point"][w] for w in ("charge_after", "charges", "loaded")))
    P["6/b/verdict"] = verdict(all(below["hi"][w] >= below["point"][w] for w in wins))
    P["6/c/verdict"] = verdict(all(below["KIT"][w] == 9 for w in wins if w != "discharge"))
    close(6, [P["6/%s/verdict" % x] for x in "abc"])
    # P5
    rule, vs = {"charge_after": (0, 1), "charges": (0, 1), "loaded": (0, 2), "repeated": (1, 4), own: (2, 5)}, []
    for w in wins:
        n = sum(g(l, w, "resolved") for l in nine)
        vs.append(put(5, w, ok=between(n, *rule[w]) if w in rule else "none", count=n, of=len(nine)))
    close(5, [x for w, x in zip(wins, vs) if w in rule])
    # P7
    top = {}
    for w in wins:
        best = max(nine, key=lambda l: g(l, w, "share/point/%d" % K.PACK)) if nine else None
        top[w] = None if best is None else g(best, w, "share/point/%d" % K.PACK)
        put(7, w, value=top[w], module=best, of=len(nine))
    x = [top[w] for w in ("charge_after", "charges")]
    P["7/a/verdict"] = verdict(None if None in x else max(x) < 0.05)
    for part, w, lo, hi in (("b", "loaded", 0.025, 0.08), ("c", "repeated", 0.04, 0.14), ("d", own, 0.05, 0.18)):
        P["7/%s/verdict" % part] = verdict(between(top[w], lo, hi))
    close(7, [P["7/%s/verdict" % x] for x in "abcd"])
    # P9
    sh = [(g(l, w, "share/point/%d" % med(l)), l, w) for w in wins for l in nine]
    none = (None, None, None)
    wide = max(sh, key=lambda x: x[0], default=none)
    late = max((x for x in sh if x[2] in unseen), key=lambda x: x[0], default=none)
    thin = min(sh, key=lambda x: x[0], default=none)
    for name, x in (("widest", wide), ("widest_unseen", late), ("narrowest", thin)):
        put(9, name, value=x[0], module=x[1], window=x[2])
    if sh:
        P["9/a/verdict"] = verdict(wide[1:] == (TOP, "discharge") and between(late[0], 0.03, 0.12))
        P["9/b/verdict"] = verdict(thin[0] < 0.0002 and (thin[1] == LOW or thin[1].endswith("_T40")))
        close(9, [P["9/a/verdict"], P["9/b/verdict"]])
    return P


def p8(out, powers, corr, nine):
    """P8 by SPEC 6.8; the modules outside `nine` are left out (their parts have no verdict)."""
    P, vs = {}, []
    for l, w, lo, hi in P8_CASES:
        x = powers.get((l, w)) if l in nine else None
        P["8/a/%s/%s/value" % (l, w)] = x
        vs.append(verdict(between(x, lo, hi)))
        P["8/a/%s/%s/verdict" % (l, w)] = vs[-1]
        P["8/a/%s/%s/N" % (l, w)] = out["t/%s/%s/%s/within/point/%d/N" % (l, w, corr, K.MEDIAN[K.band_of(l.rsplit("_T", 1)[1])])]
    P["8/a/verdict"] = joint(vs)
    N = out["t/%s/repeated/%s/within/point/%d/N" % (TOP, corr, K.MEDIAN["cold"])] if TOP in nine else None
    P["8/b/N/value"], P["8/b/N/verdict"] = N, verdict(between(N, 15, 120))
    r = [out["t/%s/repeated/%s/within/point/%d/modules_ratio" % (l, corr, K.MEDIAN[K.band_of(l.rsplit("_T", 1)[1])])] for l in nine]
    have = [x for x in r if x is not None]
    P["8/b/smallest_ratio/value"] = min(have) if have else None
    P["8/b/smallest_ratio/nulls"] = len(r) - len(have)
    P["8/b/smallest_ratio/verdict"] = verdict(all(x >= 50 for x in have) if r else None)
    P["8/b/verdict"] = joint([P["8/b/N/verdict"], P["8/b/smallest_ratio/verdict"]])
    P["8/verdict"] = joint([P["8/a/verdict"], P["8/b/verdict"]])
    return P


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--laptop", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--replicate", type=int, default=None)
    ap.add_argument("--no-stage8-check", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    n_gap, n_pairs, n_exp = (4_000, 20_000, 400) if a.quick else (100_000, 1_000_000, 10_000)
    T = read_laptop(a.laptop)
    worst = None if a.no_stage8_check else check_stage8(T)
    S, fl = K.levers(), K.floors()
    out = {"meta/quick": a.quick, "meta/replicate": a.replicate, "meta/stage8_worst_K": worst,
           "meta/numpy": np.__version__}
    jobs, keys = [], []
    for l, t in T.items():
        p = "t/%s/" % l
        for k in ("F_K", "settled_rises", "flag_registered", "usable", "number"):
            out[p + k] = t[k]
        out[p + "throughput_own/source"] = t["source"]
        band = K.band_of(l.rsplit("_T", 1)[1])
        js, m = (K.COLD if band == "cold" else K.WARM) + [K.PACK], K.MEDIAN[band]
        s = [c["scatter_K"] for c in t["cells"]]
        R = np.array([c["rest_C"] for c in t["cells"]])
        for i, c in enumerate(t["cells"]):
            out[p + "c/%d/scatter_K" % (i + 1)], out[p + "c/%d/rest_C" % (i + 1)] = c["scatter_K"], c["rest_C"]
        for w in WINDOWS:
            x4 = t["w"][w]
            out[p + w + "/length_s"] = x4[0]["length_s"]
            eff = [x["effective_s"] for x in x4]
            if w in WEIGHTED:
                for i, x in enumerate(x4):
                    out[p + w + "/c/%d/effective_s" % (i + 1)] = x["effective_s"]
                    out[p + w + "/c/%d/rest_part" % (i + 1)] = x["rest_part_of_weight"]
            for corr, col, rr in (("cor", "mean_rise_K", None), ("unc", "mean_uncorrected_K", R)):
                q = p + w + "/" + corr + "/"
                y = np.array([x[col] for x in x4])
                o, v = K.offsets(y), K.v_pop(y)
                r = K.resolution(v, K.error_sd(t["F_K"], s, eff, rr))
                for i in range(4):
                    out[q + "rise_%d" % (i + 1)], out[q + "offset_%d" % (i + 1)] = float(y[i]), float(o[i])
                out.update({q + "v_T_K2": v, q + "warmest": warmest(y), **{q + k: z for k, z in r.items()}})
                for f in FLOORS:
                    for j in js:
                        out[q + "share/%s/%d" % (f, j)] = K.share(S[j], v, fl[f]["sd_e"])
                for j in (m, K.PACK):
                    out[q + "share_lo/%d" % j] = K.share(S[j], r["v_lo_K2"])
                    out[q + "share_hi/%d" % j] = K.share(S[j], r["v_hi_K2"])
                if corr == "unc" and l not in K.NINE:
                    continue
                for f in FLOORS if (corr == "cor" and l in K.NINE) else ("point",):
                    for j in (m, K.PACK):
                        sg, sp = (D.seed(k, w, corr == "cor", f, t["number"], j) for k in (D.GAP, D.PAIRS))
                        if a.replicate is not None:
                            sg, sp = sg + [a.replicate], sp + [a.replicate]
                        keys.append((q, f, j, S[j], v))
                        jobs.append((o, S[j], fl[f], n_gap, n_pairs, sg, sp))
    pj, pk = [], []
    with ProcessPoolExecutor(max_workers=max(1, min(4, a.workers))) as ex:
        for (q, f, j, s, v), r in zip(keys, ex.map(_sim, jobs, chunksize=4)):
            c = K.clauses(r)
            r.pop("share_analytic")
            r.setdefault("pairs_needed_mcse", None)
            r.update({"clause_share": c[0], "clause_gap": c[1], "clause_pairs": c[2]})
            for k, x in r.items():
                out[q + "sim/%s/%d/%s" % (f, j, k)] = x
            n, z = K.within_n(s, v, fl[f]["sd_e"]), q + "within/%s/%d/" % (f, j)
            out[z + "N"] = n
            out[z + "power_formula"] = None if n is None else K.within_power(n, s, v, fl[f]["sd_e"])
            out[z + "modules_ratio"] = None if n is None or r["pairs_needed"] is None else 2 * r["pairs_needed"] / n
        # the design's check: SPEC 5.2, and for prediction 8 without the rest correction its four cases (SPEC 9)
        for l in K.NINE:
            m = K.MEDIAN[K.band_of(l.rsplit("_T", 1)[1])]
            for w in WINDOWS:
                for corr, js in (("cor", (m, K.PACK)), ("unc", (m,) if any(c[:2] == (l, w) for c in P8_CASES) else ())):
                    for j in js:
                        q = "t/%s/%s/%s/" % (l, w, corr)
                        n = out[q + "within/point/%d/N" % j]
                        if n is None or n > N_MAX:
                            pk.append((l, w, corr, j, 0))
                            continue
                        o = [out[q + "offset_%d" % i] for i in (1, 2, 3, 4)]
                        parts = 4 if n > 200 else 1
                        for b in range(parts):
                            pk.append((l, w, corr, j, 1))
                            pj.append((o, S[j], n, fl["point"], n_exp // parts, D.seed(D.WITHIN, w, corr == "cor", "point", T[l]["number"], j) + [b]))
        got = {}
        res = ex.map(_power, [(s, o, n, f, e, sd) for o, s, n, f, e, sd in pj])
        for l, w, corr, j, run in pk:
            g = got.setdefault((l, w, corr, j), [0, 0])
            if run:
                r = next(res)
                g[0] += r[0]
                g[1] += r[1]
    for (l, w, corr, j), (rej, n) in got.items():
        out["t/%s/%s/%s/within/point/%d/power_simulated" % (l, w, corr, j)] = rej / n if n else None

    def powers(corr):
        return {(l, w): out["t/%s/%s/%s/within/point/%d/power_simulated" % (l, w, corr, K.MEDIAN[K.band_of(l.rsplit("_T", 1)[1])])]
                for l, w, _, _ in P8_CASES}
    settled = {l for l in T if T[l]["settled_rises"]}
    for pre, P in (("P/", scorecard(out, T, "cor", "throughput_own")), ("P/", p8(out, powers("cor"), "cor", K.NINE)),
                   ("Pbeside/uncorrected/", scorecard(out, T, "unc", "throughput_own")),
                   ("Pbeside/uncorrected/", p8(out, powers("unc"), "unc", K.NINE)),
                   ("Pbeside/module_weight/", scorecard(out, T, "cor", "throughput_module")),
                   ("Pbeside/settled/", {k: x for q in (scorecard(out, T, "cor", "throughput_own", settled),
                                         p8(out, powers("cor"), "cor", [l for l in K.NINE if l in settled])) for k, x in q.items()
                                         if not k.endswith("/verdict")})):
        out.update({pre + k: x for k, x in P.items()})
    out["meta/seconds"] = round(time.time() - t0, 1)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=0, sort_keys=True, allow_nan=False)
        f.write("\n")
    print("%d keys in %.0f s" % (len(out), time.time() - t0))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as err:
        print("STOP: %s" % err)
        sys.exit(3)
