"""Stage 8, Part A0: the cells' names as the processed files state them, against the data article's Table 5.

Usage:  python3 src/stage8/a0_cellnames_check.py CELLS_NAME.csv [OUT.json]

CELLS_NAME.csv is the output of a0_cellnames.py (label, position_1 to position_4); its size and SHA-256 are written
beside the comparison, so that the result names the file it was made from. The table is the repository's
transcription, inputs/piombo2024/table5_test_matrix.csv. A file is matched to its row by module, chemistry,
ageing label, interconnection resistance and ambient, read from its name. The rule on test 32 (DECISIONS, D117):
if the test's own file names Y1 in position 4, the test is read as aged (26 unaged and 28 aged tests); if the
file names another cell there, or does not name its cells, it keeps its label, unaged (27 and 27).
"""
import csv
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE5 = os.path.join(HERE, "..", "..", "inputs", "piombo2024", "table5_test_matrix.csv")
NAME = re.compile(r"^M([12])_(NMC|NCA|Mixed)_(Aged|Unaged)_R([013])_T(10|25|40)$")
CHEM = {"NMC": "NMC", "NCA": "NCA", "MIXED": "Mixed", "NMC-NCA": "Mixed", "NCA-NMC": "Mixed", "NMC/NCA": "Mixed", "NCA/NMC": "Mixed"}
AGED_CELLS = ("Y1", "GS3")


def key_of_row(r):
    return (int(r["module_no"]), CHEM.get(r["chemistry"].upper(), r["chemistry"]), r["ageing"].capitalize(),
            int(float(r["r_int_mohm"])), int(float(r["temp_c"])))


def compare(names_csv, table_csv=TABLE5):
    files = {}
    for x in csv.DictReader(open(names_csv, newline="", encoding="utf-8")):
        m = NAME.match(x["label"])
        if not m:
            raise SystemExit("STOP: a label that is not a module test's name: %r" % x["label"])
        k = (int(m.group(1)), m.group(2), m.group(3), int(m.group(4)), int(m.group(5)))
        if k in files:
            raise SystemExit("STOP: two files for one combination of factors: %r" % (k,))
        files[k] = (x["label"], [x["position_%d" % i] for i in (1, 2, 3, 4)])
    rows = list(csv.DictReader(l for l in open(table_csv, newline="", encoding="utf-8") if not l.startswith("#")))
    raw = open(names_csv, "rb").read()
    res = {"names_file": {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
           "tests_in_table": len(rows), "files_with_names": len(files), "agree": 0, "disagree": [], "no_file_for_test": [],
           "aged_cells_by_position_in_files": {}, "test_32": None}
    seen = set()
    for r in rows:
        k, n = key_of_row(r), int(r["test_no"])
        table = [r["pos%d" % i] for i in (1, 2, 3, 4)]
        if k not in files:
            res["no_file_for_test"].append(n)
        else:
            seen.add(k)
            label, got = files[k]
            if got == table:
                res["agree"] += 1
            else:
                res["disagree"].append({"test_no": n, "label": label, "file": got, "table": table,
                                        "positions_that_differ": [i + 1 for i in range(4) if got[i] != table[i]]})
            for i, c in enumerate(got):
                if c in AGED_CELLS:
                    d = res["aged_cells_by_position_in_files"].setdefault(c, {})
                    d[str(i + 1)] = d.get(str(i + 1), 0) + 1
        if n == 32:
            got = files.get(k, (None, None))[1]
            aged = bool(got) and got[3] == "Y1"
            res["test_32"] = {"label_in_table": r["ageing"], "cells_in_table": table, "file_names_its_cells": bool(got),
                              "cells_in_file": got, "position_4": got[3] if got else None,
                              "registered_reading": "aged" if aged else "unaged",
                              "factorial": "26 unaged and 28 aged" if aged else "27 unaged and 27 aged"}
    res["files_with_no_row"] = sorted(files[k][0] for k in files if k not in seen)
    return res


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: python3 a0_cellnames_check.py CELLS_NAME.csv [OUT.json]")
    out = compare(sys.argv[1])
    if len(sys.argv) == 3:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))
