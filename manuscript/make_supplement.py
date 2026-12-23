#!/usr/bin/env python3
"""Brief 39, Part M5: the generated tables of the supplement, written from the repository's records.

supp_levers.tex      Table S1, the forty levers with their 95 % intervals (results/stage7_partC_levers.csv)
supp_predictions.tex Table S2, every registered prediction as its predictions file states it, with its verdict as its
                     stage's scorecard gives it (and, for Stages 7 and 8, the pass rule the scorecard records)
supp_tables.tex      Table S3, the product in the nine registered modules (written by make_tables.py)
supp_tests.tex       Table S4, the 54 module tests (results/stage8_tests.csv)
supp_part0.tex       Section S6's result: results/part0_test32.json if Part 0 has run, otherwise a marked gap

Every number is copied by this script from the file named; none is typed.

Usage: python3 -I manuscript/make_supplement.py
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trace_numbers as tn                                                          # noqa: E402

ROOT = tn.ROOT


def esc(s):
    s = s.replace("\\", r"\textbackslash{}")
    for a, b in (("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}"),
                 ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}"), ("<", r"\textless{}"),
                 (">", r"\textgreater{}"), ("|", r"\textbar{}")):
        s = s.replace(a, b)
    return s.replace("°", r"\textdegree{}").replace("−", "-").replace("–", "-").replace("—", "-")


def f(v, d):
    return tn.fmt(v, "f", d)


# ------------------------------------------------------------------------------------------------ Table S1
def levers():
    L = tn.levers()
    out = [r"\begingroup\small\setlength{\tabcolsep}{4pt}",
           r"\begin{longtable}{@{}p{0.04\linewidth}p{0.3\linewidth}p{0.28\linewidth}rr@{}}",
           r"\caption{The forty levers $s$ (\% per K; positive when the warmer cell lives shorter) with their 95\,\% "
           r"intervals, as \texttt{results/stage7\_partC\_levers.csv} lists them, with the stage and source of each.}"
           r"\label{tab:S-levers}\\", r"\toprule",
           r"No. & Lever & Conditions & $s$ & 95\,\% interval \\", r"\midrule", r"\endfirsthead",
           r"\toprule No. & Lever & Conditions & $s$ & 95\,\% interval \\ \midrule", r"\endhead"]
    for r in L:
        out.append(r"%s & %s (%s) & %s & %s & %s to %s \\" % (
            r["j"], esc(r["id"]), esc(r["source"]), esc(r["conditions"]), tn.fmt(float(r["s_pct_per_K"]), "sgn", 2),
            tn.fmt(float(r["ci95_lo"]), "sgn", 2), tn.fmt(float(r["ci95_hi"]), "sgn", 2)))
    out += [r"\bottomrule", r"\end{longtable}", r"\endgroup"]
    return out


# ------------------------------------------------------------------------------------------------ Table S2
FILES = {1: "predictions.md", 2: "predictions_stage2.md", 3: "predictions_stage3.md", 4: "predictions_stage4.md",
         5: "predictions_stage5.md", 6: "predictions_stage6.md", 7: "predictions_stage7.md", 8: "predictions_stage8.md",
         9: "predictions_stage9.md"}
SCORE = {1: "results/prediction_scorecard.json", 2: "results/stage2_scorecard.json", 3: "results/stage3_scorecard.json",
         4: "results/stage4_scorecard.json", 5: "results/stage5_scorecard.json", 6: "results/stage6_scorecard.json",
         7: "results/stage7_scorecard.json", 8: "results/stage8_scorecard.json",
         9: "results/stage9_scorecard.json"}


def statements(stage):
    text = open(os.path.join(ROOT, FILES[stage]), encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"(?m)^\**(P\d+)[.: ]\**\s*(.+)$", text):
        out.setdefault(m.group(1), m.group(2).strip().strip("*"))
    return out


def rules(stage):
    if stage == 7:
        return {r["id"]: r.get("rule", "") for r in tn.J(SCORE[7], "rows")}
    if stage == 8:
        return {r["prediction"]: r.get("rule", "") for r in tn.J(SCORE[8], "rows")}
    if stage == 9:
        return {k: v.get("rule", "") for k, v in tn.J(SCORE[9], "registered").items()}
    return {}


def predictions():
    v = tn.verdicts()
    out = [r"\begingroup\small\setlength{\tabcolsep}{4pt}", r"\begin{longtable}{@{}rrp{0.66\linewidth}l@{}}",
           r"\caption{Every registered prediction, as its stage's predictions file states it (for Stages 7 to 9 "
           r"with the pass rule its scorecard records), and its verdict as the stage's scorecard gives it. The files "
           r"are in the repository; each stage's scorecard holds the values each verdict rests on.}"
           r"\label{tab:S-pred}\\", r"\toprule", r"Stage & No. & Prediction & Verdict \\", r"\midrule",
           r"\endfirsthead", r"\toprule Stage & No. & Prediction & Verdict \\ \midrule", r"\endhead"]
    for s in range(1, 10):
        st, ru = statements(s), rules(s)
        for p in sorted(v[s], key=lambda k: int(k[1:])):
            if p not in st:
                raise SystemExit("no statement for stage %d %s in %s" % (s, p, FILES[s]))
            txt = st[p] + ((" Rule: " + ru[p]) if ru.get(p) else "")
            out.append(r"%d & %s & %s & %s \\" % (s, p, esc(txt), v[s][p]))
        out.append(r"\midrule" if s < 9 else r"\bottomrule")
    out += [r"\end{longtable}", r"\endgroup"]
    return out


# ------------------------------------------------------------------------------------------------ Table S4
def tests():
    T = tn.CSV("results/stage8_tests.csv")
    out = [r"\begingroup\small\setlength{\tabcolsep}{4pt}", r"\begin{longtable}{@{}rlrrllrrrr@{}}",
           r"\caption{The 54 module tests as \texttt{results/stage8\_tests.csv} gives them: ambient (\textdegree C), "
           r"interconnection resistance (m$\Omega$), chemistry, the label's ageing, the mean spread over the discharge "
           r"$S_\mathrm{mean}$ and the same spread uncorrected $U_\mathrm{mean}$, the rest floor $F$ (all K), and the "
           r"position of the warmest cell.}\label{tab:S-tests}\\", r"\toprule",
           r"Test & Module & Amb. & R & Chem. & Ageing & $S_\mathrm{mean}$ & $U_\mathrm{mean}$ & $F$ & Warmest \\",
           r"\midrule", r"\endfirsthead",
           r"\toprule Test & Module & Amb. & R & Chem. & Ageing & $S_\mathrm{mean}$ & $U_\mathrm{mean}$ & $F$ & "
           r"Warmest \\ \midrule", r"\endhead"]
    for r in T:
        out.append(r"%s & %s & %s & %s & %s & %s & %s & %s & %s & %s \\" % (
            r["test"], r["module"], r["ambient_C"], r["R_mohm"], r["chemistry"], r["ageing_label"],
            f(float(r["S_mean_K"]), 3), f(float(r["U_mean_K"]), 3), f(float(r["F_K"]), 3), r["warmest"]))
    out += [r"\bottomrule", r"\end{longtable}", r"\endgroup"]
    return out


# ------------------------------------------------------------------------------------------------ Table S5
def windows9():
    M = tn.J("results/stage9_paper_numbers.json", "m")
    rows = [("T10R0", "10", "0"), ("T10R1", "10", "1"), ("T10R3", "10", "3"), ("T25R0", "25", "0"), ("T25R1", "25", "1"),
            ("T25R3", "25", "3"), ("T40R0", "40", "0"), ("T40R1", "40", "1"), ("T40R3", "40", "3")]
    pc = lambda v: "0" if 100 * v < 0.0005 else f(100 * v, 3 if 100 * v < 0.1 else 2)
    sh = lambda c: pc(c["share"]) + ("" if c["resolved"] else r"$^u$")
    iv = lambda c: "%s to %s" % (pc(c["tc_lo"]), pc(c["tc_hi"]))
    out = [r"\begingroup\small\setlength{\tabcolsep}{3pt}", r"\begin{longtable}{@{}rrllllrr@{}}",
           r"\caption{The share in each of the nine registered modules (per cent) at the band's median lever and the "
           r"registered floor, over the registered cycle, the repeated cycle and the discharge, from "
           r"\texttt{results/stage9\_paper\_numbers.json}; $^u$: offsets not resolved, so the share is biased "
           r"high. Beside them the repeated cycle's range from the thermocouples' error alone, its share at the "
           r"lever measured inside packs, and the modules the design within modules needs over the repeated cycle "
           r"and over the discharge. The discharge was computed before the predictions and is not blind.}"
           r"\label{tab:S-windows}\\", r"\toprule",
           r"Amb. & R & Cycle & Repeated & Discharge & Repeated, sensors & Rep., packs & $N$ rep., dis. \\",
           r"\midrule", r"\endfirsthead", r"\endhead"]
    for k, a, r in rows:
        m = M[k]
        out.append(r"%s & %s & %s & %s & %s & %s & %s & %s, %s \\" % (
            a, r, sh(m["cycle"]), sh(m["repeated"]), sh(m["discharge"]), iv(m["repeated"]), pc(m["repeated"]["pack"]),
            tn.fmt(m["repeated"]["median_"]["N"], "int", None), tn.fmt(m["discharge"]["median_"]["N"], "int", None)))
    out += [r"\bottomrule", r"\end{longtable}", r"\endgroup"]
    return out


# ------------------------------------------------------------------------------------------------ Part 0
def part0():
    p = os.path.join(ROOT, "results", "part0_test32.json")
    if not os.path.exists(p):
        return [r"\gapmark{Part 0 has not run: the laptop step that reads test 32's cells is pending, so no result is "
                r"given here.}"]
    d = json.load(open(p, encoding="utf-8"))
    return [r"The full record, with every cell's capacity and resistance and every simulated share, is "
            r"\texttt{results/part0\_test32.json} (%s)." % esc(d["label"])]


def main():
    import make_tables as mt
    mt.PR.update(tn.build())
    w = lambda name, lines: open(os.path.join(HERE, name), "w", encoding="utf-8").write(
        "\n".join(["% written by manuscript/make_supplement.py; do not edit"] + lines) + "\n")
    w("supp_levers.tex", levers())
    w("supp_predictions.tex", predictions())
    w("supp_tests.tex", tests())
    w("supp_part0.tex", part0())
    w("supp_windows.tex", windows9())
    print("supplement tables written")


if __name__ == "__main__":
    main()
