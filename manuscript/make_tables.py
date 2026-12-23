#!/usr/bin/env python3
"""Brief 39: Tables 1 to 4 of the manuscript, written to manuscript/tables.tex from the results files.

Every number in a table is read here from a results file or from git (the commit that first added each stage's
predictions file); none is typed. Text cells (what a dataset is, what it gives) are words, and their numerals are
listed with their sources in manuscript/literals.csv, which numbers_check.py checks like the main text's.

Usage: python3 -I manuscript/make_tables.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trace_numbers as tn                                                          # noqa: E402

ROOT = tn.ROOT


def f(v, d):
    return tn.fmt(v, "f", d)


def sg(v, d):
    return tn.fmt(v, "sgn", d)


def first_commit(path):
    out = subprocess.run(["git", "-C", ROOT, "log", "--diff-filter=A", "--format=%h", "--", path],
                         capture_output=True, text=True, check=True).stdout.split()
    if not out:
        raise SystemExit("no commit adds " + path)
    return out[-1]


# ------------------------------------------------------------------------------------------------ Table 1
def t1():
    rows = [
        (r"Dynamic cycling \cite{Geslin2025,GeslinData}",
         r"SiO$_x$-graphite/NCA cylindrical; %s protocols, two cells each; 35\,\textdegree C" % P("geslin_protocols"),
         r"floor (%s duplicate pairs, from \cite{SatteFloor})" % P("floorG_pairs"),
         r"CC BY 4.0"),
        (r"KIT ageing \cite{Luh2024,LuhData}",
         r"LG INR18650HG2, NMC against SiO$_x$-graphite; %s protocols at 0, 10, 25, 40\,\textdegree C, three cells each"
         % P("kit_protocols"),
         r"lever between pool temperatures and within sets; floor", r"CC BY 4.0"),
        (r"Sandia cycling \cite{Preger2020}",
         r"LFP, NCA, NMC 18650; 15, 25, 35\,\textdegree C; 0.5C to 3C discharge",
         r"levers for three chemistries; no usable floor", r"shared by Battery Archive on request"),
        (r"Fast charging \cite{Severson2019,Attia2020}",
         r"A123 LFP; 3.6C to 8C charge; 30\,\textdegree C chamber",
         r"lever within and between policies", r"CC BY 4.0"),
        (r"Packs held apart \cite{NaylorMarlow2024,NaylorMarlowData}",
         r"Kokam pouch, NMC/LCO blend; six packs of two in parallel; 2C; plates at set points",
         r"lever between and inside packs; floor of uniform packs", r"CC BY 4.0"),
        (r"Parallel modules \cite{Piombo2024dib,Piombo2024est,PiomboData}",
         r"four 21700 cells in parallel (NMC, NCA or mixed); %s tests at 10, 25, 40\,\textdegree C and 0, 1, "
         r"3\,m$\Omega$" % P("n_tests"),
         r"measured spread between cells, modelled inside a cell; no lifetime", r"CC BY 4.0"),
    ]
    L = [r"\begin{table}[p]", r"\centering\small",
         r"\caption{The six datasets: what each holds and what it gives. None is redistributed; every value derived "
         r"from them is attributed to its source.}", r"\label{tab:data}",
         r"\begin{tabular}{@{}p{0.18\linewidth}p{0.33\linewidth}p{0.25\linewidth}p{0.14\linewidth}@{}}", r"\toprule",
         r"Dataset & Cells and conditions & What it gives here & Licence \\", r"\midrule"]
    for r in rows:
        L.append(" & ".join(r) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return L


PR = {}


def P(key):
    return PR[key]["printed"]


# ------------------------------------------------------------------------------------------------ Table 2
def t2():
    lev = tn.levers()

    def pick(test):
        v = [float(l["s_pct_per_K"]) for l in lev if test(l["id"])]
        return v

    groups = [
        ("KIT", r"between pools, 25 to 40\,\textdegree C", lambda i: i.startswith("KIT ") and i.endswith("25 to 40 C"),
         "warm"),
        ("KIT", r"between pools, 10 to 25\,\textdegree C", lambda i: i.startswith("KIT ") and i.endswith("10 to 25 C"),
         "cold"),
        ("Sandia, NMC", r"between chambers, 25 to 35\,\textdegree C", lambda i: i == "Sandia NMC 25 to 35 C", "warm"),
        ("Sandia, NCA", r"between chambers, 25 to 35\,\textdegree C", lambda i: i == "Sandia NCA 25 to 35 C", "none"),
        ("Sandia, LFP, NCA, NMC", r"between chambers, 15 to 25\,\textdegree C",
         lambda i: i.startswith("Sandia ") and i.endswith("15 to 25 C"), "cold"),
        ("Fast charging", r"within policies (pooled and each dataset)", lambda i: i.startswith("Stage 6 ")
         and i.endswith("s_w"), "none"),
        ("Fast charging", r"between policies (pooled and each dataset)", lambda i: i.startswith("Stage 6 ")
         and i.endswith("s_b"), "none"),
        ("Packs held apart", r"between uniform packs", lambda i: i in ("Stage 7 s1", "Stage 7 s2", "Stage 7 s_b"),
         "none"),
        ("Packs held apart", r"inside packs held apart", lambda i: i in ("Stage 7 s_w", "Stage 7 s_pf"), "none"),
    ]
    band = {"warm": r"warm", "cold": r"cold", "none": r"none"}
    L = [r"\begin{table}[p]", r"\centering\small",
         r"\caption{The %s levers $s = -\mathrm{d}\ln L/\mathrm{d}T$ (\%%~per~K; positive when the warmer cell lives "
         r"shorter), by dataset and comparison, and the band each enters in the module. Each lever with its 95\%% "
         r"interval is in Table~S%s.}" % (P("n_levers"), P("tabS_levers")),
         r"\label{tab:levers}",
         r"\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{@{}p{0.2\linewidth}p{0.36\linewidth}rll@{}}", r"\toprule",
         r"Dataset & Comparison & Levers & Range, \% per K & Band \\", r"\midrule"]
    total = 0
    for name, comp, test, b in groups:
        v = pick(test)
        total += len(v)
        rng = sg(v[0], 2) if len(v) == 1 else "%s to %s" % (sg(min(v), 2), sg(max(v), 2))
        L.append(r"%s & %s & %d & %s & %s \\" % (name, comp, len(v), rng, band[b]))
    if total != len(lev):
        raise SystemExit("the table rows hold %d of %d levers" % (total, len(lev)))
    L += [r"\bottomrule", r"\end{tabular}",
          r"\par\smallskip\parbox{\linewidth}{\footnotesize Warm band: %s levers of both signs; the lever at the median "
          r"magnitude is %s \%% per K and the signed median %s \%% per K. Cold band: %s levers; the lever at the median "
          r"magnitude is %s \%% per K, the steepest %s \%% per K.}" % (P("n_warm"), P("warm_median"),
                                                                   P("warm_signed_median"), P("n_cold"),
                                                                   P("cold_median"), P("cold_largest")),
          r"\end{table}"]
    return L


# ------------------------------------------------------------------------------------------------ Table 3
def t3():
    g = tn.J("results/stage8_paper_numbers.json", "grid")
    L = [r"\begin{table}[p]", r"\centering\small",
         r"\caption{The measured spread between four cells in parallel: $S_\mathrm{mean}$ (K), the mean over a "
         r"discharge of the spread of the cells' surface rises, as the mean of the six tests at each ambient and "
         r"interconnection resistance; in brackets the mean rest floor $F$ (K), and the tests of six whose "
         r"$S_\mathrm{mean}$ exceeds $3F$.}", r"\label{tab:grid}",
         r"\begin{tabular}{@{}lccc@{}}", r"\toprule",
         r"Ambient & 0\,m$\Omega$ & 1\,m$\Omega$ & 3\,m$\Omega$ \\", r"\midrule"]
    for T in ("10", "25", "40"):
        cells = []
        for R in ("0", "1", "3"):
            c = g["T%s_R%s" % (T, R)]
            cells.append(r"%s (%s; %d of %d)" % (f(c["S_mean_mean_K"], 2), f(c["F_mean_K"], 2), c["over_3F"], c["of"]))
        L.append(r"%s\,\textdegree C & %s \\" % (T, " & ".join(cells)))
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return L


# ------------------------------------------------------------------------------------------------ Table 4
def t4():
    S = tn.J("results/stage8_summary.json", "registered", "partC_p11")
    order = sorted(tn.REGISTERED_P11, key=lambda l: (int(l.rsplit("T", 1)[1]), int(l.split("_R")[1].split("_")[0])))
    L = [r"\begin{table}[htbp]", r"\centering\small",
         r"\caption{The product in the nine registered modules (the NMC tests labelled unaged; test 32's file lists the aged cell): the standard deviation of the "
         r"four cells' temperature offsets, and at the band's median lever the thermal share of the variance of "
         r"lifetime within a module, the rise of the median first-to-last gap, and the pairs of modules a paired "
         r"comparison would need for 80\,\% power at the 5\,\% level.}", r"\label{tab:S-product}",
         r"\begin{tabular}{@{}lrrrrr@{}}", r"\toprule",
         r"Ambient & Resistance & Offsets, sd (K) & Share (\%) & Rise (points) & Pairs \\", r"\midrule"]
    for lab in order:
        T = lab.rsplit("T", 1)[1]
        R = lab.split("_R")[1].split("_")[0]
        p = S[lab]
        L.append(r"%s\,\textdegree C & %s\,m$\Omega$ & %s & %s & %s & %s \\" % (
            T, R, f(tn.offsets_sd(lab), 3), tn.fmt(p["share_pct"], "f", 3 if p["share_pct"] < 0.1 else 2),
            f(p["median_rise_points"], 3), tn.fmt(p["pairs"], "int")))
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return L


# ------------------------------------------------------------------------------------------------ Table 5
STAGES = [(1, "predictions.md", r"Do published ageing laws need more than a module offers to reach the floor?"),
          (2, "predictions_stage2.md", r"The lever between temperatures, and the floor, in replicate data"),
          (3, "predictions_stage3.md", r"The lever in a second laboratory's data"),
          (4, "predictions_stage4.md", r"The measured levers in the module, and the experiment that would settle it"),
          (5, "predictions_stage5.md", r"The lever within replicate sets"),
          (6, "predictions_stage6.md", r"The lever within and between fast-charging policies"),
          (7, "predictions_stage7.md", r"The lever inside packs held apart"),
          (8, "predictions_stage8.md", r"The spread measured in parallel modules, and what it does to lifetime"),
          (9, "predictions_stage9.md", r"The share against the averaging window, the resolution, the floor and the lever, and a design within modules")]


def t5():
    v = tn.verdicts()
    L = [r"\begin{table}[p]", r"\centering\small",
         r"\caption{The registration record: each stage's question, the commit that first added its predictions, and "
         r"its verdicts. Each prediction with its rule and value is in Table~S%s.}" % P("tabS_pred"),
         r"\label{tab:reg}",
         r"\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{@{}rp{0.30\linewidth}lrrrr@{}}", r"\toprule",
         r"Stage & Question & Commit & Registered & Held & Failed & Unscored \\", r"\midrule"]
    tot = [0, 0, 0, 0]
    for s, path, q in STAGES:
        c = [len(v[s]), sum(x == "held" for x in v[s].values()), sum(x == "failed" for x in v[s].values()),
             sum(x == "not scored" for x in v[s].values())]
        tot = [a + b for a, b in zip(tot, c)]
        L.append(r"%d & %s & \texttt{%s} & %d & %d & %d & %d \\" % (s, q, first_commit(path), *c))
    L += [r"\midrule", r"& All & & %d & %d & %d & %d \\" % tuple(tot), r"\bottomrule", r"\end{tabular}",
          r"\par\smallskip\parbox{\linewidth}{\footnotesize Of the %s failures, %s, all of stage 1, were expected by "
          r"its own predictions, whose central values already lay outside their rules; the other %s were not. "
          r"No count is changed by this note.}" % (P("n_failed"), P("fail_expected"), P("fail_unexpected")),
          r"\end{table}"]
    return L


WINDOWS = [("cycle", "The cycle (registered)"), ("charge_after", "The charge after the discharge"),
           ("charges", "Both charges"), ("loaded", "The loaded part"), ("repeated", "The repeated cycle"),
           ("throughput_own", "The cycle by the cell's own current"), ("discharge", "The discharge")]


def t6():
    """The share against the averaging window (results/stage9_paper_numbers.json, w)."""
    W = tn.J("results/stage9_paper_numbers.json", "w")
    f = lambda v, d: tn.fmt(v, "f", d)
    pc = lambda v: tn.fmt(v, "pct", 3 if v < 0.001 else 2)
    L = [r"\begin{table}[p]", r"\centering\small",
         r"\caption{The share against the averaging window, in the nine registered modules and in all %s module tests, "
         r"at each band's median lever and the dynamic-cycling floor. sd: the standard deviation of the four offsets; "
         r"resolved: the offsets' standard deviation exceeds %s times its error; $v_T$ ratio: the median over the %s "
         r"tests of the window's variance of the offsets over the registered cycle's; at or above 5\,\%%: modules "
         r"whose share reaches 5\,\%%; last column: the largest share in the nine under the lever measured inside packs. "
         r"The discharge was computed from committed tables before the predictions and is not blind.}"
         % (P("n_tests"), P("s9_const"), P("n_tests")),
         r"\label{tab:windows}", r"\setlength{\tabcolsep}{3pt}",
         r"\begin{tabular}{@{}p{0.2\linewidth}>{\centering\arraybackslash}p{0.11\linewidth}>{\centering\arraybackslash}p{0.11\linewidth}>{\centering\arraybackslash}p{0.11\linewidth}>{\centering\arraybackslash}p{0.11\linewidth}>{\centering\arraybackslash}p{0.11\linewidth}>{\centering\arraybackslash}p{0.11\linewidth}@{}}", r"\toprule",
         r"Window & sd in the nine (K) & Resolved, 9 / %s & $v_T$ ratio & Share in the nine (\%%) & $\geq$ 5\,\%%, 9 / %s & At the pack lever (\%%) \\"
         % (P("n_tests"), P("n_tests")), r"\midrule"]
    for k, name in WINDOWS:
        w = W[k]
        L.append(r"%s & %s to %s & %d / %d & %s & %s to %s & %d / %d & %s \\" % (
            name, f(w["sd_min"], 3), f(w["sd_max"], 3), w["resolved_nine"], w["resolved_54"], f(w["v_over_cycle"], 2),
            pc(w["share_min"]), pc(w["share_max"]), w["atleast5_nine"], w["atleast5_54"], pc(w["pack_max"])))
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    return L


def main():
    PR.update(tn.build())
    head = ["% written by manuscript/make_tables.py; do not edit"]
    out = list(head)
    for t in (t1, t2, t3, t5, t6):
        out += t() + [""]
    open(os.path.join(HERE, "tables.tex"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    sup = head + t4()
    open(os.path.join(HERE, "supp_tables.tex"), "w", encoding="utf-8").write("\n".join(sup) + "\n")
    print("tables written")


if __name__ == "__main__":
    main()
