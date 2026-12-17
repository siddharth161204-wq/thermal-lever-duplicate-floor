"""Stage 8: reading the archive for the analysis (verification/stage8/SPEC.md sections 1 and 11.1, 11.19).

Standard library, numpy and scipy only, so that it runs where the archive is. Every entry is read straight from the
zip in memory and checked against the manifest before it is used; nothing is extracted.

- check_archive: the archive's size and SHA-256 against the first line of manifest_files.csv (SPEC 11.1).
- Archive.read: one entry's bytes, checked against its manifest row.
- processed_table: the fifteen columns of a processed module file's table `Data`, from the file's subsystem, with
  the subsystem parser of a0_cellnames.py and the table finder of a0_processed.py (D124).
- ocv_file: TimeData, CurrentData and OCV of an OCVDis_<cell>.mat file (scipy.io.loadmat).
- raw_sheet: Test_Time(s) and Aux_Voltage(V)_1 to _5 of a raw workbook's sheet `Data`.
"""
import csv
import hashlib
import io
import os
import struct
import sys
import zipfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a0_cellnames as CN           # noqa: E402  (the subsystem's records)
import a0_processed as PR           # noqa: E402  (find_table, FMT)
import a0_structure as ST           # noqa: E402  (the workbook's parts)

COLS = ["Test_Times", "Step_Times", "Step_Index", "Cycle_Index", "VoltageV", "CurrentA",
        "TemperatureC_Cell_1", "TemperatureC_Cell_2", "TemperatureC_Cell_3", "TemperatureC_Cell_4",
        "Ambient_TemperatureC", "CurrentA_Cell_1", "CurrentA_Cell_2", "CurrentA_Cell_3", "CurrentA_Cell_4"]
PROCESSED = "/3_Module_level_experiments/Processed_data/"
RAW = "/3_Module_level_experiments/Raw_data/"
RAW_WANT = ["Test_Time(s)"] + ["Aux_Voltage(V)_%d" % j for j in range(1, 6)]


class Stop(Exception):
    pass


def sha256_file(path):
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
            n += len(b)
    return n, h.hexdigest()


def read_manifest(path):
    with open(path, newline="", encoding="utf-8") as f:
        first = f.readline().strip()
        if not first.startswith("#"):
            raise Stop("the manifest's first line is not the archive's line")
        head = {}
        for part in first[1:].split(";"):
            if "=" in part:
                k, v = part.split("=", 1)
                head[k.strip()] = v.strip()
        rows = {}
        for r in csv.DictReader(f):
            rows[r["path"]] = (int(r["bytes"]), r["sha256"])
    if "bytes" not in head or "sha256" not in head:
        raise Stop("the manifest's first line gives no size or SHA-256")
    return int(head["bytes"]), head["sha256"], rows


def check_archive(zip_path, manifest_path):
    """SPEC 1.1 and 11.1: the archive's size and SHA-256 against the manifest's first line."""
    nbytes, sha, rows = read_manifest(manifest_path)
    n, h = sha256_file(zip_path)
    if n != nbytes or h != sha:
        raise Stop("the archive is %d bytes, SHA-256 %s; the manifest gives %d bytes, %s" % (n, h, nbytes, sha))
    return rows


class Archive:
    def __init__(self, zip_path, manifest_path):
        self.rows = check_archive(zip_path, manifest_path)
        self.z = zipfile.ZipFile(zip_path)
        self.names = [i.filename for i in self.z.infolist() if not i.filename.endswith("/")]

    def read(self, name):
        """One entry, checked against its manifest row (SPEC 1.1)."""
        if name not in self.rows:
            raise Stop("%s is not in the manifest" % name)
        data = self.z.read(name)
        nb, sha = self.rows[name]
        if len(data) != nb or hashlib.sha256(data).hexdigest() != sha:
            raise Stop("%s does not match its manifest row" % name)
        return data

    def processed(self):
        return sorted(n for n in self.names if PROCESSED in n and n.lower().endswith(".mat"))

    def raw(self):
        return sorted(n for n in self.names if RAW in n and n.lower().endswith(".xlsx"))

    def ocv(self):
        return sorted(n for n in self.names if "/1_Single_cell_characterisation/" in n
                      and n.rsplit("/", 1)[-1].startswith("OCVDis_") and n.lower().endswith(".mat"))


def processed_table(data, label):
    """SPEC 1.2: the table's fifteen columns, as float arrays, by name."""
    if data[:10] == b"MATLAB 7.3":
        raise Stop("%s: a MAT-file of version 7.3" % label)
    got, recs = CN.subsystem_records(data)
    if got is None:
        raise Stop("%s: no subsystem found" % label)
    pay, e = got
    try:
        names, cols = PR.find_table(recs, label)
    except Exception as err:            # a0_read.Stop
        raise Stop(str(err))
    if sorted(names) != sorted(COLS):
        raise Stop("%s: the table's variables are not the fifteen expected: %s" % (label, names))
    n = cols[0]["dims"][0]
    out = {}
    for name, c in zip(names, cols):
        fmt = PR.FMT.get(c.get("storage"))
        if c["class"] != "double" or c.get("complex") or fmt is None or "_at" not in c:
            raise Stop("%s: the column %s is not a real array of class double" % (label, name))
        dp, nb = c["_at"]
        if nb != n * struct.calcsize(fmt):
            raise Stop("%s: the column %s has %d bytes for %d rows" % (label, name, nb, n))
        out[name] = np.array(struct.unpack_from("%s%d%s" % (e, n, fmt), pay, dp), dtype=float)
    return out


def ocv_file(data, label):
    """SPEC 1.3: TimeData, CurrentData and OCV of a C/20 file."""
    import scipy.io
    m = scipy.io.loadmat(io.BytesIO(data))
    out = {}
    for k in ("TimeData", "CurrentData", "OCV"):
        if k not in m:
            raise Stop("%s: no %s" % (label, k))
        out[k] = np.asarray(m[k], dtype=float).ravel()
    if not (out["TimeData"].size == out["CurrentData"].size == out["OCV"].size):
        raise Stop("%s: TimeData, CurrentData and OCV differ in length" % label)
    return out


def raw_sheet(data, label):
    """SPEC 1.4 and 11.19: Test_Time(s) and Aux_Voltage(V)_1 to _5 of the sheet named Data; empty cells NaN."""
    zf = zipfile.ZipFile(io.BytesIO(data))
    parts = dict(ST.workbook_sheets(zf))
    if "Data" not in parts or parts["Data"] is None:
        raise Stop("%s: no sheet named Data" % label)
    sst = ST.shared_strings(zf)
    idx, cols = None, None
    for rnum, cells in ST.rows_of(zf, parts["Data"]):
        if idx is None:
            head = {}
            for k, c in enumerate(cells):
                t = ST.cell_text(c, sst)
                if t is not None:
                    head[t] = ST.cell_column(c, k)
            missing = [w for w in RAW_WANT if w not in head]
            if missing:
                raise Stop("%s: the sheet Data has no column %s" % (label, missing))
            idx = {head[w]: w for w in RAW_WANT}
            cols = {w: [] for w in RAW_WANT}
            continue
        got = {}
        for k, c in enumerate(cells):
            j = ST.cell_column(c, k)
            if j in idx:
                v = c.find(ST.NS + "v")
                try:
                    got[idx[j]] = float(v.text) if v is not None and v.text is not None else float("nan")
                except ValueError:
                    got[idx[j]] = float("nan")
        for w in RAW_WANT:
            cols[w].append(got.get(w, float("nan")))
    if cols is None:
        raise Stop("%s: the sheet Data is empty" % label)
    return {w: np.array(v, dtype=float) for w, v in cols.items()}
