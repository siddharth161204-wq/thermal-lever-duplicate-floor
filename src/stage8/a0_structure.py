#!/usr/bin/env python3
"""Stage 8, Part A0, item 3 (first pass): list the structure of every file of the dataset's archive, and no value.

Reads each entry straight from the zip, in memory (no extraction, so Windows' path limit is not met). Standard
library only; meant to run where the archive is:  python -I a0_structure.py ARCHIVE.zip OUT_DIR

.mat (MATLAB level 5): every variable with its class and size, struct fields, cell contents by class and size, and
  the text of short character arrays (names and labels, at most 200 characters). The payload of every numeric
  array is stepped over by its byte count and is never unpacked, printed or kept. A MATLAB table is an opaque
  object whose content sits in the file's subsystem; the subsystem is walked the same way (classes, sizes, short
  text), and the list of class and property names in its first cell is decoded. Nothing else of it is read.
  A MAT-file of version 7.3 (an HDF5 container) is named as such and not parsed.
.xlsx: sheet names, each sheet's stated range, its number of rows, the text of its first row (the header), the
  kinds of cell in its second row (text or number), and, for a sheet of at most 60 rows, its text cells. The value
  of a numeric cell is never read: the code takes a cell's content only when the cell is marked as text.

Writes OUT_DIR/structure.json (every entry) and OUT_DIR/structure_summary.txt (entries grouped by layout).
"""
import io
import json
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib

CHAR_LIMIT = 200
SMALL_SHEET = 60
MI = {1: "miINT8", 2: "miUINT8", 3: "miINT16", 4: "miUINT16", 5: "miINT32", 6: "miUINT32", 7: "miSINGLE",
      9: "miDOUBLE", 12: "miINT64", 13: "miUINT64", 14: "miMATRIX", 15: "miCOMPRESSED", 16: "miUTF8",
      17: "miUTF16", 18: "miUTF32"}
MX = {1: "cell", 2: "struct", 3: "object", 4: "char", 5: "sparse", 6: "double", 7: "single", 8: "int8",
      9: "uint8", 10: "int16", 11: "uint16", 12: "int32", 13: "uint32", 14: "int64", 15: "uint64",
      16: "function", 17: "opaque"}
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


# ------------------------------------------------------------------------------------------------ MAT-files
def pad8(n):
    return (8 - n % 8) % 8


def tag(buf, pos, e):
    """An element's tag: (data type, bytes of data, where the data start, where the next element starts)."""
    first, second = struct.unpack_from(e + "II", buf, pos)
    if first >> 16:                                   # small element: the data sit in the tag
        return first & 0xFFFF, first >> 16, pos + 4, pos + 8
    return first, second, pos + 8, pos + 8 + second + pad8(second)


def text_of(buf, pos, e):
    dt, nb, dp, nxt = tag(buf, pos, e)
    return buf[dp:dp + nb].decode("latin-1"), nxt


def parse_matrix(buf, pos, nbytes, e, path, out):
    """One miMATRIX whose body starts at pos: a record for it and for each array inside it, appended to out.
    Numeric payloads are stepped over; a record keeps where one sits ("_at") for the caller, never its content."""
    if nbytes == 0:
        out.append({"path": path, "class": "empty", "dims": [0, 0]})
        return
    end = pos + nbytes
    dt, nb, dp, pos = tag(buf, pos, e)
    word = struct.unpack_from(e + "I", buf, dp)[0]
    mclass = word & 0xFF
    if mclass == 17:                                  # opaque object: name, type system, class, then its content
        name, pos = text_of(buf, pos, e)
        system, pos = text_of(buf, pos, e)
        cls, pos = text_of(buf, pos, e)
        path = path or name
        out.append({"path": path, "class": "opaque", "dims": None, "type_system": system, "object_class": cls,
                    "bytes": nbytes})
        if pos + 8 <= end:
            idt, inb, idp, _ = tag(buf, pos, e)
            if idt == 14:
                parse_matrix(buf, idp, inb, e, path + "<" + cls + ">", out)
        return
    dt, nb, dp, pos = tag(buf, pos, e)
    dims = list(struct.unpack_from(e + "%di" % (nb // 4), buf, dp))
    name, pos = text_of(buf, pos, e)
    path = path or name
    n_el = 1
    for d in dims:
        n_el *= d
    rec = {"path": path, "class": MX.get(mclass, str(mclass)), "dims": dims}
    if word & 0x0200:
        rec["logical"] = True
    if word & 0x0800:
        rec["complex"] = True
    out.append(rec)
    if mclass in (6, 7, 8, 9, 10, 11, 12, 13, 14, 15):
        if pos + 8 <= end:
            dt, nb, dp, pos = tag(buf, pos, e)        # the real part: its place and size, not its content
            rec["storage"] = MI.get(dt, str(dt))
            rec["data_bytes"] = nb
            rec["_at"] = (dp, nb)
    elif mclass == 4:
        dt, nb, dp, pos = tag(buf, pos, e)
        rec["storage"] = MI.get(dt, str(dt))
        if n_el <= CHAR_LIMIT:
            raw = buf[dp:dp + nb]
            rec["text"] = raw.decode(("utf-16-le" if e == "<" else "utf-16-be") if dt in (4, 17) else
                                     "utf-8" if dt == 16 else "latin-1")
        else:
            rec["data_bytes"] = nb
    elif mclass == 1:
        for i in range(n_el):
            dt, nb, dp, pos = tag(buf, pos, e)
            parse_matrix(buf, dp, nb, e, "%s{%d}" % (path, i + 1), out)
    elif mclass in (2, 3):
        if mclass == 3:
            rec["object_class"], pos = text_of(buf, pos, e)
        dt, nb, dp, pos = tag(buf, pos, e)
        flen = struct.unpack_from(e + "i", buf, dp)[0]
        dt, nb, dp, pos = tag(buf, pos, e)
        fields = [buf[dp + i:dp + i + flen].split(b"\0")[0].decode("latin-1") for i in range(0, nb, flen)] if flen else []
        rec["fields"] = fields
        for i in range(n_el):
            for f in fields:
                dt, nb, dp, pos = tag(buf, pos, e)
                parse_matrix(buf, dp, nb, e, ("%s(%d).%s" % (path, i + 1, f)) if n_el > 1 else "%s.%s" % (path, f), out)
    # sparse (5) and function handles (16): recorded by class and size only


def heap_names(meta):
    """The class and property names stored at the head of a subsystem's first cell (names only)."""
    if len(meta) < 40:
        return None
    n = struct.unpack_from("<I", meta, 4)[0]
    first = struct.unpack_from("<I", meta, 8)[0]
    if not 40 <= first <= len(meta):
        return None
    return [s.decode("latin-1") for s in meta[40:first].split(b"\0")[:n]]


def clean(recs):
    for r in recs:
        r.pop("_at", None)
    return recs


def list_mat(data):
    if data[:10] == b"MATLAB 7.3":                    # an HDF5 container: named, and left for the author to decide
        return {"kind": "mat73", "header": data[:116].rstrip(b" \0").decode("latin-1")}
    out = {"kind": "mat", "header": data[:116].rstrip(b" \0").decode("latin-1"), "variables": []}
    e = "<" if data[126:128] == b"IM" else ">"
    sub_off = struct.unpack_from(e + "q", data, 116)[0]
    if sub_off in (0, 0x2020202020202020) or not 128 <= sub_off < len(data):
        sub_off = None
    pos = 128
    while pos + 8 <= len(data):
        dtype, nbytes = struct.unpack_from(e + "II", data, pos)
        here = pos
        if dtype == 15:
            buf = zlib.decompress(data[pos + 8:pos + 8 + nbytes])
            idt, inb, idp, _ = tag(buf, 0, e)
            pos += 8 + nbytes
        elif dtype == 14:
            buf, idt, inb, idp = data, 14, nbytes, pos + 8
            pos += 8 + nbytes + pad8(nbytes)
        else:
            out["variables"].append({"name": "?", "class": "element %d" % dtype})
            pos += 8 + nbytes + pad8(nbytes)
            continue
        recs = []
        if idt == 14:
            parse_matrix(buf, idp, inb, e, "", recs)
        if here == sub_off and recs and recs[0]["class"] == "uint8" and "_at" in recs[0]:
            out["subsystem"] = list_subsystem(buf, recs[0]["_at"])
            continue
        top = dict(recs[0]) if recs else {"path": "", "class": "empty"}
        top["name"] = top.pop("path")
        top.pop("_at", None)
        top["arrays"] = clean(recs)
        out["variables"].append(top)
    return out


def list_subsystem(buf, at):
    dp, nb = at
    pay = buf[dp:dp + nb]
    e = "<" if pay[2:4] == b"IM" else ">"
    recs, pos = [], 8
    while pos + 8 <= len(pay):
        dt, n, p, pos = tag(pay, pos, e)
        if dt == 14:
            parse_matrix(pay, p, n, e, "", recs)
    names = None
    for r in recs:
        if r["path"].endswith("<FileWrapper__>{1}") and r["class"] == "uint8" and "_at" in r:
            a, n = r["_at"]
            names = heap_names(pay[a:a + n])
            break
    return {"names": names, "arrays": clean(recs)}


# ------------------------------------------------------------------------------------------------ .xlsx files
def col_index(ref):
    n = 0
    for ch in ref:
        if "A" <= ch <= "Z":
            n = n * 26 + ord(ch) - 64
        else:
            break
    return n - 1


def workbook_sheets(zf):
    """[(sheet name, path of its part)] in the workbook's order."""
    rels = {}
    for r in ET.fromstring(zf.read("xl/_rels/workbook.xml.rels")):
        t = r.get("Target")
        rels[r.get("Id")] = t.lstrip("/") if t.startswith("/") else "xl/" + t
    sheets = []
    for s in ET.fromstring(zf.read("xl/workbook.xml")).iter(NS + "sheet"):
        sheets.append((s.get("name"), rels.get(s.get(RNS + "id"))))
    return sheets


def shared_strings(zf):
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    out = []
    for _, el in ET.iterparse(zf.open("xl/sharedStrings.xml")):
        if el.tag == NS + "si":
            out.append("".join(t.text or "" for t in el.iter(NS + "t")))
            el.clear()
    return out


def cell_text(c, sst):
    """A cell's text when the cell is marked as text; None for any other cell, whose content is not looked at."""
    t = c.get("t")
    if t == "s":
        v = c.find(NS + "v")
        return sst[int(v.text)] if v is not None and v.text is not None else ""
    if t == "str":
        v = c.find(NS + "v")
        return (v.text or "") if v is not None else ""
    if t == "inlineStr":
        return "".join(x.text or "" for x in c.iter(NS + "t"))
    return None


def rows_of(zf, part):
    """Yield (row number, [cell elements]) of a sheet, one row at a time."""
    n = 0
    for _, el in ET.iterparse(zf.open(part)):
        if el.tag == NS + "row":
            n += 1
            yield int(el.get("r") or n), list(el)
            el.clear()


def cell_column(c, k):
    r = c.get("r")
    return col_index(r) if r else k


def list_sheet(zf, part, sst):
    out = {"rows": 0, "header": [], "second_row_kinds": [], "text_cells": []}
    dim = re.search(rb'<dimension[^>]*ref="([^"]+)"', zf.open(part).read(4096))
    out["range"] = dim.group(1).decode() if dim else None
    width = 0
    for n, (rno, cells) in enumerate(rows_of(zf, part), 1):
        out["rows"] = n
        cols = [cell_column(c, k) for k, c in enumerate(cells)]
        width = max(width, (max(cols) + 1) if cols else 0)
        if n == 1:
            head = [None] * ((max(cols) + 1) if cols else 0)
            for c, j in zip(cells, cols):
                head[j] = cell_text(c, sst)
            out["header"] = head
        elif n == 2:
            out["second_row_kinds"] = ["text" if c.get("t") in ("s", "str", "inlineStr") else
                                       "empty" if c.find(NS + "v") is None else "number" for c in cells]
        if n <= SMALL_SHEET:
            for c, j in zip(cells, cols):
                t = cell_text(c, sst)
                if t is not None and n > 1:
                    out["text_cells"].append([rno, j + 1, t[:CHAR_LIMIT]])
    if out["rows"] > SMALL_SHEET:
        out["text_cells"] = []
    out["columns"] = width
    return out


def list_xlsx(data):
    zf = zipfile.ZipFile(io.BytesIO(data))
    sst = shared_strings(zf)
    out = {"kind": "xlsx", "parts": len(zf.namelist()), "shared_strings": len(sst), "sheets": []}
    for name, part in workbook_sheets(zf):
        s = {"name": name}
        s.update(list_sheet(zf, part, sst))
        out["sheets"].append(s)
    return out


# ------------------------------------------------------------------------------------------------ the archive
def signature(e):
    """A layout's signature: what is there, without the lengths of the long columns and without the labels."""
    def dims(d):
        return None if d is None else ["n" if x > 50 else x for x in d]
    if e["kind"] == "xlsx":
        return json.dumps([[re.sub(r"\d+", "#", s["name"]), s["header"]] for s in e["sheets"]])
    if e["kind"] == "mat":
        v = [[re.sub(r"\d+", "#", a["path"]), a["class"], dims(a.get("dims"))] for x in e["variables"] for a in x.get("arrays", [])]
        s = [[a["class"], dims(a.get("dims"))] for a in e.get("subsystem", {}).get("arrays", [])]
        return json.dumps([v, len(s), e.get("subsystem", {}).get("names")])
    return e["kind"]


def main(archive, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    entries = []
    with zipfile.ZipFile(archive) as z:
        for info in sorted(z.infolist(), key=lambda i: i.filename):
            if info.is_dir():
                continue
            rec = {"path": info.filename, "bytes": info.file_size}
            ext = info.filename.rsplit(".", 1)[-1].lower()
            try:
                if ext == "mat":
                    rec.update(list_mat(z.read(info)))
                elif ext == "xlsx":
                    rec.update(list_xlsx(z.read(info)))
                else:
                    rec["kind"] = "other"
            except Exception as err:                  # a file the lister cannot follow is named, not guessed at
                rec["kind"] = rec.get("kind", ext)
                rec["error"] = "%s: %s" % (type(err).__name__, err)
            entries.append(rec)
            print("%3d %-6s %s" % (len(entries), rec.get("kind"), info.filename.rsplit("/", 1)[-1]), flush=True)
    doc = {"archive": os.path.basename(archive), "archive_bytes": os.path.getsize(archive), "entries": entries}
    with open(os.path.join(out_dir, "structure.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    groups = {}
    for e in entries:
        folder = "/".join(e["path"].split("/")[2:-1])
        groups.setdefault((folder.split("/")[0] if folder else "", e["kind"], signature(e) if "error" not in e else "error"), []).append(e)
    n73 = sum(1 for e in entries if e["kind"] == "mat73")
    with open(os.path.join(out_dir, "structure_summary.txt"), "w", encoding="utf-8") as f:
        f.write("%d entries in %d layouts; MAT-files of version 7.3: %d\n" % (len(entries), len(groups), n73))
        for (folder, kind, sig), es in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], -len(kv[1]))):
            f.write("\n== %s | %s | %d files | example: %s\n" % (folder, kind, len(es), es[0]["path"].split("/")[-1]))
            ex = es[0]
            if "error" in ex:
                for e in es:
                    f.write("  ERROR %s: %s\n" % (e["path"].split("/")[-1], e["error"]))
            elif kind == "xlsx":
                for s in ex["sheets"]:
                    rows = [x["rows"] for e in es for x in e["sheets"] if re.sub(r"\d+", "#", x["name"]) == re.sub(r"\d+", "#", s["name"])]
                    f.write("  sheet %r range %s rows %d..%d columns %d\n    header: %s\n    second row: %s\n" % (
                        s["name"], s["range"], min(rows), max(rows), s["columns"], s["header"], s["second_row_kinds"]))
                    for t in s["text_cells"][:80]:
                        f.write("    text R%dC%d: %s\n" % tuple(t))
            elif kind == "mat":
                f.write("  header: %s\n" % ex["header"])
                for v in ex["variables"]:
                    for a in v.get("arrays", []):
                        f.write("  %s: %s %s%s%s\n" % (a["path"], a["class"], a.get("dims"),
                                                      " <%s>" % a["object_class"] if a.get("object_class") else "",
                                                      " %r" % a["text"] if "text" in a else ""))
                if "subsystem" in ex:
                    f.write("  subsystem names: %s\n" % ex["subsystem"]["names"])
                    for a in ex["subsystem"]["arrays"]:
                        f.write("    %s: %s %s%s\n" % (a["path"], a["class"], a.get("dims"), " %r" % a["text"] if "text" in a else ""))
    bad = [e for e in entries if "error" in e]
    print("%d entries listed, %d layouts, %d not followed, %d MAT-files of version 7.3 (not parsed)" % (
        len(entries), len(groups), len(bad), n73))
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python -I a0_structure.py ARCHIVE.zip OUT_DIR")
    sys.exit(main(sys.argv[1], sys.argv[2]))
