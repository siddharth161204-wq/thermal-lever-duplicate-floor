#!/usr/bin/env python3
"""Brief 39, Part M7 (1): list every number in the manuscript that cannot be traced to a source.

A number is traced when it is
  (a) written as \\val{key}, and trace_numbers.py resolves that key from a results file (numbers.json holds the key, its
      source and the value it read; the check re-runs nothing but confirms every key used is defined and has a value), or
  (b) written in digits and covered by a row of literals.csv: the row names the file, the numeral and a context string
      that holds the numeral and occurs in that file over the numeral's position, and an evidence string that holds the
      numeral (commas and spaces ignored; a row may name several numerals, separated by semicolons) and occurs in the named source file of the repository or the manuscript folder.

The texts checked are main.tex, figures.tex, supplement.tex and highlights.tpl (highlights.txt is rendered from it, each {key} a value), after removing comments, \\cite, \\ref,
\\label, \\url, \\includegraphics and \\gapmark arguments and the indices of mathematical symbols (sub- and superscripts),
and the text strings of make_tables.py and make_figures.py (the words they print into tables and figures; their numbers
are read from results files by the same scripts). Numbers written as words are not checked by this script.

It also checks, from the compiled supplement's build/supplement.aux, that the table and section numbers the
main text names (Table S1, S2, S3, Section S6) are those the supplement gives.

Writes manuscript/numbers_check.log: the untraceable numbers, one per line, and nothing else when there are none.

Usage: python3 -I manuscript/numbers_check.py
"""
import ast
import csv
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NUM = re.compile(r"(?<![A-Za-z0-9\\@.%])\d[\d,]*(?:\.\d+)?")


def norm(t):
    t = t.replace("\\textdegree", "°").replace("\\,", " ").replace("\\%", "%").replace("~", " ").replace("$-$", "-")
    return re.sub(r"\s+", " ", t)


def strip_tex(t):
    t = t.split("\\begin{document}", 1)[-1]
    t = re.sub(r"(?m)(?<!\\)%.*$", "", t)
    for c in ("val", "cite", "ref", "label", "url", "includegraphics", "gapmark", "bibliography", "bibliographystyle",
              "input", "usepackage", "begin", "end", "setlength", "documentclass", "modulolinenumbers"):
        t = re.sub(r"\\%s\*?(\[[^]]*\])?\{[^{}]*\}(\{[^{}]*\})?" % c, " ", t)
    t = re.sub(r"\\documentclass\[[^]]*\]", " ", t)
    t = re.sub(r"p\{0\.\d+\\linewidth\}", " ", t)
    parts = re.split(r"(?<!\\)\$", t)
    for i in range(1, len(parts), 2):                    # inside maths: drop sub- and superscripts
        parts[i] = re.sub(r"[\^_](\{[^{}]*\}|\\?[A-Za-z0-9])", " ", parts[i])
    return norm("$".join(parts))


def script_strings(path):
    """The text a script prints into a table or a figure: its string constants that are not file paths, results keys,
    format strings, colours or code."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    parent = {}
    for node in ast.walk(tree):
        for ch in ast.iter_child_nodes(node):
            parent[ch] = node

    def lookup(node):
        """A string the script compares, searches for or looks up, rather than prints."""
        p = parent.get(node)
        while isinstance(p, (ast.Tuple, ast.List, ast.Set)):
            p = parent.get(p)
        if isinstance(p, (ast.Compare, ast.Subscript)):
            return True
        if isinstance(p, ast.Call) and isinstance(p.func, ast.Attribute) and p.func.attr in (
                "startswith", "endswith", "get", "split", "rsplit", "index", "join", "replace"):
            return True
        return False

    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            s = node.value
            if lookup(node) or re.search(r"\\(begin\{tabular|setlength|linewidth)", s) \
                    or re.match(r"^(KIT \d|Sandia (NMC|NCA|LFP) |Stage \d |P\d|T%s|theta_|--)", s):
                continue
            if (re.search(r"(^|/)(results|inputs|verification|manuscript)/|\.(csv|json|png|pdf|tex|md)\b", s)
                    or re.fullmatch(r"#[0-9a-fA-F]{6}", s) or re.fullmatch(r"[%sdf.\d\-+ ]*", s)
                    or re.fullmatch(r"[\w/|.:<>-]+", s) or s.startswith(("t/", "A/", "M1_", "M2_"))
                    or "\"\"\"" in s or "Usage:" in s):
                continue
            out.append(s)
    return norm(" | ".join(out))


def texts():
    T = {}
    for f in ("main.tex", "figures.tex", "supplement.tex"):
        p = os.path.join(HERE, f)
        if os.path.exists(p):
            T[f] = strip_tex(open(p, encoding="utf-8").read())
    p = os.path.join(HERE, "highlights.tpl")          # highlights.txt is rendered from it by make_text.py
    if os.path.exists(p):
        T["highlights.tpl"] = norm(re.sub(r"\{[A-Za-z0-9_]+\}", " ", open(p, encoding="utf-8").read()))
    for f in ("make_tables.py", "make_figures.py"):
        T[f] = script_strings(os.path.join(HERE, f))
    return T


def digits(s):
    return s.replace(",", "").replace(" ", "")


def source_text(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return None
    return norm(open(p, encoding="utf-8", errors="replace").read())


def main():
    problems = []
    vals = json.load(open(os.path.join(HERE, "numbers.json"), encoding="utf-8"))
    for k, v in vals.items():
        if v.get("raw") in (None, "None", "") or v.get("printed") in (None, ""):
            problems.append("value %s has no value read from its source (%s)" % (k, v.get("source")))
    for f in ("main.tex", "figures.tex", "supplement.tex"):
        p = os.path.join(HERE, f)
        if os.path.exists(p):
            src = re.sub(r"(?m)(?<!\\)%.*$", "", open(p, encoding="utf-8").read())
            for k in re.findall(r"\\val\{([^}]*)\}", src):
                if k not in vals:
                    problems.append("%s: \\val{%s} is not defined by trace_numbers.py" % (f, k))
    aux = os.path.join(HERE, "build", "supplement.aux")
    if os.path.exists(aux):
        a = open(aux, encoding="utf-8").read()
        for key, label in (("tabS_levers", "tab:S-levers"), ("tabS_pred", "tab:S-pred"),
                           ("tabS_product", "tab:S-product"), ("secS_test32", "sec:S-test32")):
            m = re.search(r"\\newlabel\{%s\}\{\{S(\d+)\}" % re.escape(label), a)
            if not m or m.group(1) != vals[key]["printed"]:
                problems.append("supplement: %s is S%s in the compiled supplement, but \\val{%s} prints S%s"
                                % (label, m.group(1) if m else "?", key, vals[key]["printed"]))
    else:
        problems.append("supplement: build/supplement.aux not found; compile the supplement before this check")
    rows = list(csv.DictReader(open(os.path.join(HERE, "literals.csv"), encoding="utf-8")))
    T = texts()
    used = set()
    for f, t in T.items():
        spans = []
        for i, r in enumerate(rows):
            if r["file"] != f:
                continue
            c = norm(r["context"])
            for m in re.finditer(re.escape(c), t):
                spans.append((m.start(), m.end(), i))
        for m in NUM.finditer(t):
            n = m.group(0).rstrip(",")
            a, b = m.start(), m.start() + len(n)
            hit = [i for (s, e, i) in spans if s <= a and b <= e and digits(n) in [digits(x) for x in
                                                                            rows[i]["numeral"].split(";")]]
            if hit:
                used.update(hit)
            else:
                problems.append("%s: %s untraced in \"...%s...\"" % (f, n, t[max(0, a - 50):b + 40]))
    src_cache = {}
    for i, r in enumerate(rows):
        where = "literals.csv row %d (%s, %s)" % (i + 2, r["file"], r["numeral"])
        for x in r["numeral"].split(";"):
            if digits(x) not in digits(norm(r["context"])):
                problems.append(where + ": the context does not hold %s" % x)
            if digits(x) not in digits(norm(r["evidence"])):
                problems.append(where + ": the evidence does not hold %s" % x)
        st = src_cache.setdefault(r["source"], source_text(r["source"]))
        if st is None:
            problems.append(where + ": source file %s not found" % r["source"])
        elif norm(r["evidence"]).lower() not in st.lower():
            problems.append(where + ": evidence not found in %s" % r["source"])
        if i not in used and r["file"] in T:
            problems.append(where + ": row covers no number in its file")
    with open(os.path.join(HERE, "numbers_check.log"), "w", encoding="utf-8") as h:
        for p in problems:
            h.write(p + "\n")
    print("%d untraceable or broken; %d literal rows; %d values" % (len(problems), len(rows), len(vals)))
    for p in problems[:400]:
        print(p)


if __name__ == "__main__":
    main()
