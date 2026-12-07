"""Part A0 reader of Stage 7 (DECISIONS.md D99 and D101).

Writes, from the pack dataset's processed files and the authors' plotting
code, the four extracts committed in inputs/naylor2024/a0/:

  structure.json    every variable's path, MATLAB class and dimensions; the
                    per-cycle structs of Heatmap_Data.mat summarised by their
                    count and their field names and classes only, since their
                    dimensions would carry each cycle's duration
  setpoints.csv     each cell's pack, position, name and set point, from
                    Table 1 of the paper and from the authors' code, checked
                    against each other
  schedule.csv      the 17 capacity checks and the pause; missing_cycles.csv
                    the missing current data as Supplementary Table S2 prints it
  temperature.json  the search for a temperature variable and its result

It opens no number: a0_matlist skips the payload of every numeric array
unread, so no capacity, resistance, current, throughput or time value is
read. Standard library only, so that it runs where the files are.

Usage: python3 -I a0_read.py DATA_DIR CODE_FILE OUT_DIR
  DATA_DIR   the extracted Cycling_Characterisation/Data folder
  CODE_FILE  Cycling_Characterisation/Codes/Capacity_Loss_Plotting.m
  OUT_DIR    the folder the extracts are written to
"""
import csv
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a0_matlist  # noqa: E402  (this folder's own lister, not the data's)

FILES = ["Ah_Break.mat", "Ah_Diff_Mean.mat", "Ah_Median.mat",
         "Ah_Throughput.mat", "Cell_Capacity_Loss_Data.mat",
         "Cycle_Capacity.mat", "HPPC_Cell.mat", "Heatmap_Data.mat",
         "Pack_Capacity_Loss_Data.mat"]

# Table 1 of the paper (p. 4): pair number, pack name, B1 and B2 set points
# (C), gradient (K), mean (C). The folder names are the authors' code's
# (Capacity_Loss_Plotting.m, lines 20 to 21), in the same order.
TABLE1 = [
    (1, "Pack_1_06_20", "P20.0/0.0", 20.0, 20.0, 0.0, 20.0),
    (2, "Pack_2_08_19", "P45.0/0.0", 45.0, 45.0, 0.0, 45.0),
    (3, "Pack_3_09_03", "P32.5/+25.0", 20.0, 45.0, 25.0, 32.5),
    (4, "Pack_4_04_17", "P32.5/0.0", 32.5, 32.5, 0.0, 32.5),
    (5, "Pack_5_05_11", "P32.5/-25.0", 45.0, 20.0, -25.0, 32.5),
    (6, "Pack_6_07_02", "P32.5/-12.5", 38.8, 26.3, -12.5, 32.5),
]

# Supplementary Table S2 (p. 21), as printed.
TABLE_S2 = [
    ("P20.0/0.0", "341-343", 2, 0.1),
    ("P45.0/0.0", "341-343", 2, 0.1),
    ("P32.5/+25.0", "206-219, 296-306", 23, 1.2),
    ("P32.5/0.0", "204-216, 294-304, 551-565", 38, 1.9),
    ("P32.5/-25.0", "148-160, 241-244", 15, 0.8),
    ("P32.5/-12.5", "148-160, 237-240, 558-560", 17, 0.9),
]

CYC = re.compile(r"^(?P<pre>.*?)\.(?P<cyc>Cyc_\d+)(?P<rest>(\..*)?)$")
TEMP_WORDS = re.compile(r"(temp|therm|degc|celsius|peltier|plate|tc08|"
                        r"tc_08|thermocouple)", re.IGNORECASE)
TEMP_SHORT = re.compile(r"^(T|Tc|Ts|Tcell|Tsurf|TC|T_[A-Za-z0-9_]+|T[0-9]+)$")


def temperature_like(part):
    return bool(TEMP_WORDS.search(part) or TEMP_SHORT.match(part))


def sha256(fn):
    h = hashlib.sha256()
    with open(fn, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def summarise(listing):
    """Keep path, class and dims; fold the per-cycle structs."""
    out = []
    folded = {}
    for var in listing["variables"]:
        for a in var["arrays"]:
            m = CYC.match(a["path"])
            if m:
                key = m.group("pre")
                g = folded.setdefault(key, {"path": key + ".Cyc_*",
                                            "cycles": set(), "fields": {}})
                g["cycles"].add(m.group("cyc"))
                rest = m.group("rest").lstrip(".")
                if rest:
                    g["fields"].setdefault(rest, set()).add(a["class"])
                continue
            rec = {"path": a["path"], "class": a["class"],
                   "dims": a.get("dims")}
            for k in ("complex", "logical", "fields", "text"):
                if k in a:
                    rec[k] = a[k]
            if rec["class"] == "struct" and "fields" in rec:
                n_cyc = sum(1 for f in rec["fields"] if f.startswith("Cyc_"))
                if n_cyc:
                    rec["fields"] = [f for f in rec["fields"]
                                     if not f.startswith("Cyc_")]
                    rec["fields_Cyc_count"] = n_cyc
            out.append(rec)
    for key, g in sorted(folded.items()):
        out.append({"path": g["path"], "class": "struct (per cycle)",
                    "count": len(g["cycles"]),
                    "fields": {k: sorted(v) for k, v in sorted(g["fields"].items())}})
    return out


def read_code(code_file):
    txt = open(code_file, encoding="latin-1").read()

    def cell_array(name):
        m = re.search(name + r"\s*=\s*\{(.*?)\};", txt, re.S)
        if not m:
            raise SystemExit("not found in the code: " + name)
        body = re.sub(r"%[^\n]*", "", m.group(1))
        return re.findall(r"'([^']*)'", body)

    packs = cell_array("dir_pack")
    cells = cell_array("dir_cells")
    conds = [float(re.match(r"\s*([0-9.]+)", c).group(1))
             for c in cell_array("dir_conditions")]
    return packs, cells, conds


def main(data_dir, code_file, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    structure = {"reader": "src/stage7/a0_read.py with src/stage7/a0_matlist.py",
                 "rule": "no numeric payload is read; per-cycle structs are "
                         "summarised by count and field names only",
                 "files": []}
    all_paths = []
    for name in FILES:
        fn = os.path.join(data_dir, name)
        listing = a0_matlist.list_file(fn)
        summary = summarise(listing)
        structure["files"].append({"file": name, "bytes": os.path.getsize(fn),
                                   "sha256": sha256(fn),
                                   "header": listing.get("header"),
                                   "arrays": summary})
        for rec in summary:
            all_paths.append((name, rec["path"], rec["class"]))
            if isinstance(rec.get("fields"), dict):
                for f in rec["fields"]:
                    all_paths.append((name, rec["path"] + "." + f, "per cycle"))
    with open(os.path.join(out_dir, "structure.json"), "w") as f:
        json.dump(structure, f, indent=1)

    packs, cells, conds = read_code(code_file)
    if packs != [r[1] for r in TABLE1]:
        raise SystemExit("pack folders differ from Table 1's order: %r" % packs)
    rows = []
    for i, (num, folder, pname, t1, t2, grad, mean) in enumerate(TABLE1):
        for j, (pos, tset) in enumerate((("B1", t1), ("B2", t2))):
            tcode = conds[2 * i + j]
            if abs(tcode - tset) > 1e-9:
                raise SystemExit("set point differs: %s %s %r %r"
                                 % (pname, pos, tset, tcode))
            if grad == 0:
                role = "uniform"
            else:
                warm = "B1" if t1 > t2 else "B2"
                role = "warm" if pos == warm else "cool"
            rows.append({"pair": num, "pack_folder": folder, "pack": pname,
                         "position": pos,
                         "nearer_terminals": "yes" if pos == "B1" else "no",
                         "cell": cells[2 * i + j], "set_point_C": tset,
                         "set_point_code_C": tcode, "gradient_K": grad,
                         "pack_mean_C": mean, "role": role})
    with open(os.path.join(out_dir, "setpoints.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    with open(os.path.join(out_dir, "schedule.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["check", "cycle", "interval_ending_here", "note"])
        for k in range(17):
            if k == 0:
                note = "start-of-life characterisation before assembly (p. 3)"
                interval = ""
            elif k == 1:
                note = ("the three-month pause follows this check; cells "
                        "stored below 10 C (p. 3)")
                interval = "0-125, before the pause"
            else:
                note = ""
                interval = "%d-%d" % (125 * (k - 1), 125 * k)
            w.writerow([k, 125 * k, interval, note])
    with open(os.path.join(out_dir, "missing_cycles.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pack", "missing_cycle_numbers", "number_missing",
                    "missing_fraction_pct", "source"])
        for r in TABLE_S2:
            w.writerow(list(r) + ["Supplementary Table S2, p. 21, as printed"])

    hits = [p for p in all_paths if any(temperature_like(part) for part in
                                        p[1].split("."))]
    t_fields = sorted({p[1] for p in all_paths if p[1].split(".")[-1] == "t"})
    temp = {"patterns": [TEMP_WORDS.pattern + " (any case)",
                         TEMP_SHORT.pattern + " (exact, case as written)"],
            "paths_searched": len(all_paths),
            "matches": [{"file": a, "path": b, "class": c} for a, b, c in hits],
            "fields_named_t": t_fields,
            "reading": ("No variable is named as a temperature. The per-cycle "
                        "field t sits beside V, I_B, I_1, I_2 and the Ah "
                        "fields and is by its name a time vector; it is not "
                        "opened, since its values carry each cycle's "
                        "duration.") if not hits else "see matches"}
    with open(os.path.join(out_dir, "temperature.json"), "w") as f:
        json.dump(temp, f, indent=1)
    print("wrote", out_dir, "matches:", len(hits))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
