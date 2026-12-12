"""Check src/stage8/a0_structure.py and src/stage8/a0_read.py on a made-up archive of the dataset's shape.

The archive is a zip with a long inner path (over 260 characters), holding: a raw .xlsx of a module test with the
cycler's column names as Fig. 5 of the data article gives them; a processed .mat whose two variables are MATLAB
tables (opaque objects, their content in the file's subsystem); and a single-cell .mat of plain arrays. The files
are written here with the standard library, from the published MAT-file format and from the usual layout of a
table's stored properties, so the check on the tables is a check against that understanding, not against MATLAB.
Planted values stand in every cell-temperature and branch-current column; none may appear in any output.

Checks: the structure listing finds every sheet, header, row count, variable, class and label; the reader returns
the whitelisted columns and the steps' timing exactly; no planted value is in any output file; the reader stops
on a file whose wanted column is missing and on a header that is both wanted and forbidden.
"""
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
LISTER = os.path.join(HERE, "..", "src", "stage8", "a0_structure.py")
READER = os.path.join(HERE, "..", "src", "stage8", "a0_read.py")
T_SENT = [31415.9265, 31416.9265, 31417.9265, 31418.9265]      # planted cell temperatures
I_SENT = [27182.8183, 27183.8183, 27184.8183, 27185.8183]      # planted branch currents (Hall voltages)
LONG = "Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced " \
       "performance investigation/Full factorial design of experiments dataset for parallel-connected " \
       "lithium-ion cells imbalanced performance investigation/"
ok = True


def check(name, good, detail=""):
    global ok
    ok &= bool(good)
    print("%-5s %s %s" % ("ok" if good else "FAIL", name, detail))


# ---------------------------------------------------------------- a small MAT-file (level 5) writer
def el(dtype, data):
    if 0 < len(data) <= 4:
        return struct.pack("<HH", dtype, len(data)) + data + b"\0" * (4 - len(data))
    return struct.pack("<II", dtype, len(data)) + data + b"\0" * ((8 - len(data) % 8) % 8)


def matrix(mclass, name, dims, body):
    head = el(6, struct.pack("<II", mclass, 0)) + el(5, struct.pack("<%di" % len(dims), *dims)) + el(1, name.encode())
    return el(14, head + body)


def dbl(name, rows, cols, values):
    return matrix(6, name, [rows, cols], el(9, struct.pack("<%dd" % len(values), *values)))


def char(name, text):
    return matrix(4, name, [1, len(text)], el(4, text.encode("utf-16-le")))


def cell(name, dims, items):
    return matrix(1, name, dims, b"".join(items))


def struct_(name, fields):
    names = b"".join(k.encode().ljust(32, b"\0") for k in fields)
    return matrix(2, name, [1, 1], el(5, struct.pack("<i", 32)) + el(1, names) + b"".join(fields.values()))


def u8(name, payload):
    return matrix(9, name, [1, len(payload)], el(2, payload))


def opaque(name, cls, inner):
    return el(14, el(6, struct.pack("<II", 17, 0)) + el(1, name.encode()) + el(1, b"MCOS") + el(1, cls.encode()) + inner)


def mat_file(elements, subsystem=None, compress=True):
    body = b""
    for e in elements:
        body += el15(e) if compress else e
    off = 0
    if subsystem is not None:
        off = 128 + len(body)
        sub = u8("", b"\x00\x01IM\0\0\0\0" + subsystem)
        body += el15(sub) if compress else sub
    head = b"MATLAB 5.0 MAT-file, synthetic".ljust(116, b" ") + struct.pack("<q", off) + struct.pack("<H", 0x0100) + b"IM"
    return head + body


def el15(e):
    z = zlib.compress(e)
    return struct.pack("<II", 15, len(z)) + z


def table_subsystem(n):
    """Two tables as MATLAB stores them: a FileWrapper__ cell whose first cell holds the names, the others the properties."""
    names = [b"table", b"data", b"varnames", b"nrows"]
    heap = b"\0".join(names) + b"\0"
    heap += b"\0" * ((8 - (40 + len(heap)) % 8) % 8)
    meta = struct.pack("<II", 4, len(names)) + struct.pack("<8I", *([40 + len(heap)] * 8)) + heap
    cols = ["Test_Times", "Step_Times", "Step_Index", "Cycle_Index", "VoltageV", "CurrentA",
            "TemperatureC_Cell_1", "TemperatureC_Cell_2", "TemperatureC_Cell_3", "TemperatureC_Cell_4",
            "Ambient_TemperatureC", "CurrentA_Cell_1", "CurrentA_Cell_2", "CurrentA_Cell_3", "CurrentA_Cell_4"]
    data = []
    for c in cols:
        if "TemperatureC_Cell" in c:
            v = [T_SENT[int(c[-1]) - 1]] * n
        elif "CurrentA_Cell" in c:
            v = [I_SENT[int(c[-1]) - 1]] * n
        else:
            v = [float(i) for i in range(n)]
        data.append(dbl("", n, 1, v))
    items = [u8("", meta), matrix(6, "", [0, 0], el(9, b"")),
             cell("", [1, 15], data), cell("", [1, 15], [char("", c) for c in cols]),
             cell("", [1, 4], [cell("", [1, 1], [char("", c)]) for c in ("P14", "P03", "P17", "Y1")]),
             cell("", [1, 4], [char("", c) for c in ("Cell_1", "Cell_2", "Cell_3", "Cell_4")])]
    fw = opaque("", "FileWrapper__", cell("", [len(items), 1], items))
    return struct_("", {"MCOS": fw})


def ref(name, obj_id):
    return opaque(name, "table", matrix(13, "", [6, 1], el(6, struct.pack("<6I", 0xDD000000, 2, 1, 1, obj_id, 1))))


# ---------------------------------------------------------------- a small .xlsx writer
def col_letter(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def xlsx(sheets):
    """sheets: list of (name, rows); a str cell becomes a shared string, a float a number."""
    strings, idx = [], {}
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        wb = '<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" ' \
             'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
        rels = '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        for k, (name, rows) in enumerate(sheets, 1):
            wb += '<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (name, k, k)
            rels += '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" ' \
                    'Target="worksheets/sheet%d.xml"/>' % (k, k)
            x = ['<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                 '<dimension ref="A1:%s%d"/><sheetData>' % (col_letter(max(len(r) for r in rows) - 1), len(rows))]
            for i, row in enumerate(rows, 1):
                x.append('<row r="%d">' % i)
                for j, v in enumerate(row):
                    if isinstance(v, str):
                        if v not in idx:
                            idx[v] = len(strings)
                            strings.append(v)
                        x.append('<c r="%s%d" t="s"><v>%d</v></c>' % (col_letter(j), i, idx[v]))
                    elif v is not None:
                        x.append('<c r="%s%d"><v>%r</v></c>' % (col_letter(j), i, v))
                x.append("</row>")
            x.append("</sheetData></worksheet>")
            zf.writestr("xl/worksheets/sheet%d.xml" % k, "".join(x))
        zf.writestr("xl/workbook.xml", wb + "</sheets></workbook>")
        zf.writestr("xl/_rels/workbook.xml.rels", rels + "</Relationships>")
        zf.writestr("xl/sharedStrings.xml", '<?xml version="1.0"?><sst xmlns="http://schemas.openxmlformats.org/'
                    'spreadsheetml/2006/main">' + "".join("<si><t>%s</t></si>" % s for s in strings) + "</sst>")
    return z.getvalue()


RAW_HEAD = ["Date_Time", "Test_Time(s)", "Step_Time(s)", "Step_Index", "Cycle_Index", "Voltage(V)", "Current(A)",
            "Aux_Temperature(C)_1", "Aux_Temperature(C)_2", "Aux_Temperature(C)_3", "Aux_Temperature(C)_4",
            "Aux_Temperature(C)_5", "Aux_Voltage(V)_1", "Aux_Voltage(V)_2", "Aux_Voltage(V)_3", "Aux_Voltage(V)_4",
            "Aux_Voltage(V)_5"]
STEPS = [(1, 5, 0.0), (2, 4, 6.4), (3, 3, 0.0), (4, 6, -14.55)]      # (step index, samples, module current)


def raw_rows(head=RAW_HEAD):
    rows, t = [list(head)], 0.0
    for step, n, cur in STEPS:
        for k in range(n):
            vals = {"Date_Time": "12/01/2023 10:00:%02d" % int(t), "Test_Time(s)": t, "Step_Time(s)": float(k),
                    "Step_Index": float(step), "Cycle_Index": 1.0, "Voltage(V)": 3.5 + 0.01 * t, "Current(A)": cur,
                    "Aux_Temperature(C)_5": 25.0 + 0.001 * t, "Aux_Voltage(V)_5": 5.0}
            for i in range(4):
                vals["Aux_Temperature(C)_%d" % (i + 1)] = T_SENT[i]
                vals["Aux_Voltage(V)_%d" % (i + 1)] = I_SENT[i]
            rows.append([vals.get(h, 1.0) for h in head])
            t += 1.0
    return rows


def build(path, head=RAW_HEAD):
    info = [["Test name", "M1_NMC_Unaged_R0_T25"], ["Channel", 3.0], ["Planted", T_SENT[0]]]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(LONG + "3_Module_level_tests/Raw_data/M1_NMC_Unaged_R0_T25.xlsx",
                    xlsx([("Global_Info", info), ("Channel_3_1", raw_rows(head))]))
        zf.writestr(LONG + "3_Module_level_tests/Processed_data/M1_NMC_Unaged_R0_T25.mat",
                    mat_file([ref("Data", 1), ref("Cells_name", 2)], table_subsystem(18)))
        zf.writestr(LONG + "1_Single_cell_tests/NMC_cells/P14_OCV.mat",
                    mat_file([dbl("CurrentData", 7, 1, [1.5] * 7), dbl("TimeData", 7, 1, [0.5] * 7),
                              struct_("Info", {"label": char("", "P14"), "v": dbl("", 2, 2, [1.0] * 4)})], compress=False))
        zf.writestr(LONG + "2_Hall_sensors_calibration/H9_v73.mat",
                    b"MATLAB 7.3 MAT-file, Platform: PCWIN64".ljust(116, b" ") + b"\0" * 8 + b"\x00\x02IM" + b"\x89HDF\r\n\x1a\n" + b"\0" * 64)


def run(script, *args):
    return subprocess.run([sys.executable, "-I", script] + list(args), capture_output=True, text=True)


def no_sentinel(folder):
    bad = []
    for root, _, files in os.walk(folder):
        for f in files:
            raw = open(os.path.join(root, f), "rb").read()
            if f.endswith(".gz"):
                raw = zlib.decompress(raw, 31)
            for s in T_SENT + I_SENT:
                for form in (repr(s), "%.4f" % s, str(int(s))):
                    if form.encode() in raw:
                        bad.append((f, form))
    return bad


def main():
    with tempfile.TemporaryDirectory() as d:
        zp = os.path.join(d, "archive.zip")
        build(zp)
        check("0 the made-up archive has an inner path over 260 characters",
              max(len(n) for n in zipfile.ZipFile(zp).namelist()) > 260)
        # ---------------- the structure listing
        out = os.path.join(d, "structure")
        r = run(LISTER, zp, out)
        check("1 lister runs", r.returncode == 0, r.stderr[-300:])
        if r.returncode == 0:
            S = json.load(open(os.path.join(out, "structure.json")))
            by = {os.path.basename(e["path"]): e for e in S["entries"]}
            x = by["M1_NMC_Unaged_R0_T25.xlsx"]
            sh = {s["name"]: s for s in x["sheets"]}
            check("1 xlsx: sheet names", list(sh) == ["Global_Info", "Channel_3_1"], str(list(sh)))
            check("1 xlsx: header row and row count", sh["Channel_3_1"]["header"] == RAW_HEAD and sh["Channel_3_1"]["rows"] == 19,
                  str(sh["Channel_3_1"].get("rows")))
            check("1 xlsx: a small sheet's text cells are listed, its numbers are not",
                  "M1_NMC_Unaged_R0_T25" in json.dumps(sh["Global_Info"]) and "Test name" in json.dumps(sh["Global_Info"]))
            m = by["M1_NMC_Unaged_R0_T25.mat"]
            top = {v["name"]: v for v in m["variables"]}
            check("1 mat: the two tables are named with their class",
                  top.get("Data", {}).get("object_class") == "table" and top.get("Cells_name", {}).get("object_class") == "table",
                  str({k: v.get("object_class") for k, v in top.items()}))
            texts = [a.get("text") for a in m["subsystem"]["arrays"] if a.get("text")]
            check("1 mat: the tables' column names and the cells' names are read from the subsystem",
                  all(t in texts for t in ("Test_Times", "CurrentA_Cell_4", "Ambient_TemperatureC", "P14", "Y1", "Cell_4")),
                  str(texts[:6]))
            check("1 mat: the stored names of classes and properties", m["subsystem"].get("names") == ["table", "data", "varnames", "nrows"],
                  str(m["subsystem"].get("names")))
            n15 = [a for a in m["subsystem"]["arrays"] if a["class"] == "double" and a["dims"] == [18, 1]]
            check("1 mat: fifteen numeric columns of 18 rows, listed by size only", len(n15) == 15 and all("text" not in a for a in n15))
            c = by["P14_OCV.mat"]
            arr = {a["path"]: a for v in c["variables"] for a in v["arrays"]}
            check("1 mat: plain arrays and a struct's label",
                  arr["CurrentData"]["dims"] == [7, 1] and arr["Info.label"].get("text") == "P14" and arr["Info.v"]["dims"] == [2, 2])
            check("1 a version 7.3 file is named as such and not parsed",
                  by["H9_v73.mat"]["kind"] == "mat73" and "variables" not in by["H9_v73.mat"] and "error" not in by["H9_v73.mat"]
                  and "version 7.3" in r.stdout and "7.3" in open(os.path.join(out, "structure_summary.txt")).read(),
                  by["H9_v73.mat"].get("kind", "") + " | " + r.stdout[-120:])
            check("1 a summary by layout is written", os.path.exists(os.path.join(out, "structure_summary.txt")))
            check("1 no planted value in the listing", not no_sentinel(out), str(no_sentinel(out)[:3]))
        # ---------------- the same plain file through Stage 7's lister, written apart
        sys.path.insert(0, os.path.join(HERE, "..", "src", "stage7"))
        import a0_matlist as S7
        plain = os.path.join(d, "plain.mat")
        with zipfile.ZipFile(zp) as z:
            open(plain, "wb").write(z.read([n for n in z.namelist() if n.endswith("P14_OCV.mat")][0]))
        seven = sorted((a["path"], a["class"], a["dims"], a.get("text")) for v in S7.list_file(plain)["variables"] for a in v["arrays"])
        if r.returncode == 0:
            eight = sorted((a["path"], a["class"], a["dims"], a.get("text")) for v in by["P14_OCV.mat"]["variables"] for a in v["arrays"])
            check("1 mat: Stage 7's lister gives the same paths, classes, sizes and labels on the plain file", seven == eight and len(seven) == 5,
                  "%d against %d" % (len(seven), len(eight)))
        # ---------------- the whitelisting reader
        out2 = os.path.join(d, "read")
        r = run(READER, zp, out2)
        check("2 reader runs", r.returncode == 0, r.stderr[-300:])
        if r.returncode == 0:
            T = json.load(open(os.path.join(out2, "tests.json")))
            t = T["tests"]["M1_NMC_Unaged_R0_T25"]
            check("2 the columns kept are the wanted ones and no other",
                  sorted(t["columns_kept"].values()) == sorted(["Date_Time", "Test_Time(s)", "Step_Time(s)", "Step_Index", "Cycle_Index",
                                                                "Voltage(V)", "Current(A)", "Aux_Temperature(C)_5"]),
                  str(t["columns_kept"]))
            check("2 the columns left unread are named", len(t["columns_not_kept"]) == 9 and "Aux_Voltage(V)_5" in t["columns_not_kept"])
            st = t["steps"]
            check("2 steps: index, samples and module current",
                  [(s["step_index"], s["samples"]) for s in st] == [(x[0], x[1]) for x in STEPS]
                  and all(abs(s["current_mean_A"] - x[2]) < 1e-12 for s, x in zip(st, STEPS)),
                  str([(s["step_index"], s["samples"]) for s in st]))
            check("2 steps: timing", [(s["t_start_s"], s["t_end_s"]) for s in st] == [(0.0, 4.0), (5.0, 8.0), (9.0, 11.0), (12.0, 17.0)])
            check("2 steps: ambient mean and end voltage",
                  abs(st[0]["ambient_mean_C"] - 25.002) < 1e-9 and abs(st[3]["voltage_end_V"] - 3.67) < 1e-9)
            import csv, gzip
            rows = list(csv.DictReader(io.TextIOWrapper(gzip.open(os.path.join(out2, "series", "M1_NMC_Unaged_R0_T25.csv.gz")))))
            check("2 the kept series: 18 rows, the module's voltage exact",
                  len(rows) == 18 and float(rows[17]["voltage_V"]) == 3.5 + 0.01 * 17.0 and set(rows[0]) ==
                  {"date_time", "test_time_s", "step_time_s", "step_index", "cycle_index", "voltage_V", "current_A", "ambient_C"},
                  str(len(rows)))
            check("2 no planted value in the reader's output", not no_sentinel(out2), str(no_sentinel(out2)[:3]))
        # ---------------- stops
        zp2 = os.path.join(d, "missing.zip")
        build(zp2, [h for h in RAW_HEAD if h != "Aux_Temperature(C)_5"])
        r = run(READER, zp2, os.path.join(d, "read2"))
        check("3 reader stops when a wanted column is missing", r.returncode != 0 and "ambient" in (r.stderr + r.stdout).lower(),
              (r.stderr + r.stdout)[-200:])
        zp3 = os.path.join(d, "clash.zip")
        build(zp3, [h.replace("Voltage(V)", "Voltage(V)_Cell") if h == "Voltage(V)" else h for h in RAW_HEAD])
        r = run(READER, zp3, os.path.join(d, "read3"))
        check("3 reader stops when the module's voltage column carries another name, and keeps nothing of it",
              r.returncode == 2 and "STOP" in r.stderr and not os.path.exists(os.path.join(d, "read3", "tests.json")),
              (r.stderr + r.stdout)[-200:])
        sys.path.insert(0, os.path.dirname(READER))
        import a0_read as RD
        try:
            RD.WANT.append(("x", r"^CurrentA_Cell_1$", False))
            RD.roles(["Test_Times", "CurrentA_Cell_1"])
            stopped = False
        except RD.Stop:
            stopped = True
        RD.WANT.pop()
        check("3 a header both wanted and forbidden stops the reader", stopped)
        check("3 forbidden headers of both spellings are never given a role",
              RD.roles(RAW_HEAD + ["TemperatureC_Cell_1", "CurrentA_Cell_4", "Ambient_TemperatureC_x"]) ==
              {0: "date_time", 1: "test_time_s", 2: "step_time_s", 3: "step_index", 4: "cycle_index", 5: "voltage_V",
               6: "current_A", 11: "ambient_C"})
        import csv as _csv
        man = os.path.join(HERE, "..", "inputs", "piombo2024", "manifest_files.csv")
        stems = sorted({r[0].rsplit("/", 1)[-1][:-5] for r in _csv.reader(l for l in open(man) if not l.startswith("#"))
                        if r and r[0].endswith(".xlsx")})
        t5 = list(_csv.DictReader(l for l in open(os.path.join(HERE, "..", "inputs", "piombo2024", "table5_test_matrix.csv"))
                                  if not l.startswith("#")))
        got = sorted((int(m["module"]), m["chemistry"], m["ageing"], int(m["r_int_mohm"]), int(m["temp_c"]))
                     for m in (RD.NAME.match(s).groupdict() for s in stems if RD.NAME.match(s)))
        chem = {"NMC": "NMC", "NCA": "NCA", "NMC-NCA": "Mixed", "NCA-NMC": "Mixed", "Mixed": "Mixed", "NMC/NCA": "Mixed", "NCA/NMC": "Mixed"}
        want = sorted((int(r["module_no"]), chem.get(r["chemistry"], r["chemistry"]), r["ageing"].capitalize(),
                       int(float(r["r_int_mohm"])), int(float(r["temp_c"]))) for r in t5)
        check("4 the 54 raw files' names parse to the factors of the data article's Table 5", len(stems) == 54 and got == want,
              "%d names, %d parsed" % (len(stems), len(got)))
    print("ALL OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
