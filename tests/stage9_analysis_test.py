"""Stage 9: the workspace part (src/stage9/s9_analysis.py) and the comparison (verification/stage9/v_compare9.py).

(1) The scorecard's rules at their edges, on a results table filled by hand. (2) The study's code against the
independent one, each from its own laptop part's output on the made-up archive, at reduced sizes: nothing may differ.
(3) Planted faults in the study's code: the comparison must fail on each. The simulations are left out of (3).

Usage: python3 -I tests/stage9_analysis_test.py LAPTOP_MAIN LAPTOP_INDEPENDENT WORK_DIR
(the two laptop parts' output folders, as tests/stage9_laptop_test.py and ind9_laptop.py write them)
"""
import contextlib
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src", "stage9"))
sys.path.insert(0, os.path.join(ROOT, "verification", "stage9"))
import s9_analysis as A                                    # noqa: E402
import s9_core as K                                        # noqa: E402
import v_compare9 as V                                     # noqa: E402

FAILS, COUNT = [], [0]


def check(name, ok, detail=""):
    COUNT[0] += 1
    if not ok:
        FAILS.append("%s %s" % (name, detail))


def table():
    """A results table on which every prediction from 1 to 7 and 9 holds; returns (out, T)."""
    tests, _ = K.stage8_tables()
    v = {"cycle": 0.01, "discharge": 0.1, "charge_after": 0.004, "charges": 0.004, "loaded": 0.012, "repeated": 0.02,
         "throughput_own": 0.022, "throughput_module": 0.03}
    pack = {"cycle": 0.04, "discharge": 0.4, "charge_after": 0.02, "charges": 0.02, "loaded": 0.05, "repeated": 0.07,
            "throughput_own": 0.1, "throughput_module": 0.1}
    out, T = {}, {}
    for l in tests:
        T[l] = {"settled_rises": True}
        for w in A.WINDOWS:
            q = "t/%s/%s/cor/" % (l, w)
            out.update({q + "v_T_K2": v[w], q + "warmest": 2, q + "resolved": False, q + "share/point/%d" % K.PACK: pack[w]})
            for m in (5, 12):
                for f in A.FLOORS:
                    out[q + "share/%s/%d" % (f, m)] = 0.01
                for c in ("share", "gap", "pairs"):
                    out[q + "sim/point/%d/clause_%s" % (m, c)] = True
    out["t/%s/discharge/cor/share/point/12" % A.TOP] = 0.2872
    out["t/%s/repeated/cor/share/point/12" % A.TOP] = 0.036
    out["t/%s/repeated/cor/share/lo/12" % A.TOP] = 0.07
    out["t/%s/charges/cor/share/point/5" % A.LOW] = 0.0001
    for w, n in (("repeated", 2), ("throughput_own", 3)):
        for l in K.NINE[:n]:
            out["t/%s/%s/cor/resolved" % (l, w)] = True
    return out, T


def edges():
    out, T = table()
    P = A.scorecard(out, T, "cor", "throughput_own")
    for n in (1, 2, 3, 4, 5, 6, 7, 9):
        check("the table built to hold, P%d" % n, P["%d/verdict" % n] == "holds", str(P["%d/verdict" % n]))
    order = list(T)
    others = [l for l in order if l not in K.NINE]

    def turn(name, key, keys, value, before, after):
        """The verdict `key` is `before` when all but one of the changes are made and `after` with the last."""
        for upto, want in ((len(keys) - 1, before), (len(keys), after)):
            o = dict(out)
            for k in keys[:upto]:
                o[k] = value
            got = A.scorecard(o, T, "cor", "throughput_own")[key]
            check(name, got == want, "%s after %d changes, want %s" % (got, upto, want))

    def k(l, w, x):
        return "t/%s/%s/cor/%s" % (l, w, x)
    turn("P1 a, nine", "1/a/verdict", [k(l, "loaded", "v_T_K2") for l in K.NINE[:4]], 0.01, "holds", "fails")
    turn("P1 a, 54", "1/a/verdict", [k(l, "loaded", "v_T_K2") for l in others[:19]], 0.01, "holds", "fails")
    turn("P1 b, nine", "1/b/verdict", [k(l, "repeated", "v_T_K2") for l in K.NINE[:2]], 0.1, "holds", "fails")
    turn("P1 b, 54", "1/b/verdict", [k(l, "repeated", "v_T_K2") for l in others[:10]], 0.1, "holds", "fails")
    turn("P2 a", "2/a/verdict", [k(l, "charge_after", "v_T_K2") for l in order[:28]], 0.02, "holds", "fails")
    turn("P2 b", "2/b/verdict", [k(l, "charge_after", "warmest") for l in order[:28]], 3, "holds", "fails")
    turn("P2 b, ties", "2/b/verdict", [k(l, w, "warmest") for l in order[:28] for w in ("charge_after", "discharge")][:56], None, "fails", "fails")
    turn("P3 a", "3/a/verdict", [k(l, "throughput_own", "v_T_K2") for l in order[:28]], 0.012, "holds", "fails")
    turn("P3 b", "3/b/verdict", [k(l, "throughput_own", "v_T_K2") for l in K.NINE[:3]], 0.01, "holds", "fails")
    turn("P4 a, own", "4/a/verdict", [k(l, "throughput_own", "share/point/12") for l in K.NINE[:2]], 0.05, "holds", "fails")
    turn("P4 a, repeated", "4/a/verdict", [k(K.NINE[0], "repeated", "share/point/12")], 0.05, "holds", "fails")
    turn("P4 b", "4/b/verdict", [k(K.NINE[0], "loaded", "sim/point/12/clause_gap")], False, "holds", "fails")
    turn("P5 repeated", "5/repeated/verdict", [k(l, "repeated", "resolved") for l in K.NINE[2:5]], True, "holds", "fails")
    turn("P5 charges", "5/charges/verdict", [k(l, "charges", "resolved") for l in K.NINE[:2]], True, "holds", "fails")
    turn("P6 a", "6/a/verdict", [k(A.TOP, "repeated", "share/lo/12")], 0.04, "holds", "fails")
    turn("P6 b", "6/b/verdict", [k(A.TOP, "discharge", "share/hi/12"), k(A.TOP, "cycle", "share/hi/12")], 0.06, "holds", "fails")
    turn("P6 c", "6/c/verdict", [k(A.TOP, "discharge", "share/KIT/12"), k(A.TOP, "cycle", "share/KIT/12")], 0.06, "holds", "fails")
    turn("P7 a", "7/a/verdict", [k(A.LOW, "charges", "share/point/3")], 0.05, "holds", "fails")
    turn("P7 c", "7/c/verdict", [k(A.LOW, "repeated", "share/point/3")], 0.141, "holds", "fails")
    turn("P9 a, the place", "9/a/verdict", [k(A.LOW, "discharge", "share/point/5")], 0.3, "holds", "fails")
    turn("P9 a, unseen", "9/a/verdict", [k(A.TOP, "repeated", "share/point/12")], 0.121, "holds", "fails")
    turn("P9 b, the module", "9/b/verdict", [k(A.TOP, "charges", "share/point/12")], 0.00005, "holds", "fails")
    turn("P9 b, 40 C may", "9/b/verdict", [k("M1_NMC_Unaged_R0_T40", "charges", "share/point/5")], 0.00005, "holds", "holds")
    for vs, want in ((["holds", None], None), (["fails", None], "fails"), (["holds", "holds"], "holds")):
        check("a part without a verdict", A.joint(vs) == want)
    # u by hand, a length for each cell and one for all: the made-up archive's scatters are nearly nothing
    s, L = [0.1, 0.2, 0.05, 0.15], [6000.0, 12000.0, 3000.0, 24000.0]
    want = (0.2 / 2.0587507460) ** 2 + (0.01 * 0.11 + 0.04 * 0.105 + 0.0025 * 0.12 + 0.0225 * 0.1025) / 4
    check("u, a length for each cell", abs(K.error_sd(0.2, s, L) ** 2 - want) < 1e-15)
    check("u, one length", abs(K.error_sd(0.2, s, 6000.0) ** 2 - (0.2 / 2.0587507460) ** 2 - 0.01875 * 0.11) < 1e-15)
    check("u, uncorrected", abs(K.error_sd(0.2, s, L, [0.0, 0.1, 0.2, 0.3]) ** 2 - want - 0.05 / 3) < 1e-15)
    # P8
    o = {}
    for l in K.NINE:
        m = K.MEDIAN[K.band_of(l.rsplit("_T", 1)[1])]
        for w in ("cycle", "discharge", "repeated"):
            o["t/%s/%s/cor/within/point/%d/N" % (l, w, m)] = 50
            o["t/%s/%s/cor/within/point/%d/modules_ratio" % (l, w, m)] = 50.0
    good = {(l, w): 0.85 for l, w, _, _ in A.P8_CASES}
    for (l, w), x, want in ((A.P8_CASES[0][:2], 0.85, "holds"), (A.P8_CASES[0][:2], 0.8501, "fails"),
                            (A.P8_CASES[2][:2], 0.90, "holds"), (A.P8_CASES[2][:2], 0.7999, "fails"), (A.P8_CASES[1][:2], None, None)):
        check("P8 a %s %s" % (w, x), A.p8(o, {**good, (l, w): x}, "cor", K.NINE)["8/a/verdict"] == want)
    top, low = "t/%s/repeated/cor/within/point/12/" % A.TOP, "t/%s/repeated/cor/within/point/5/" % A.LOW
    for key, x, want in ((top + "N", 120, "holds"), (top + "N", 121, "fails"), (top + "N", 14, "fails"),
                         (low + "modules_ratio", 49.9, "fails"), (low + "modules_ratio", None, "holds")):
        check("P8 b %s" % x, A.p8(dict(o, **{key: x}), good, "cor", K.NINE)["8/b/verdict"] == want)


def compare(a, b, *extra):
    with contextlib.redirect_stdout(io.StringIO()) as s:
        code = V.main([a, b, *extra])
    return code, s.getvalue()


def main(lap, ind, work):
    os.makedirs(work, exist_ok=True)
    edges()
    print("the rules at their edges: %d checks, %d failed" % (COUNT[0], len(FAILS)))
    M, I = os.path.join(work, "main.json"), os.path.join(work, "ind.json")
    jobs = [subprocess.Popen([sys.executable, "-I", os.path.join(ROOT, *p), "--laptop", d, "--out", o, "--quick",
                              "--no-stage8-check", "--workers", "2"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for p, d, o in ((("src", "stage9", "s9_analysis.py"), lap, M), (("verification", "stage9", "independent", "ind9.py"), ind, I))]
    logs = [p.communicate()[0] for p in jobs]
    check("both codes ran", all(p.returncode == 0 for p in jobs), str(logs)[-600:])
    code, text = compare(M, I, "--experiments", "400")
    check("the two codes agree", code == 0, text)
    print(text.strip())

    # planted faults, without the simulations: their numbers are fixed, and only what does not rest on them is compared
    sim = {"share_simulated": 0.0, "share_simulated_mcse": 0.0, "median_gap_without": 0.0, "median_gap_with": 0.0,
           "median_gap_diff_points": 0.0, "median_gap_diff_points_mcse": 0.0, "delta": 1.0, "delta_mcse": 0.0,
           "sd_pair": 1.0, "pairs_needed": 10, "pairs_needed_mcse": 0.0}

    class Pool:                                            # in this process, so that the planted faults are seen
        def __init__(self, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def map(self, f, jobs, chunksize=1):
            return iter([dict(sim, share_analytic=0.01) if f is A._sim else (0, 1, 0.0) for _ in jobs])
    A.ProcessPoolExecutor = Pool
    base = {k: v for k, v in json.load(open(I)).items() if "/sim/" not in k and "/within/" not in k and "/8/" not in k
            and "/4/b" not in k and not k.endswith("/4/verdict") and not k.startswith(("P/8", "P/4/b", "P/4/verdict"))}
    ref = os.path.join(work, "ref.json")
    json.dump(base, open(ref, "w"))

    def trial():
        with contextlib.redirect_stdout(io.StringIO()):
            A.main(["--laptop", lap, "--out", os.path.join(work, "f.json"), "--no-stage8-check"])
        out = os.path.join(work, "rep.json")
        compare(os.path.join(work, "f.json"), ref, "--out", out)
        return len(json.load(open(out))["failed"])
    check("no fault, no difference", trial() == 0)
    within = K.within_n
    K.within_n = lambda *a: 10                             # the search is slow and is compared in (2)
    keep = (K.Q_BALL, K.T_IND, K.v_pop, K.offsets, dict(K.MEDIAN), K.PACK, A.read_laptop, K.error_sd, K.P11_SHARE, A.median)

    def fault(name, do):
        do()
        n = trial()
        K.Q_BALL, K.T_IND, K.v_pop, K.offsets, m, K.PACK, A.read_laptop, K.error_sd, K.P11_SHARE, A.median = keep
        K.MEDIAN.update(m)
        print("fault, %s: %d numbers differ" % (name, n))
        check("fault caught: " + name, n > 0)

    def no_substitute(folder):
        T = keep[6](folder)
        for t in T.values():
            t["source"] = "own"
        return T
    fault("the ball of a 90 % level", lambda: setattr(K, "Q_BALL", 1.25))
    fault("two independent readings a minute", lambda: setattr(K, "T_IND", 30.0))
    fault("the sample variance for v_T", lambda: setattr(K, "v_pop", lambda x: keep[2](x) * 4 / 3))
    fault("offsets from the first cell", lambda: setattr(K, "offsets", lambda x: x - x[0]))
    fault("another lever as the cold median", lambda: K.MEDIAN.update(cold=14))
    fault("another pack lever", lambda: setattr(K, "PACK", 2))
    fault("the rest readings' variance left out", lambda: setattr(K, "error_sd", lambda F, s, n, r=None: keep[7](F, s, n)))
    fault("flagged tests keep their own weight's name", lambda: setattr(A, "read_laptop", no_substitute))
    fault("a mean for the median", lambda: setattr(A, "median", lambda v: sum(v) / len(v)))
    K.within_n = within
    print("%d checks" % COUNT[0])
    print("FAILED: %s" % FAILS if FAILS else "ALL CHECKS PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
