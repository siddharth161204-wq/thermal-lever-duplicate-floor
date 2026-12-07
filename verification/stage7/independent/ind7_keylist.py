#!/usr/bin/env python3
"""The key list of an ind7.py output: every leaf key, with repeated names collapsed into patterns.

Usage: python3 -I verification/stage7/independent/ind7_keylist.py OUT.json

Prints one pattern per line, in the order of the output, and their number on standard error. A name in angle
brackets stands for each of a set: <cell> the twelve cells (B1102 to B1120), <pack> the six pack ids under V1,
<held pack> Pp25, Pm25 and Pm12p5, <uniform pack> P20, P32p5 and P45, <form> reg, rate, nofirst and lambda,
<bootstrap> bootstrap_chi2, bootstrap_fixed_geslin and bootstrap_fixed_kit, <file> the three .mat files, <heat>
the three heats of Part B, <arrangement> the three offset arrangements of Part C, <lever> the 40 labels of the band,
<noise> Geslin, KIT, normal_Geslin and normal_KIT (Part C) or Geslin, KIT and uniform_pairs_<form> (Part A's power),
<floor> Geslin and KIT, <warm|cold> the two band medians, <group> the seed groups. [i] is an entry of a list of
records. A key that holds a list of numbers or strings is a leaf. This file reads the output only; it is not part
of the computation.
"""
import json
import sys

FIXED = [
    ({"Pp25", "Pm25", "Pm12p5"}, "<held pack>"),
    ({"P20", "P32p5", "P45"}, "<uniform pack>"),
    ({"bootstrap_chi2", "bootstrap_fixed_geslin", "bootstrap_fixed_kit"}, "<bootstrap>"),
    ({"Cell_Capacity_Loss_Data.mat", "Ah_Throughput.mat", "Ah_Break.mat"}, "<file>"),
    ({"registered_1C_5Ah", "beside_1C_4.85Ah", "beside_C3_charge_5Ah"}, "<heat>"),
    ({"h_5", "h_10", "h_25"}, "h_<5|10|25>"),
    ({"dT_12.5", "dT_25"}, "dT_<12.5|25>"),
    ({"registered_equally_spaced", "bracket_two_at_each_end", "bracket_one_at_each_end_two_at_the_mean"},
     "<arrangement>"),
]
NOISES = {"Geslin", "KIT", "normal_Geslin", "normal_KIT"}


def patterns(d):
    cells = set(d.get("partA", {}).get("cells", {}).keys())
    labels = {b["label"] for b in d.get("partC", {}).get("band", [])}

    def sub(path, k):
        if path == "partA.forms" and k in ("reg", "rate", "nofirst", "lambda"):
            return "<form>"
        if path == "partA.V1.packs":
            return "<pack>"
        if path in ("partC.noise_models", "partC.gaps", "partC.pairs_needed") and k in NOISES:
            return "<noise>"
        if path == "partA.power" and (k in ("Geslin", "KIT") or k.startswith("uniform_pairs_")):
            return "<noise>"
        if path == "partC.V7_share_beside":
            return "<noise>.<arrangement>"
        if path in ("partC.V7_power", "partC.band_median_labels", "inputs.band_medians",
                    "scorecard.P7.band_medians") and k in ("warm", "cold"):
            return "<warm|cold>"
        if path == "inputs.floors" and k in ("Geslin", "KIT"):
            return "<floor>"
        if path == "seeds.groups":
            return "<group>"
        if k in cells:
            return "<cell>"
        if k in labels:
            return "<lever>"
        for s, rep in FIXED:
            if k in s:
                return rep
        return k

    out = []
    seen = set()

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                kk = sub(path, k)
                walk(v, f"{path}.{kk}" if path else kk)
        elif isinstance(x, list) and x and all(isinstance(v, dict) for v in x):
            for v in x:
                walk(v, path + "[i]")
        elif path not in seen:
            seen.add(path)
            out.append(path)

    walk(d, "")
    return out


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    with open(sys.argv[1]) as f:
        pats = patterns(json.load(f))
    for p in pats:
        print(p)
    print(f"{len(pats)} patterns", file=sys.stderr)


if __name__ == "__main__":
    main()
