#!/usr/bin/env python3
"""Stage 8, Part A0, item 3: from each module test's raw file, the columns Part A0 may open, and no other.

Reads each raw .xlsx of a module test straight from the archive, in memory. Standard library only; meant to run
where the archive is:  python -I a0_read.py ARCHIVE.zip OUT_DIR [LABEL ...]

Kept, by the header of the column (WANT below): the date and time, the test time, the step time, the step and
cycle indices, the module's voltage and total current, and the ambient thermocouple. A column whose header is not
in WANT is not read: the code never takes the content of a cell outside the kept columns. The four cells'
temperatures and the four Hall-sensor channels (the branch currents) are named in FORBID, and a header that
matched both lists would stop the run. A test whose sheet lacks a wanted column stops the run, and so does a row
in which a kept column that the steps need is empty.

The headers are those the structure listing found in the files (DECISIONS, D124): the raw sheet `Data` names the
thermocouples Aux_Temperature(..)_1 to _5 with a unit of two characters that are not a degree sign and a C, so the
ambient's header is matched by its number, 5, whatever stands between the brackets. The processed tables are read
by a0_processed.py, which shares this file's lists, its steps and its outputs; the registered source of a module
test's columns is the processed file, and this raw pass stands beside it as a check (D124).

Writes, in OUT_DIR: tests.json (for each test: the factors in its name, the sheets and columns used, the columns
left unread by name, the steps with their timing, the module's current and voltage and the ambient's mean),
steps.csv (one line a step and a test, the same numbers to ten significant digits), tests.csv (one line a test) and
series/<test>.csv.gz (the kept columns, as the file holds them). The series are part of the dataset and are not
committed.
"""
import csv
import gzip
import io
import json
import math
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a0_structure as ST           # noqa: E402

WANT = [("date_time", r"^Date_Time$", False),
        ("test_time_s", r"^Test_Times?(\(s\))?$", True),
        ("step_time_s", r"^Step_Times?(\(s\))?$", False),
        ("step_index", r"^Step_Index$", True),
        ("cycle_index", r"^Cycle_Index$", True),
        ("voltage_V", r"^Voltage\(?V\)?$", True),
        ("current_A", r"^Current\(?A\)?$", True),
        ("ambient_C", r"^(Aux_Temperature\([^()]{0,4}\)_5|Ambient_Temperature\(?.{0,2}C\)?)$", True)]
NEEDED = ("test_time_s", "step_index", "cycle_index", "voltage_V", "current_A", "ambient_C")   # the steps use these
FORBID = [r"Cell", r"^Aux_Temperature.*_[1-4]$", r"^Aux_Voltage", r"Hall"]
NAME = re.compile(r"^M(?P<module>[12])_(?P<chemistry>NMC|NCA|Mixed)_(?P<ageing>Aged|Unaged)_R(?P<r_int_mohm>[013])_T(?P<temp_c>10|25|40)$")


class Stop(Exception):
    pass


def roles(header):
    """{column index: role} for the wanted headers of a sheet; stops on a header both wanted and forbidden."""
    out = {}
    for j, h in enumerate(header):
        if not isinstance(h, str):
            continue
        for role, pat, _ in WANT:
            if re.match(pat, h.strip()):
                if any(re.search(f, h) for f in FORBID):
                    raise Stop("header %r is both wanted and forbidden" % h)
                if role in out.values():
                    raise Stop("two columns answer to %s" % role)
                out[j] = role
    return out


def read_test(data, label):
    zf = zipfile.ZipFile(io.BytesIO(data))
    sst = ST.shared_strings(zf)
    order = [w[0] for w in WANT]
    rows, used, kept, left = [], [], {}, []
    for name, part in ST.workbook_sheets(zf):
        it = ST.rows_of(zf, part)
        try:
            _, cells = next(it)
        except StopIteration:
            continue
        cols = [ST.cell_column(c, k) for k, c in enumerate(cells)]
        header = [None] * ((max(cols) + 1) if cols else 0)
        for c, j in zip(cells, cols):
            header[j] = ST.cell_text(c, sst)
        r = roles(header)
        if not {"test_time_s", "voltage_V", "current_A"} <= set(r.values()):
            continue                                   # not a sheet of the record
        missing = [w[0] for w in WANT if w[2] and w[0] not in r.values()]
        if missing:
            raise Stop("%s, sheet %r: wanted column missing: %s" % (label, name, ", ".join(missing)))
        if kept and kept != {r[j]: header[j] for j in r}:
            raise Stop("%s: the record's sheets differ in their columns" % label)
        kept = {r[j]: header[j] for j in r}
        left = [h for j, h in enumerate(header) if j not in r and h is not None]
        used.append(name)
        for number, cells in it:
            row = {}
            for k, c in enumerate(cells):
                role = r.get(ST.cell_column(c, k))
                if role is None:
                    continue                           # a column not kept: its content is not looked at
                t = ST.cell_text(c, sst)
                if t is None:
                    v = c.find(ST.NS + "v")
                    t = v.text if v is not None else ""
                row[role] = t
            for k in NEEDED:
                if row.get(k, "") == "":
                    raise Stop("%s, sheet %r, row %d: the kept column %s is empty" % (label, name, number, k))
            rows.append([row.get(k, "") for k in order if k in kept])
    if not used:
        raise Stop("%s: no sheet with the test time and the module's voltage and current" % label)
    names = [k for k in order if k in kept]
    return names, rows, {"sheets": used, "columns_kept": kept, "columns_not_kept": left}


def steps_of(names, rows):
    ix = {k: i for i, k in enumerate(names)}

    def num(row, k):
        return float(row[ix[k]])
    out, start = [], 0
    for i in range(1, len(rows) + 1):
        if i == len(rows) or (rows[i][ix["cycle_index"]], rows[i][ix["step_index"]]) != \
                (rows[start][ix["cycle_index"]], rows[start][ix["step_index"]]):
            seg = rows[start:i]
            cur = [num(r, "current_A") for r in seg]
            amb = [num(r, "ambient_C") for r in seg]
            out.append({"cycle_index": int(num(seg[0], "cycle_index")), "step_index": int(num(seg[0], "step_index")),
                        "samples": len(seg), "t_start_s": num(seg[0], "test_time_s"), "t_end_s": num(seg[-1], "test_time_s"),
                        "current_mean_A": math.fsum(cur) / len(cur), "current_first_A": cur[0], "current_last_A": cur[-1],
                        "voltage_start_V": num(seg[0], "voltage_V"), "voltage_end_V": num(seg[-1], "voltage_V"),
                        "ambient_mean_C": math.fsum(amb) / len(amb), "ambient_min_C": min(amb), "ambient_max_C": max(amb)})
            start = i
    return out


STEP_COLS = ("cycle_index", "step_index", "samples", "t_start_s", "t_end_s", "current_mean_A", "current_first_A",
             "current_last_A", "voltage_start_V", "voltage_end_V", "ambient_mean_C", "ambient_min_C", "ambient_max_C")


def summarise(label, member, names, rows, info):
    """A test's record for tests.json: where it was read, its factors, its rows, its steps and its sampling."""
    f = NAME.match(label)
    info["member"] = member
    info["factors"] = {k: (v if k in ("chemistry", "ageing") else int(v)) for k, v in f.groupdict().items()} if f else None
    info["rows"] = len(rows)
    info["steps"] = steps_of(names, rows)
    t = [float(r[names.index("test_time_s")]) for r in rows]
    d = sorted(b - a for a, b in zip(t, t[1:]))
    info["sampling_s"] = {"smallest": d[0], "median": d[len(d) // 2], "largest": d[-1]} if d else None
    info["test_time_s"] = {"first": t[0], "last": t[-1]} if t else None
    return info


def write_series(out_dir, label, names, rows):
    os.makedirs(os.path.join(out_dir, "series"), exist_ok=True)
    with gzip.open(os.path.join(out_dir, "series", label + ".csv.gz"), "wt", newline="", encoding="utf-8") as g:
        w = csv.writer(g)
        w.writerow(names)
        w.writerows(rows)


def g10(x):
    return ("%d" % x) if isinstance(x, int) else ("%.10g" % x)


def write_all(out_dir, archive, source, tests):
    """tests.json, and the two small tables that are returned from where the archive is: steps.csv and tests.csv."""
    with open(os.path.join(out_dir, "tests.json"), "w", encoding="utf-8") as f:
        json.dump({"archive": os.path.basename(archive), "source": source, "want": [[w[0], w[1], w[2]] for w in WANT],
                   "forbid": FORBID, "tests": tests}, f, indent=1)
    with open(os.path.join(out_dir, "steps.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(("label", "order") + STEP_COLS)
        for label in sorted(tests):
            for k, s in enumerate(tests[label]["steps"], 1):
                w.writerow([label, k] + [g10(s[c]) for c in STEP_COLS])
    with open(os.path.join(out_dir, "tests.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(("label", "rows", "steps", "test_time_first_s", "test_time_last_s", "sampling_smallest_s",
                    "sampling_median_s", "sampling_largest_s", "columns_not_kept"))
        for label in sorted(tests):
            t = tests[label]
            w.writerow([label, t["rows"], len(t["steps"]), g10(t["test_time_s"]["first"]), g10(t["test_time_s"]["last"]),
                        g10(t["sampling_s"]["smallest"]), g10(t["sampling_s"]["median"]), g10(t["sampling_s"]["largest"]),
                        len(t["columns_not_kept"])])


def main(archive, out_dir, only=()):
    os.makedirs(out_dir, exist_ok=True)
    tests = {}
    with zipfile.ZipFile(archive) as z:
        members = sorted(i.filename for i in z.infolist() if i.filename.lower().endswith(".xlsx"))
        for m in members:
            label = m.rsplit("/", 1)[-1][:-5]
            if only and label not in only:
                continue
            if label in tests:
                raise Stop("two raw files are named %s" % label)
            names, rows, info = read_test(z.read(m), label)
            tests[label] = summarise(label, m, names, rows, info)
            write_series(out_dir, label, names, rows)
            print("%s: %d rows, %d steps" % (label, len(rows), len(info["steps"])), flush=True)
    write_all(out_dir, archive, "raw .xlsx", tests)
    print("%d tests read" % len(tests))
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("usage: python -I a0_read.py ARCHIVE.zip OUT_DIR [LABEL ...]")
    try:
        sys.exit(main(sys.argv[1], sys.argv[2], tuple(sys.argv[3:])))
    except Stop as err:
        print("STOP: %s" % err, file=sys.stderr)
        sys.exit(2)
