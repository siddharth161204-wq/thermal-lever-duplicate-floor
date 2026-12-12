#!/usr/bin/env python3
"""Stage 8, Part A0, item 3: from each module test's processed file, the columns Part A0 may open, and no other.

The processed files are the registered source of a module test's columns (DECISIONS, D124). Reads each processed
.mat of a module test straight from the archive, in memory. Standard library only; meant to run where the archive
is:  python -I a0_processed.py ARCHIVE.zip OUT_DIR [LABEL ...]

A processed file holds its table `Data` as an object whose content lies in the file's subsystem: a FileWrapper__
cell in which the table's columns are one cell of arrays and its variable names another cell, five places further
on (the structure listing, D124). This reader walks the subsystem with the listing's parser, which steps over
every numeric payload and keeps only where each lies; finds the one table with a variable Test_Times; and unpacks
the columns whose names are wanted (a0_read.py's WANT: the test time, the step time, the step and cycle indices,
the module's voltage and total current, and the ambient thermocouple) and no other. The four cells' temperatures
and currents are named in a0_read.py's FORBID; their payloads are never unpacked. A table laid out otherwise than
the listing found stops the run; so does a MAT-file of version 7.3.

Writes what a0_read.py writes, from the processed files: tests.json, steps.csv, tests.csv and
series/<test>.csv.gz. The series are part of the dataset and are not committed.
"""
import os
import re
import struct
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a0_cellnames as CN           # noqa: E402  (the subsystem's records)
import a0_read as RD                # noqa: E402  (the wanted and forbidden names, the steps and the outputs)

WANTED = CN.WANTED
KEY = "Test_Times"
AFTER = 5                           # the names' cell lies five places after the columns' cell
FMT = dict(CN.FMT, miSINGLE="f", miDOUBLE="d")
LAST = re.compile(r"^(.*)\{(\d+)\}$")


def find_table(recs, label):
    """(the variable names, the records of the columns) of the one table that has a variable Test_Times."""
    by = {}
    for r in recs:
        by.setdefault(r["path"], r)
    found = []
    for r in recs:
        if r["class"] != "cell" or len(r["dims"]) != 2 or r["dims"][0] != 1 or r["dims"][1] < 1:
            continue
        kids = [by.get("%s{%d}" % (r["path"], i + 1)) for i in range(r["dims"][1])]
        if all(k is not None and k["class"] == "char" and "text" in k for k in kids):
            names = [k["text"] for k in kids]
            if KEY in names:
                found.append((r, names))
    if len(found) != 1:
        raise RD.Stop("%s: %d tables with a variable %s, one expected" % (label, len(found), KEY))
    r, names = found[0]
    m = LAST.match(r["path"])
    if not m or int(m.group(2)) <= AFTER:
        raise RD.Stop("%s: the table's names are not where the listing found them (%s)" % (label, r["path"]))
    d = by.get("%s{%d}" % (m.group(1), int(m.group(2)) - AFTER))
    if d is None or d["class"] != "cell" or d["dims"] != [1, len(names)]:
        raise RD.Stop("%s: no cell of %d columns %d places before the table's names" % (label, len(names), AFTER))
    cols = [by.get("%s{%d}" % (d["path"], i + 1)) for i in range(len(names))]
    if any(c is None or len(c["dims"]) != 2 or c["dims"][1] != 1 for c in cols) or len({c["dims"][0] for c in cols}) != 1:
        raise RD.Stop("%s: the table's columns are not arrays of one length" % label)
    return names, cols


def read_file(data, label):
    if data[:10] == b"MATLAB 7.3":
        raise RD.Stop("%s: a MAT-file of version 7.3, not parsed" % label)
    got, recs = CN.subsystem_records(data)
    if got is None:
        raise RD.Stop("%s: no subsystem found" % label)
    pay, e = got
    names, cols = find_table(recs, label)
    r = RD.roles(names)
    missing = [w[0] for w in RD.WANT if w[2] and w[0] not in r.values()]
    if missing:
        raise RD.Stop("%s: wanted column missing: %s" % (label, ", ".join(missing)))
    n = cols[0]["dims"][0]
    values = {}
    for j, role in r.items():
        c = cols[j]
        fmt = FMT.get(c.get("storage"))
        if c["class"] != "double" or c.get("complex") or fmt is None or "_at" not in c:
            raise RD.Stop("%s: the column %s is not a real array of class double" % (label, names[j]))
        dp, nb = c["_at"]
        if nb != n * struct.calcsize(fmt):
            raise RD.Stop("%s: the column %s has %d bytes for %d rows" % (label, names[j], nb, n))
        values[role] = [float(x) for x in struct.unpack_from("%s%d%s" % (e, n, fmt), pay, dp)]
    kept = {r[j]: names[j] for j in r}
    order = [w[0] for w in RD.WANT if w[0] in kept]
    rows = [[values[k][i] for k in order] for i in range(n)]
    info = {"table": {"rows": n, "variables": len(names), "names_after_columns": AFTER},
            "columns_kept": kept, "columns_not_kept": [names[j] for j in range(len(names)) if j not in r]}
    return order, rows, info


def main(archive, out_dir, only=()):
    os.makedirs(out_dir, exist_ok=True)
    tests = {}
    with zipfile.ZipFile(archive) as z:
        members = sorted(i.filename for i in z.infolist() if WANTED in i.filename and i.filename.lower().endswith(".mat"))
        for m in members:
            label = m.rsplit("/", 1)[-1][:-4]
            if only and label not in only:
                continue
            if label in tests:
                raise RD.Stop("two processed files are named %s" % label)
            names, rows, info = read_file(z.read(m), label)
            tests[label] = RD.summarise(label, m, names, rows, info)
            RD.write_series(out_dir, label, names, rows)
            print("%s: %d rows, %d steps" % (label, len(rows), len(info["steps"])), flush=True)
    RD.write_all(out_dir, archive, "processed .mat", tests)
    print("%d tests read" % len(tests))
    return 0 if tests else 1


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("usage: python -I a0_processed.py ARCHIVE.zip OUT_DIR [LABEL ...]")
    try:
        sys.exit(main(sys.argv[1], sys.argv[2], tuple(sys.argv[3:])))
    except RD.Stop as err:
        print("STOP: %s" % err, file=sys.stderr)
        sys.exit(2)
