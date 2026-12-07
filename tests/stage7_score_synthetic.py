#!/usr/bin/env python3
"""Stage 7: the scoring code (src/stage7/s7_score.py) on synthetic results, before any outcome is opened.

Part A runs on the synthetic files of tests/stage7_synthetic.py (planted levers, beta, shares and noise); Part C runs on
synthetic levers with test seeds (the band's archived levers are not simulated here); Part B's result is a stand-in.
Each verdict is checked against the plant, then single values are moved across each rule's limit and the verdict must
turn. Prints PASS or FAIL per check.

Usage: python3 -I tests/stage7_score_synthetic.py
"""
import copy
import importlib.util
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC7 = os.path.join(ROOT, "src", "stage7")
for _p in (os.path.join(ROOT, "src", "stage4"), os.path.join(ROOT, "src", "stage5"), SRC7):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import s7_analysis as SA                  # noqa: E402
import s7_partC as PC                     # noqa: E402
import s7_score as SC                     # noqa: E402

spec = importlib.util.spec_from_file_location("s7syn", os.path.join(HERE, "stage7_synthetic.py"))
SYN = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SYN)

FAILS = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


def verdicts(sc):
    return {r["id"]: r["holds"] for r in sc["rows"]}


def main():
    tmp = tempfile.mkdtemp(prefix="s7score_")
    cl, lnL, a, _ = SYN.plant()
    exp = SYN.build(os.path.join(tmp, "files"), cl, lnL, a)
    A = SA.run(os.path.join(tmp, "files"), n_boot=20_000, expected=exp, power_sim=False)
    syn = [{"id": nm, "s_pct_per_K": s, "j": j, "source": "test", "cell": "-", "chemistry": "-", "conditions": "-",
            "ci95": [s - 1, s + 1], "file": "-", "key": "-"}
           for j, (nm, s) in enumerate((("Stage 7 s1", 1.27), ("Stage 7 s2", 6.80), ("Stage 7 s_b", 4.03),
                                        ("Stage 7 s_w", 3.27), ("Stage 7 s_pf", 3.23), ("warm median", 25.0),
                                        ("cold median", -25.0)))]
    Cc = PC.run(None, None, None, None, n_mod=20_000, n_pairs_mod=100_000, n_exp=500, seed_gap=900, seed_pairs=950,
                seed_v7_tail=(97,), levers=syn, medians={"warm": {"label": "test", "secant": "-", "s_pct_per_K": 25.0, "j": 5},
                                                         "cold": {"label": "test", "secant": "-", "s_pct_per_K": -25.0, "j": 6}},
                quiet=True)
    B = {"registered": {"dT_cell_K": 0.5, "over_0.471": 0.5 / 0.471, "over_0.227": 0.5 / 0.227},
         "resolved": [{"h": 10.0, "heat_key": "registered", "dT_cell_K": 0.5}],
         "radial": {"rows": [{"h": 10.0, "hottest_minus_coldest_K": 0.4, "core_minus_surface_K": 0.3}]}}
    sc = SC.score(A, B, Cc)
    v = verdicts(sc)
    check(not sc["fallback_used"], "the plant does not use the fallback")
    check(v["P1"], f"P1 holds on the plant (s1 {A['registered']['point']['s1']:.4f}, s2 {A['registered']['point']['s2']:.4f})")
    check(v["P2"], "P2 holds on the plant (each warm cell shorter)")
    check(v["P3"], f"P3 holds on the plant (beta {A['registered']['point']['beta']:.4f})")
    check(v["P4"], "P4 holds on the plant (warm shares above 0.5, warm cells first, warm L_Ah shorter)")
    check(v["P5"], "P5 holds on the plant (pair differences below 8.7176 %)")
    check(v["P6"], "P6 holds at 0.5 K")
    # P7 at |s| = 25 % per K: share far above 5 %, so (a) fails and P7 fails
    r7 = [r for r in sc["rows"] if r["id"] == "P7"][0]
    check(not r7["clauses"]["(a) share < 5 % at the warm median"] and not v["P7"], "P7 fails when the medians' share exceeds 5 %")
    # move single values across each limit
    A2 = copy.deepcopy(A)
    A2["registered"]["point"]["s1"] = 2.0
    check(not verdicts(SC.score(A2, B, Cc))["P1"], "P1 turns when s1 = +2.0 lies above the warm band")
    A2 = copy.deepcopy(A)
    A2["registered"]["point"]["s2"] = 1.9
    check(not verdicts(SC.score(A2, B, Cc))["P1"], "P1 turns when s2 = +1.9 is below +1.9097")
    A2 = copy.deepcopy(A)
    A2["registered"]["point"]["d|P32.5/-12.5"] = 0.01
    check(not verdicts(SC.score(A2, B, Cc))["P2"], "P2 turns when one warm cell lives longer")
    for b, want in ((0.7499, False), (0.75, True), (1.33, True), (1.3301, False)):
        A2 = copy.deepcopy(A)
        A2["registered"]["point"]["beta"] = b
        check(verdicts(SC.score(A2, B, Cc))["P3"] == want, f"P3 at beta {b} is {'held' if want else 'failed'}")
    A2 = copy.deepcopy(A)
    A2["held"][1]["share_total"] = 0.4999
    check(not verdicts(SC.score(A2, B, Cc))["P4"], "P4 turns when one warm share is below 0.5")
    A2 = copy.deepcopy(A)
    A2["held"][2]["warm_first"] = False
    check(not verdicts(SC.score(A2, B, Cc))["P4"], "P4 turns when one warm cell does not reach c first")
    A2 = copy.deepcopy(A)
    A2["registered"]["point"]["pair_diff|P20.0/0.0"] = 0.0872
    check(not verdicts(SC.score(A2, B, Cc))["P5"], "P5 turns at a pair difference of 8.72 %")
    for dT, want in ((0.4238, False), (0.424, True), (0.659, True), (0.6595, False)):
        B2 = copy.deepcopy(B)
        B2["registered"]["dT_cell_K"] = dT
        check(verdicts(SC.score(A, B2, Cc))["P6"] == want, f"P6 at {dT} K is {'held' if want else 'failed'}")
    C2 = copy.deepcopy(Cc)
    for b in ("warm", "cold"):
        C2["band_medians"][b].update({"share_analytic": 0.04, "median_gap_diff_pp": -0.01, "pairs_needed_Geslin": None})
    C2["largest_rate_change"]["ii_rate_change_rel"] = 0.000999
    check(verdicts(SC.score(A, B, C2))["P7"], "P7 holds with shares 4 %, a negative median rise, no finite n and a 0.0999 % change")
    C3 = copy.deepcopy(C2)
    C3["band_medians"]["cold"]["pairs_needed_Geslin"] = 1000
    check(not verdicts(SC.score(A, B, C3))["P7"], "P7 turns at 1,000 pairs")
    C3 = copy.deepcopy(C2)
    C3["band_medians"]["warm"]["median_gap_diff_pp"] = 1.0
    check(not verdicts(SC.score(A, B, C3))["P7"], "P7 turns at a median rise of 1.0 pp")
    C3 = copy.deepcopy(C2)
    C3["largest_rate_change"]["ii_rate_change_rel"] = -0.001
    check(not verdicts(SC.score(A, B, C3))["P7"], "P7 turns at a rate change of -0.1 %")
    out = os.path.join(tmp, "scorecard.md")
    SC.write_md(sc, out)
    check(open(out).read().count("\n| P") == 7, "the scorecard table has seven rows")
    shutil.rmtree(tmp)
    print("\nALL PASS" if not FAILS else f"\nFAILED: {len(FAILS)}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
