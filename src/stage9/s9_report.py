#!/usr/bin/env python3
"""Stage 9: the tables of Parts A, B and C, the scorecard and the summary, from the frozen analysis's results file.
Written on made-up data before any real value was seen. It computes nothing the frozen code computes; it arranges, and
adds only shares at v_lo and v_hi for levers and floors SPEC 4.2 leaves out (SPEC 9 item 7) and the curves of Part B 4.

Usage: python3 -I src/stage9/s9_report.py [--results results/stage9_results.json] [--ind verification/stage9/ind9_results.json]
                                          [--out-dir results]
Writes stage9_windows.csv (Part A), stage9_share_nine.csv, stage9_share_all.csv, stage9_gap_pairs.csv, stage9_curve.csv
(Part B 1 to 4), stage9_design.csv (Part C), stage9_scorecard.json and .md, stage9_summary.json.
"""
import argparse
import csv
import json
import os
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s9_core as K                                        # noqa: E402
from s9_analysis import FLOORS, SCORED, WINDOWS            # noqa: E402

TEXT = {
    1: ("(a) the loaded part's v_T between the cycle's and the discharge's in 6 of the nine and 36 of the 54; (b) the repeated cycle's in 8 and 45", "both in nearly every test; 65 %"),
    2: ("(a) median v_T of the charge after the discharge over the discharge's below 0.15; (b) the same warmest cell in 27 of the 54", "0.045; about 33; 65 %"),
    3: ("(a) median v_T weighted by the cell's own current over the cycle's between 1.3 and 3.5; (b) above the cycle's in 7 of the nine", "2.2 or somewhat lower; 60 %"),
    4: ("(a) share below 5 % in all nine over both charge windows, the loaded part and the repeated cycle, and in 8 by own current; (b) Stage 8's three clauses in all nine over those four", "nine of nine; largest 3.6 %; 65 %"),
    5: ("resolved of the nine: charge after at most 1, both charges at most 1, loaded at most 2, repeated 1 to 4, own current 2 to 5", "0, 0, 0, 2 and 3; 65 %"),
    6: ("counts below 5 %: (a) at the floor's lower end lower in the repeated cycle, unchanged in the charges and the loaded part; (b) at its upper end none lower; (c) under KIT nine in every window but the discharge", "8 of nine in the repeated cycle at the lower end; 60 %"),
    7: ("largest share at the lever from packs: (a) both charge windows below 5 %; (b) loaded 2.5 to 8 %; (c) repeated 4 to 14 %; (d) own current 5 to 18 %", "2.4 and 2.3, 4.8, 7.6, up to 11.7 %; 50 %"),
    8: ("(a) simulated power 0.75 to 0.85 where 113, 17,270 and 644 modules are needed and 0.80 to 0.90 where 6 are; (b) repeated cycle, 10 C and 3 mOhm: 15 to 120 modules, and at least 50 times fewer than the pair design in each of the nine", "0.80 to 0.81, about 0.86; 53 modules; 75 %"),
    9: ("(a) the widest share stays the discharge's 28.72 % and the largest unseen is 3 to 12 %; (b) the narrowest below 0.02 %, at 25 C and 1 mOhm or at 40 C", "3.6 to 5.6 %; below 0.01 %; 60 %"),
}


def parts(l):
    p = l.split("_")
    return {"module": p[0], "chemistry": p[1], "ageing": p[2], "R_mohm": int(p[3][1:]), "ambient_C": int(p[4][1:])}


def pct(x, d=3):
    return "none" if x is None else "%.*g %%" % (d, 100 * x)


def found(n, P):
    g = lambda k: P["%d/%s" % (n, k)]
    of = lambda k: "%s of %s" % (g(k + "/count"), g(k + "/of"))
    if n == 1:
        return "(a) %s and %s; (b) %s and %s" % tuple(of(k) for k in ("a_nine", "a_54", "b_nine", "b_54"))
    if n in (2, 3):
        return "(a) %.3g; (b) %s" % (g("a/value"), of("b"))
    if n == 4:
        ws = [w for w in WINDOWS if "4/a/%s/count" % w in P]
        return "(a) " + ", ".join("%s %s" % (w, g("a/%s/count" % w)) for w in ws) + "; (b) " + ", ".join("%s %s" % (w, g("b/%s/count" % w)) for w in ws)
    if n == 5:
        return ", ".join("%s %s" % (w, g(w + "/count")) for w in WINDOWS if "5/%s/count" % w in P)
    if n == 6:
        return "; ".join("%s: %s" % (f, ", ".join("%s %s" % (w, g("%s/%s/count" % (f, w))) for w in WINDOWS if "6/%s/%s/count" % (f, w) in P)) for f in FLOORS)
    if n == 7:
        return ", ".join("%s %s" % (w, pct(g(w + "/value"))) for w in WINDOWS if "7/%s/value" % w in P)
    if n == 8:
        a = [k for k in P if k.startswith("8/a/") and k.endswith("/value")]
        return "(a) " + ", ".join("%s modules %s" % (P[k[:-5] + "N"], "none" if P[k] is None else "%.4f" % P[k]) for k in a) + \
            "; (b) %s modules, smallest ratio %s" % (g("b/N/value"), "none" if g("b/smallest_ratio/value") is None else "%.0f" % g("b/smallest_ratio/value"))
    return "; ".join("%s %s (%s, %s)" % (k, pct(g(k + "/value")), g(k + "/module"), g(k + "/window")) for k in ("widest", "widest_unseen", "narrowest"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=os.path.join(K.ROOT, "results", "stage9_results.json"))
    ap.add_argument("--ind", default=os.path.join(K.ROOT, "verification", "stage9", "ind9_results.json"))
    ap.add_argument("--out-dir", default=os.path.join(K.ROOT, "results"))
    a = ap.parse_args()
    R, I = json.load(open(a.results)), json.load(open(a.ind))
    R8 = json.load(open(os.path.join(K.ROOT, "results", "stage8_results.json")))
    tests, cells = K.stage8_tables()
    S, fl = K.levers(), K.floors()
    order = K.NINE + sorted((l for l in tests if l not in K.NINE), key=lambda l: int(tests[l]["number"]))

    def write(name, rows):
        with open(os.path.join(a.out_dir, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows([{k: repr(v) if isinstance(v, float) else "" if v is None else v for k, v in r.items()} for r in rows])

    A, B1, B2, B3, C = [], [], [], [], []
    for l in order:
        p, med = parts(l), K.MEDIAN[K.band_of(l.rsplit("_T", 1)[1])]
        js = K.COLD if med == 12 else K.WARM
        head = {"label": l, "registered_module": l in K.NINE}
        ends = (min(js, key=lambda j: abs(S[j])), max(js, key=lambda j: abs(S[j])))
        for w in WINDOWS:
            q = "t/%s/%s/" % (l, w)
            r = dict(head, window=w, length_s=R[q + "length_s"])
            for c in ("cor", "unc"):
                r.update({"%s_%s" % (c, k): R[q + c + "/" + k] for k in ["rise_%d" % i for i in (1, 2, 3, 4)] + ["offset_%d" % i for i in (1, 2, 3, 4)]
                          + ["sd_K", "v_T_K2", "u_K", "v_lo_K2", "v_hi_K2", "resolved", "v_less_noise_K2", "warmest"]})
            r["throughput_source"] = R["t/%s/throughput_own/source" % l] if w == "throughput_own" else None
            A.append(r)
            s = dict(head, **p, cells=" ".join(c["cell"] for c in cells[l]), window=w, sd_K=R[q + "cor/sd_K"], resolved=R[q + "cor/resolved"],
                     stage8_registered_share=R8["t/%s/partC/%d/share_analytic" % (l, med)])
            v, vl, vh = (R[q + "cor/" + k] for k in ("v_T_K2", "v_lo_K2", "v_hi_K2"))
            for f in FLOORS if l in K.NINE else ("point",):
                for n, j in (("median", med), ("band_smallest", ends[0]), ("band_largest", ends[1]), ("pack", K.PACK)):
                    s["%s_%s" % (f, n)] = R[q + "cor/share/%s/%d" % (f, j)]
                    if f == "point":
                        s["%s_%s_lo" % (f, n)], s["%s_%s_hi" % (f, n)] = K.share(S[j], vl, fl[f]["sd_e"]), K.share(S[j], vh, fl[f]["sd_e"])
            s["uncorrected_point_median"] = R[q + "unc/share/point/%d" % med]
            (B1 if l in K.NINE else B2).append(s)
            for n, j in (("median", med), ("pack", K.PACK)):
                z = q + "cor/sim/point/%d/" % j
                g = dict(head, window=w, lever=n, s_pct_per_K=S[j], share=R[q + "cor/share/point/%d" % j])
                B3.append(dict(g, **{k: R[z + k] for k in ("share_simulated", "share_simulated_mcse", "median_gap_without", "median_gap_with",
                                                         "median_gap_diff_points", "median_gap_diff_points_mcse", "pairs_needed", "pairs_needed_mcse")}))
                if l in K.NINE:
                    y = q + "cor/within/point/%d/" % j
                    C.append(dict(g, resolved=R[q + "cor/resolved"], modules_within=R[y + "N"], power_formula=R[y + "power_formula"],
                                  power_simulated=R[y + "power_simulated"], pairs=R[z + "pairs_needed"], pairs_mcse=R[z + "pairs_needed_mcse"],
                                  modules_pair_design=None if R[z + "pairs_needed"] is None else 2 * R[z + "pairs_needed"], ratio=R[y + "modules_ratio"]))
    write("stage9_windows.csv", A)
    write("stage9_share_nine.csv", B1)
    keep = [k for k in B1[0] if not k.startswith(("lo_", "hi_", "KIT_"))]
    write("stage9_share_all.csv", [{k: r[k] for k in keep} for r in B1 + B2])
    write("stage9_gap_pairs.csv", B3)
    write("stage9_design.csv", C)
    sd = np.round(np.arange(0.0, 1.0001, 0.01), 2)
    curves = []
    for b, js in (("warm", K.WARM), ("cold", K.COLD)):
        for n, j in (("median", K.MEDIAN[b]), ("smallest", min(js, key=lambda j: abs(S[j]))), ("largest", max(js, key=lambda j: abs(S[j]))), ("pack", K.PACK)):
            curves += [{"band": b, "lever": n, "s_pct_per_K": S[j], "sd_K": float(x), "share": K.share(S[j], float(x) ** 2)} for x in sd]
    write("stage9_curve.csv", curves)

    def tree(J, pre):
        return {k[len(pre):]: v for k, v in J.items() if k.startswith(pre)}
    card, P, Q = {"registered": {}, "beside": {}}, tree(R, "P/"), tree(I, "P/")
    md = ["| Prediction | Rule (D159) | Predicted | Found | Verdict | Independent |", "|--|--|--|--|--|--|"]
    for n in range(1, 10):
        x = card["registered"]["P%d" % n] = {"rule": TEXT[n][0], "predicted": TEXT[n][1], "found": found(n, P), "verdict": P["%d/verdict" % n],
                                             "independent": Q["%d/verdict" % n], "clauses": {k[2:-8]: v for k, v in P.items() if k.startswith("%d/" % n) and k.endswith("/verdict") and k != "%d/verdict" % n}}
        md.append("| P%d | %s | %s | %s | %s | %s |" % (n, x["rule"], x["predicted"], x["found"], x["verdict"], x["independent"]))
    md += ["", "Beside, unscored:", "", "| Variant | Prediction | Found | Verdict |", "|--|--|--|--|"]
    for var in ("uncorrected", "module_weight", "settled"):
        V = tree(R, "Pbeside/%s/" % var)
        for n in range(1, 10):
            if not any(k.startswith("%d/" % n) for k in V):
                continue
            x = card["beside"].setdefault(var, {})["P%d" % n] = {"found": found(n, V), "verdict": V.get("%d/verdict" % n)}
            md.append("| %s | P%d | %s | %s |" % (var, n, x["found"], x["verdict"] or "none given"))
    with open(os.path.join(a.out_dir, "stage9_scorecard.json"), "w") as f:
        json.dump(card, f, indent=1)
        f.write("\n")
    with open(os.path.join(a.out_dir, "stage9_scorecard.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    # the summary: ranges over the nine and medians over the 54, window by window
    out = {}
    for w in WINDOWS:
        nine = [r for r in B1 if r["window"] == w]
        every = nine + [r for r in B2 if r["window"] == w]
        d = [r for r in C if r["window"] == w]
        rng = lambda v: [min(v), max(v)]
        vt = {l: R["t/%s/%s/cor/v_T_K2" % (l, w)] for l in order}
        out[w] = {"sd_K_nine": rng([r["sd_K"] for r in nine]), "resolved_nine": sum(r["resolved"] for r in nine), "resolved_54": sum(r["resolved"] for r in every),
                  **{"%s_nine" % k: rng([r[k] for r in nine]) for k in ("point_median", "point_pack", "lo_median", "hi_median", "KIT_median", "point_band_smallest", "point_band_largest")},
                  "nine_at_or_above_5pct_median": sum(r["point_median"] >= 0.05 for r in nine), "all54_at_or_above_5pct_median": sum(r["point_median"] >= 0.05 for r in every),
                  "nine_at_or_above_5pct_pack": sum(r["point_pack"] >= 0.05 for r in nine), "all54_at_or_above_5pct_pack": sum(r["point_pack"] >= 0.05 for r in every),
                  "nine_whose_interval_reaches_5pct_median": sum(r["point_median_hi"] >= 0.05 for r in nine),
                  "median54_v_over_cycle": statistics.median(vt[l] / R["t/%s/cycle/cor/v_T_K2" % l] for l in order),
                  "median54_v_over_discharge": statistics.median(vt[l] / R["t/%s/discharge/cor/v_T_K2" % l] for l in order),
                  **{"modules_within_%s" % n: rng([r["modules_within"] for r in d if r["lever"] == n]) for n in ("median", "pack")},
                  **{"modules_pair_%s" % n: rng([r["modules_pair_design"] for r in d if r["lever"] == n and r["modules_pair_design"] is not None]) for n in ("median", "pack")}}
        if w.startswith("throughput"):
            out[w]["rest_part_largest"] = max(R["t/%s/%s/c/%d/rest_part" % (l, w, i)] for l in order for i in (1, 2, 3, 4))
    with open(os.path.join(a.out_dir, "stage9_summary.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print("\n".join(md[:11]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
