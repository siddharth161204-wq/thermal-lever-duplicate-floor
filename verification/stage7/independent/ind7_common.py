"""Independent checker of Stage 7: constants, paths, generators and the archived inputs.

Written from DECISIONS.md D99 to D110, predictions_stage7.md and the brief alone; nothing of the main
analysis of Stage 7 (src/stage7/ beyond the A0 reader and power script) is read or imported.
"""
import csv
import hashlib
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))   # verification/stage7/independent -> repo root

# ------------------------------------------------------------------------------------------------ generators
# This checker's own seeds (not the main analysis's [20261207, k]). Every stream is
# numpy.random.Generator(numpy.random.SFC64(numpy.random.SeedSequence([SEED_BASE, group, *extra]))).
SEED_BASE = 5190731
GROUPS = {
    "boot_reg_chi2": 11, "boot_reg_geslin": 12, "boot_reg_kit": 13,
    "boot_rate_chi2": 21, "boot_rate_geslin": 22, "boot_rate_kit": 23,
    "boot_nofirst_chi2": 31, "boot_nofirst_geslin": 32, "boot_nofirst_kit": 33,
    "boot_lambda_chi2": 41, "boot_lambda_geslin": 42, "boot_lambda_kit": 43,
    "v5_sim": 51,            # V5: extra = (floor index, replicate)
    "c2_noise": 61,          # Part C (2): extra = (noise model index, lever index, arrangement index)
    "c3_noise": 71,          # Part C (3): extra = (noise model index, lever index)
    "v7": 81,                # Part C, V7: extra = (band median index, worker index)
}
GENERATOR = "numpy.random.Generator(numpy.random.SFC64(numpy.random.SeedSequence(entropy)))"


def rng(group, *extra):
    return np.random.Generator(np.random.SFC64(np.random.SeedSequence([SEED_BASE, GROUPS[group], *extra])))


def seed_record(group, *extra):
    """The entropy of one stream; the generator is GENERATOR, recorded once at the top of the output."""
    return [SEED_BASE, GROUPS[group], *extra]


# ------------------------------------------------------------------------------------------------ the dataset
CHECKS = 17                     # k = 0 .. 16 (D101 (2))
CYC_PER_CHECK = 125
N_CYCLES = 2000

# D101 (1) and inputs/naylor2024/a0/setpoints.csv: folder, paper name, short id, B1 and B2 set points, cells, role
PACKS = [
    {"folder": "Pack_1_06_20", "name": "P20.0/0.0", "id": "P20", "T": (20.0, 20.0), "cells": ("B1106", "B1120"), "kind": "uniform"},
    {"folder": "Pack_2_08_19", "name": "P45.0/0.0", "id": "P45", "T": (45.0, 45.0), "cells": ("B1108", "B1119"), "kind": "uniform"},
    {"folder": "Pack_3_09_03", "name": "P32.5/+25.0", "id": "Pp25", "T": (20.0, 45.0), "cells": ("B1109", "B1103"), "kind": "held", "warm": "B2"},
    {"folder": "Pack_4_04_17", "name": "P32.5/0.0", "id": "P32p5", "T": (32.5, 32.5), "cells": ("B1104", "B1117"), "kind": "uniform"},
    {"folder": "Pack_5_05_11", "name": "P32.5/-25.0", "id": "Pm25", "T": (45.0, 20.0), "cells": ("B1105", "B1111"), "kind": "held", "warm": "B1"},
    {"folder": "Pack_6_07_02", "name": "P32.5/-12.5", "id": "Pm12p5", "T": (38.8, 26.3), "cells": ("B1107", "B1102"), "kind": "held", "warm": "B1"},
]
PACK_BY_ID = {p["id"]: p for p in PACKS}
UNIFORM_IDS = ("P20", "P32p5", "P45")             # 20, 32.5 and 45 C
HELD_IDS = ("Pp25", "Pm25", "Pm12p5")              # dT 25, 25 and 12.5 K


def cell_index(pack_id, pos):
    """Cells are ordered pack 1 B1, pack 1 B2, ..., pack 6 B2 (the order of setpoints.csv)."""
    i = [p["id"] for p in PACKS].index(pack_id)
    return 2 * i + (0 if pos == "B1" else 1)


CELL_NAMES = [c for p in PACKS for c in p["cells"]]
CELL_T = np.array([t for p in PACKS for t in p["T"]], dtype=float)


def held_roles(pack_id):
    """(warm index, cool index, T_warm, T_cool) of a held-apart pack."""
    p = PACK_BY_ID[pack_id]
    wpos = p["warm"]
    cpos = "B2" if wpos == "B1" else "B1"
    w, c = cell_index(pack_id, wpos), cell_index(pack_id, cpos)
    return w, c, float(CELL_T[w]), float(CELL_T[c])


# The three files the analysis reads and their manifest entries (inputs/naylor2024/MANIFEST.md)
DATA_FILES = {
    "Cell_Capacity_Loss_Data.mat": (5092, "6189fe6bc78b43e5f284960ca24037b2a8af7845cc5809c576b9d8fdaa65dc21"),
    "Ah_Throughput.mat": (1500997, "0063deeb224c52ebfd298c08939087ff07bf56e9a354d0c18a43e8ad6222ed09"),
    "Ah_Break.mat": (2598, "ff3c20e258179a71e16e7e2b6dadfcec8779d40d7a7afd9de3dfff839b04bf4d"),
}
# rows of throughput_dch_cumsum per pack (inputs/naylor2024/a0/structure.json)
DCH_ROWS = {"Pack_1_06_20": 1999, "Pack_2_08_19": 1992, "Pack_3_09_03": 2000,
            "Pack_4_04_17": 1996, "Pack_5_05_11": 2000, "Pack_6_07_02": 1999}


def path(rel):
    return os.path.join(ROOT, rel)


def sha256_file(fn):
    h = hashlib.sha256()
    with open(fn, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_setpoints_csv():
    """The hard-coded table above against inputs/naylor2024/a0/setpoints.csv; stops on any difference."""
    rows = list(csv.DictReader(open(path("inputs/naylor2024/a0/setpoints.csv"))))
    if len(rows) != 12:
        raise SystemExit("setpoints.csv: twelve rows expected")
    for r in rows:
        p = [q for q in PACKS if q["folder"] == r["pack_folder"]]
        if len(p) != 1 or p[0]["name"] != r["pack"]:
            raise SystemExit("setpoints.csv: pack differs: " + str(r))
        p = p[0]
        j = 0 if r["position"] == "B1" else 1
        if p["cells"][j] != r["cell"] or p["T"][j] != float(r["set_point_C"]) or p["T"][j] != float(r["set_point_code_C"]):
            raise SystemExit("setpoints.csv: cell or set point differs: " + str(r))
        role = r["role"]
        if p["kind"] == "uniform":
            ok = role == "uniform"
        else:
            ok = role == ("warm" if r["position"] == p["warm"] else "cool")
        if not ok:
            raise SystemExit("setpoints.csv: role differs: " + str(r))
    return True


def check_manifest_md():
    """The three manifest entries above against inputs/naylor2024/MANIFEST.md (the member table)."""
    txt = open(path("inputs/naylor2024/MANIFEST.md")).read()
    for name, (size, sha) in DATA_FILES.items():
        line = [l for l in txt.splitlines() if l.startswith("| Data/" + name + " |")]
        if len(line) != 1:
            raise SystemExit("MANIFEST.md: no single line for " + name)
        cols = [c.strip() for c in line[0].strip("|").split("|")]
        if int(cols[1].replace(",", "")) != size or cols[2] != sha:
            raise SystemExit("MANIFEST.md: entry differs for " + name)
    return True


# ------------------------------------------------------------------------------------------------ archived inputs
def read_floors():
    """The duplicate floors (D56 (5)): Geslin from inputs/floor.json, KIT from results/stage2_lever.json (floor)."""
    g = json.load(open(path("inputs/floor.json")))
    k = json.load(open(path("results/stage2_lever.json")))["floor"]
    out = {"Geslin": {"mean": float(g["mean"]), "p95": float(g["p95"]), "median": float(g["median"]), "pairs": int(g["n_pairs"]),
                      "file": "inputs/floor.json"},
           "KIT": {"mean": float(k["mean"]), "p95": float(k["p95"]), "median": float(k["median"]), "pairs": int(k["pairs"]),
                   "file": "results/stage2_lever.json (floor)"}}
    want = {"Geslin": (2.9910, 8.7176), "KIT": (7.3323, 20.4751)}
    for n, (m, q) in want.items():
        if round(100 * out[n]["mean"], 4) != m or round(100 * out[n]["p95"], 4) != q:
            raise SystemExit("floor differs from D56 (5): " + n)
    return out


def read_stage2_levers():
    j = json.load(open(path("results/stage2_lever.json")))
    out = []
    for key, secant, band in (("lever_25_40", "25 to 40 C", "warm"), ("lever_10_25", "10 to 25 C", "cold")):
        for r in j[key]:
            if not r["determinable"]:
                raise SystemExit("a KIT lever is not determinable")
            out.append({"source": "Stage 2 (KIT)", "label": f"KIT {r['protocol']} {secant}", "protocol": r["protocol"],
                        "secant": secant, "stage4_band": band,
                        "cell": "LG INR18650HG2 (NMC), KIT dataset of Luh and Blank",
                        "conditions": f"{r['protocol']} window and charge/discharge rates, secant {secant} (chamber set points)",
                        "s": float(r["s_per_K"]), "ci95": [float(r["ci95"][0]), float(r["ci95"][1])],
                        "file": "results/stage2_lever.json", "key": key})
    if len(out) != 24:
        raise SystemExit("24 KIT levers expected")
    return out


def read_stage3_levers():
    out = []
    names = {"NMC": "LG 18650HG2 (NMC)", "NCA": "Panasonic NCR18650B (NCA)", "LFP": "A123 APR18650M1A (LFP)"}
    for r in csv.DictReader(open(path("results/stage3_lever.csv"))):
        if r["series"] != "registered 1C" or r["determinable"] != "True":
            continue
        out.append({"source": "Stage 3 (Sandia)", "label": f"Sandia {r['chemistry']} {r['secant']} (registered 1C)",
                    "protocol": "0-100 % 0.5C charge, 1C discharge", "secant": r["secant"],
                    "cell": names[r["chemistry"]] + ", Sandia dataset of Preger et al. 2020",
                    "conditions": f"0 to 100 %, 0.5C charge, 1C discharge, secant {r['secant']} (ambient set points), threshold {r['soh_threshold']}",
                    "s": float(r["s_per_K"]), "ci95": [float(r["ci95_lo"]), float(r["ci95_hi"])],
                    "file": "results/stage3_lever.csv", "key": "series registered 1C"})
    if len(out) != 5:
        raise SystemExit("five determinable Sandia registered-1C levers expected")
    return out


def read_stage6_levers():
    j = json.load(open(path("results/stage6_paper_numbers.json")))["registered"]
    out = []
    for scope in ("pooled", "Severson", "Attia"):
        for key, what in (("s_w_pct_per_K", "within-set lever s_w"), ("s_b_pct_per_K", "between-policy lever s_b")):
            v = j[scope][key]
            out.append({"source": "Stage 6 (fast charging)", "label": f"Stage 6 {what}, {scope}", "scope": scope,
                        "cell": "A123 APR18650M1A (LFP), fast-charging datasets",
                        "conditions": "fast-charging policies in a 30 C chamber, logged can temperatures",
                        "s": float(v["value"]) / 100.0, "ci95": [float(v["ci95"][0]) / 100.0, float(v["ci95"][1]) / 100.0],
                        "file": "results/stage6_paper_numbers.json", "key": f"registered.{scope}.{key}"})
    return out


def band_medians(stage2):
    """D57 through s5_inputs.medians: warm KIT 0-100 0.33/0.33C (25 to 40 C), cold KIT 0-100 1.67/1.00C (10 to 25 C)."""
    w = [l for l in stage2 if l["protocol"] == "0-100 0.33/0.33C" and l["secant"] == "25 to 40 C"][0]
    c = [l for l in stage2 if l["protocol"] == "0-100 1.67/1.00C" and l["secant"] == "10 to 25 C"][0]
    if round(100 * w["s"], 4) != 1.3029 or round(100 * c["s"], 4) != -3.5800:
        raise SystemExit("band medians differ from D57")
    return {"warm": w, "cold": c}


def stage4_warm_band(stage2):
    """Stage 4's warm band (D57): the twelve KIT 25 to 40 C levers and Sandia NMC 25 to 35 C (registered 1C)."""
    warm = [l["s"] for l in stage2 if l["secant"] == "25 to 40 C"]
    snmc = [r for r in csv.DictReader(open(path("results/stage3_lever.csv")))
            if r["series"] == "registered 1C" and r["chemistry"] == "NMC" and r["secant"] == "25 to 35 C"][0]
    warm.append(float(snmc["s_per_K"]))
    lo, hi = min(warm), max(warm)
    if round(100 * lo, 4) != -3.4548 or round(100 * hi, 4) != 1.9097:
        raise SystemExit("Stage 4 warm band range differs from D109")
    return {"min": lo, "max": hi, "levers": len(warm)}


def r25():
    j = json.load(open(path("results/stage4_resistance.json")))
    r = float(j["R_used_ohm"]["25"])
    if r != 0.02664699559562891:
        raise SystemExit("R(25 C) differs from D106")
    return r


def stage4_resolved_row():
    rows = json.load(open(path("results/stage4_resolved_cell.json")))["rows"]
    r = [x for x in rows if x["ambient_C"] == 35.0 and x["crate"] == 1.0 and x["h"] == 10.0]
    if len(r) != 1:
        raise SystemExit("Stage 4 resolved-cell row 35 C, 1C, h = 10 not found")
    return r[0]


def flatten(d, prefix=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict):
                out.update(flatten(v, key))
            else:
                out[key] = v
    return out


def jsonable(x):
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, (np.floating,)):
        x = float(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, np.ndarray):
        return [jsonable(v) for v in x.tolist()]
    if isinstance(x, float) and not math.isfinite(x):
        return None if math.isnan(x) else ("inf" if x > 0 else "-inf")
    return x
