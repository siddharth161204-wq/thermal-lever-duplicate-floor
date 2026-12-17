"""Stage 8: the study's laptop part (src/stage8/s8_laptop.py) against the made-up archive's planted answers.

Usage: python3 -I tests/stage8_laptop_test.py WORK_DIR [--raw]
Builds the made-up archive (tests/stage8_fixture.py) in WORK_DIR, runs the laptop part on it, and checks every planted
answer that applies; also that a wrong archive or a wrong entry stops the run with exit code 3. Prints one line a
group of checks and ends with ALL CHECKS PASSED or the failures.
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import stage8_fixture as FX          # noqa: E402

FAILS = []
COUNT = [0]


def check(name, ok, detail=""):
    COUNT[0] += 1
    if not ok:
        FAILS.append("%s %s" % (name, detail))


def close(a, b, rel=1e-9, ab=1e-12):
    return a is not None and b is not None and abs(a - b) <= max(ab, rel * max(abs(a), abs(b)))


def run_laptop(arc_dir, out, extra=()):
    cmd = [sys.executable, "-I", os.path.join(ROOT, "src", "stage8", "s8_laptop.py"), "--archive",
           os.path.join(arc_dir, "archive.zip"), "--manifest", os.path.join(arc_dir, "manifest_files.csv"),
           "--table5", os.path.join(ROOT, "inputs", "piombo2024", "table5_test_matrix.csv"), "--calibration",
           os.path.join(ROOT, "results", "stage8_a0_ambient_calibration", "calibration.csv"), "--out", out] + list(extra)
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def main(work, raw):
    arc = os.path.join(work, "archive")
    if os.path.exists(work):
        shutil.rmtree(work)
    FX.build(arc, raw=raw)
    out = os.path.join(work, "out")
    code, log = run_laptop(arc, out)
    check("laptop exit", code == 0, log[-2000:])
    if code != 0:
        return finish()
    L = json.load(open(os.path.join(out, "laptop.json")))["tests"]
    truth = json.load(open(os.path.join(arc, "truth.json")))["tests"]
    check("54 tests", len(L) == 54, str(len(L)))
    n = {"flags": 0, "temps": 0, "currents": 0, "heats": 0, "tau": 0}
    for lab, tr in truth.items():
        t = L[lab]
        c = t["cells"]
        check(lab + " number", t["number"] == tr["number"])
        check(lab + " settled_rises", t["settled_rises"] == tr["settled_rises"], str((t["settled_rises"], tr["settled_rises"])))
        check(lab + " settled_spread", t["settled_spread"] == tr["settled_spread"])
        check(lab + " tol", close(t["tol_K"], tr["tol_K"], 1e-6), str((t["tol_K"], tr["tol_K"])))
        check(lab + " usable", t["currents"]["usable"] == tr["currents_usable"])
        check(lab + " flag_registered", t["currents"]["flag_registered"] == tr["flag_registered"])
        check(lab + " flag_1pct", t["currents"]["flag_1pct"] == tr["flag_1pct"])
        n["flags"] += 1
        for i in range(4):
            check(lab + " zero %d" % i, close(c[i]["zero_A"], tr["zero_A"][i], 1e-9))
        if "S_mean_K" in tr:
            n["temps"] += 1
            for key in ("S_mean_K", "S_max_K", "F_K"):
                check(lab + " " + key, close(t[key], tr[key]), str((t[key], tr[key])))
            for i in range(4):
                check(lab + " c%d" % i, close(c[i]["cycle_mean_rise_K"], tr["cycle_mean_rise_K"][i]))
                check(lab + " d%d" % i, close(c[i]["discharge_mean_rise_K"], tr["discharge_mean_rise_K"][i]))
        if "share" in tr:
            n["currents"] += 1
            check(lab + " k", close(t["currents"]["k"], tr["k"], 1e-9), str((t["currents"]["k"], tr["k"])))
            for i in range(4):
                check(lab + " share %d" % i, close(c[i]["share_registered"], tr["share"][i], 1e-9))
            if "heat_kJ" in tr:
                n["heats"] += 1
                for i in range(4):
                    check(lab + " Q0 %d" % i, close(c[i]["Q0_Ah"], tr["Q0_Ah"][i], 1e-9), str((c[i]["Q0_Ah"], tr["Q0_Ah"][i])))
                    check(lab + " heat %d" % i, close(c[i]["heat_kJ"], tr["heat_kJ"][i], 1e-9),
                          str((c[i]["heat_kJ"], tr["heat_kJ"][i])))
        if tr["settled_rises"] and tr["number"] not in FX.QUANT:
            n["tau"] += 1
            for i in range(4):
                check(lab + " tau %d" % i, close(c[i]["tau_s"], tr["tau_s"][i], 1e-6), str((c[i]["tau_s"], tr["tau_s"][i])))
                check(lab + " tau600 differs %d" % i, not close(c[i]["tau_600_s"], tr["tau_s"][i], 1e-6))
    print("laptop part: checks on", n)
    if raw:
        rc = [l.split(",") for l in open(os.path.join(out, "raw_check.csv")).read().splitlines()[1:]]
        best = {}
        for r in rc:
            key = (r[0], r[1])
            best.setdefault(key, []).append((float(r[5]), r[2], r[3], r[4]))
        for (lab, cell), v in best.items():
            m = min(v)
            check(lab + " raw " + cell, m[0] < 1e-9 and m[1] == cell and m[2] == "line" and m[3] == "1", str(m))
        print("raw check: %d cells" % len(best))
    # a wrong archive and a wrong entry stop the run with exit code 3, before anything is written
    bad = os.path.join(work, "bad")
    os.makedirs(bad)
    shutil.copy(os.path.join(arc, "archive.zip"), bad)
    lines = open(os.path.join(arc, "manifest_files.csv")).read().splitlines()
    open(os.path.join(bad, "manifest_files.csv"), "w").write("\n".join([lines[0].replace("bytes=", "bytes=1")] + lines[1:]) + "\n")
    code, log = run_laptop(bad, os.path.join(bad, "o1"))
    check("wrong archive stops", code == 3 and log.startswith("STOP:") and not os.path.exists(os.path.join(bad, "o1")), log)
    parts = lines[3].rsplit(",", 1)
    open(os.path.join(bad, "manifest_files.csv"), "w").write("\n".join(lines[:3] + [parts[0] + "," + "0" * 64] + lines[4:]) + "\n")
    code, log = run_laptop(bad, os.path.join(bad, "o2"))
    check("wrong entry stops", code == 3 and "STOP:" in log, log[-500:])
    return finish()


def finish():
    print("%d checks, %d failed" % (COUNT[0], len(FAILS)))
    for f in FAILS[:40]:
        print("FAIL", f)
    print("ALL CHECKS PASSED" if not FAILS else "FAILURES")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], "--raw" in sys.argv))
