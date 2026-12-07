#!/usr/bin/env python3
"""Stage 7, V3 (DECISIONS.md D108): the +25 pack by hand from its printed capacities.

Prints the 17 capacities of the two cells of P32.5/+25.0 as `closs01C` holds them, then works through D102 in plain
Python floats, one step per line: each cell's loss at every check, the common level c from the twelve final losses
(printed too), both crossings (k* and f), L, d = ln(L_w / L_c) and s_p = -d / 25, and compares each with
results/stage7_partA.json. Nothing of src/stage7 is imported; the file's SHA-256 is checked against the manifest.
Writes verification/stage7/v3_hand.md and verification/stage7/v3.json.

Usage: python3 -I verification/stage7/v3_hand.py <folder holding Cell_Capacity_Loss_Data.mat>
"""
import csv
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PACK = "P32.5/+25.0"


def main(data_dir):
    import scipy.io as sio
    f = os.path.join(data_dir, "Cell_Capacity_Loss_Data.mat")
    sha = hashlib.sha256(open(f, "rb").read()).hexdigest()
    man = open(os.path.join(ROOT, "inputs", "naylor2024", "MANIFEST.md")).read()
    if sha not in man:
        raise SystemExit(f"the capacity file's SHA-256 {sha} is not in the manifest")
    rows = list(csv.DictReader(open(os.path.join(ROOT, "inputs", "naylor2024", "a0", "setpoints.csv"))))
    cap = sio.loadmat(f, simplify_cells=True)["output_data_cell"]
    out = []
    pr = out.append
    pr(f"# V3: the +25 pack by hand ({PACK})\n")
    pr(f"File: Cell_Capacity_Loss_Data.mat, SHA-256 {sha} (as the manifest). Column 2 of `closs01C` is position B1, "
       "column 3 is B2; the values are negative, so the capacity Q is their negative (D102 (1)).\n")
    # the twelve final losses, for c
    finals = []
    for r in rows:
        col = 1 if r["position"] == "B1" else 2
        v = [float(x) for x in cap[r["pack_folder"]]["closs01C"][:, col]]
        Q = [-x for x in v]
        finals.append((r["cell"], r["pack"], r["position"], 1.0 - Q[16] / Q[0]))
    pr("The twelve final losses l(i, 16) = 1 - Q(16) / Q(0):\n")
    pr("| Cell | Pack | Position | l(i, 16) |\n|---|---|---|---|")
    for c_, p_, pos, l16 in finals:
        pr(f"| {c_} | {p_} | {pos} | {l16:.6f} |")
    m_cell, m = min(((x[0], x[3]) for x in finals), key=lambda t: t[1])
    c = math.floor(100.0 * m + 1e-9) / 100.0
    pr(f"\nThe smallest is {m:.6f} ({m_cell}), so c = floor(100 x {m:.6f} + 1e-9) / 100 = {c:.2f}.\n")
    pack = [r for r in rows if r["pack"] == PACK]
    folder = pack[0]["pack_folder"]
    cells = {}
    for r in pack:
        col = 1 if r["position"] == "B1" else 2
        cells[r["position"]] = {"cell": r["cell"], "T": float(r["set_point_C"]), "col": col,
                                "raw": [float(x) for x in cap[folder]["closs01C"][:, col]]}
    pr(f"The pack's folder is {folder}. Its printed capacities (`closs01C`, Ah) and the losses:\n")
    pr(f"| Check k | Cycle | B1 {cells['B1']['cell']} ({cells['B1']['T']:g} C) closs01C | Q | l | "
       f"B2 {cells['B2']['cell']} ({cells['B2']['T']:g} C) closs01C | Q | l |\n|---|---|---|---|---|---|---|---|")
    for pos in ("B1", "B2"):
        x = cells[pos]
        x["Q"] = [-v for v in x["raw"]]
        x["l"] = [1.0 - q / x["Q"][0] for q in x["Q"]]
    for k in range(17):
        b1, b2 = cells["B1"], cells["B2"]
        pr(f"| {k} | {125 * k} | {b1['raw'][k]!r} | {b1['Q'][k]:.6f} | {b1['l'][k]:.6f} | {b2['raw'][k]!r} | "
           f"{b2['Q'][k]:.6f} | {b2['l'][k]:.6f} |")
    pr("")
    for pos in ("B1", "B2"):
        x = cells[pos]
        k = next(k for k in range(1, 17) if x["l"][k] >= c)
        f_ = (c - x["l"][k - 1]) / (x["l"][k] - x["l"][k - 1])
        L = 125.0 * (k - 1 + f_)
        x.update({"kstar": k, "f": f_, "L": L})
        pr(f"{pos} ({x['cell']}): the first check with l >= {c:.2f} is k* = {k} (l = {x['l'][k]:.6f}; at k = {k - 1}, "
           f"l = {x['l'][k - 1]:.6f}). f = ({c:.2f} - {x['l'][k - 1]:.6f}) / ({x['l'][k]:.6f} - {x['l'][k - 1]:.6f}) "
           f"= {f_:.6f}. L = 125 x ({k - 1} + {f_:.6f}) = {L:.4f} cycles.\n")
    w, cl_ = (cells["B2"], cells["B1"]) if cells["B2"]["T"] > cells["B1"]["T"] else (cells["B1"], cells["B2"])
    dT = w["T"] - cl_["T"]
    d = math.log(w["L"] / cl_["L"])
    s_p = -100.0 * d / dT
    pr(f"The warm cell is {w['cell']} ({w['T']:g} C), the cool {cl_['cell']} ({cl_['T']:g} C), dT = {dT:g} K. "
       f"d = ln({w['L']:.4f} / {cl_['L']:.4f}) = {d:.6f}; s_p = -100 d / {dT:g} = {s_p:.4f} % per K.\n")
    A = json.load(open(os.path.join(ROOT, "results", "stage7_partA.json")))
    byc = {x["cell"]: x for x in A["cells"]}
    cmp = {"c": (c, A["c"])}
    for x in (w, cl_):
        a = byc[x["cell"]]
        cmp[f"kstar {x['cell']}"] = (x["kstar"], a["kstar"])
        cmp[f"f {x['cell']}"] = (x["f"], a["f"])
        cmp[f"L {x['cell']}"] = (x["L"], a["L_cycles"])
    cmp["d"] = (d, A["registered"]["point"][f"d|{PACK}"])
    cmp["s_p"] = (s_p, A["registered"]["point"][f"s_p|{PACK}"])
    rel = {k: (abs(a - b) / abs(b) if b else abs(a - b)) for k, (a, b) in cmp.items()}
    ok = all(r <= 1e-12 for r in rel.values())
    pr("| Quantity | By hand | Part A | Relative difference |\n|---|---|---|---|")
    for k, (a, b) in cmp.items():
        pr(f"| {k} | {a!r} | {b!r} | {rel[k]:.1e} |")
    pr(f"\nV3 {'passes' if ok else 'fails'}: every quantity agrees to 1e-12 relative or better.")
    open(os.path.join(HERE, "v3_hand.md"), "w").write("\n".join(out) + "\n")
    json.dump({"pack": PACK, "file_sha256": sha, "c": c, "m": m, "m_cell": m_cell,
               "cells": {x["cell"]: {"position": p, "T": x["T"], "closs01C": x["raw"], "kstar": x["kstar"], "f": x["f"],
                                     "L": x["L"]} for p, x in cells.items()},
               "d": d, "s_p": s_p, "compare": {k: {"hand": a, "partA": b, "rel": rel[k]} for k, (a, b) in cmp.items()},
               "pass": ok}, open(os.path.join(HERE, "v3.json"), "w"), indent=1)
    print("\n".join(out[-len(cmp) - 3:]))
    return ok


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
