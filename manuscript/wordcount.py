#!/usr/bin/env python3
"""Brief 39: words of the abstract, of each section of the main text and of the main text as a whole.

The main text is everything between %BEGIN-MAIN and %END-MAIN of main.tex (Introduction to Conclusions; not the
title, abstract, highlights, declarations, captions, tables or references). Each \\val{key} is replaced by its printed
value from numbers.json, each \\cite, \\ref and \\label is removed, maths counts as one word per $...$ group, and a word
is a run of characters between spaces that holds a letter or digit; beside it, the abstract and the main text are\ncounted by white space as a word processor counts them, each per cent sign a word. Writes manuscript/wordcount.json.

Usage: python3 -I manuscript/wordcount.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def clean(t, vals):
    t = re.sub(r"(?m)(?<!\\)%.*$", "", t)
    t = re.sub(r"\\val\{([^}]*)\}", lambda m: vals[m.group(1)]["printed"].replace("$-$", "-"), t)
    t = re.sub(r"~?\\(cite|ref|label)\{[^}]*\}", "", t)
    t = re.sub(r"\$[^$]*\$", " M ", t)
    t = re.sub(r"\\(section|subsection|paragraph|emph|textit|url)\*?\{([^}]*)\}", r" \2 ", t)
    t = re.sub(r"\\(textdegree|,|;|!|quad|qquad|ldots)", " ", t)
    t = re.sub(r"\\[A-Za-z]+\*?", " ", t)
    t = re.sub(r"[{}~]", " ", t)
    t = re.sub(r"\(\s*\)|\(\s*;\s*\)", " ", t)
    return [w for w in t.split() if re.search(r"[A-Za-z0-9]", w)]


def clean_ws(t, vals):
    """Every run of characters between white space, as a word processor counts: "2.89 %" is two words."""
    return clean(t.replace("\\%", " PCT "), vals)


def main():
    vals = json.load(open(os.path.join(HERE, "numbers.json"), encoding="utf-8"))
    s = open(os.path.join(HERE, "main.tex"), encoding="utf-8").read()
    ab = s.split("%BEGIN-ABSTRACT", 1)[1].split("%END-ABSTRACT", 1)[0]
    main = s.split("%BEGIN-MAIN", 1)[1].split("%END-MAIN", 1)[0]
    secs = re.split(r"\\section\{([^}]*)\}", main)
    out = {"abstract": len(clean(ab, vals)), "abstract_white_space": len(clean_ws(ab, vals)), "sections": {}}
    for i in range(1, len(secs), 2):
        out["sections"][secs[i]] = len(clean(secs[i] + " " + secs[i + 1], vals))
    out["main_text"] = sum(out["sections"].values())
    out["main_text_white_space"] = len(clean_ws(main, vals))
    out["intro_last_paragraph"] = len(clean(s.split("%BEGIN-INTRO-LAST", 1)[1].split("%END-INTRO-LAST", 1)[0], vals))
    out["title"] = len(vals["title"]["printed"].split())
    out["limits"] = {"abstract": 200, "main_text": 7500, "title": 20}
    json.dump(out, open(os.path.join(HERE, "wordcount.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
