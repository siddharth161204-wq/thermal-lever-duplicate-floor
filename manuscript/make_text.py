#!/usr/bin/env python3
"""Brief 39: renders highlights.txt from highlights.tpl, each {key} replaced by its printed value from numbers.json
(trace_numbers.py), and checks the journal limits: three to five highlights of at most 85 characters each.

Usage: python3 -I manuscript/make_text.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    vals = json.load(open(os.path.join(HERE, "numbers.json"), encoding="utf-8"))
    tpl = [l for l in open(os.path.join(HERE, "highlights.tpl"), encoding="utf-8").read().splitlines() if l.strip()]
    out = [re.sub(r"\{([A-Za-z0-9_]+)\}", lambda m: vals[m.group(1)]["printed"].replace("$-$", "\u2212"), l)
           for l in tpl]
    bad = [(len(l), l) for l in out if len(l) > 85]
    if not 3 <= len(out) <= 5 or bad:
        raise SystemExit("highlights out of limits: %d highlights; too long: %s" % (len(out), bad))
    open(os.path.join(HERE, "highlights.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    for l in out:
        print(len(l), l)


if __name__ == "__main__":
    main()
