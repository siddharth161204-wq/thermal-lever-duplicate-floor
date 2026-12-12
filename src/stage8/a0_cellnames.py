"""Stage 8, Part A0: which cell sat in which position, as each processed module file states it.

Usage:  python -I a0_cellnames.py ARCHIVE.zip OUT_DIR        (a0_structure.py beside this file)

The structure listing (a0_structure.py) found that `Cells_name` in each processed file of a module test is a
MATLAB table of four variables, Position_1 to Position_4, whose values are string objects, kept in the file's
subsystem as small uint64 arrays that the listing stepped over. This pass reads those arrays and nothing else:

- it opens only the entries under 3_Module_level_experiments/Processed_data/ that end in .mat, straight from the
  archive, and extracts nothing;
- in each it walks the subsystem with the listing's own parser, which steps over every numeric payload by its
  byte count, and then unpacks only arrays of class uint64 with at most 64 elements;
- such an array is taken as a saved string array when its words are: 1; the number of dimensions; the
  dimensions; each string's length; then the characters as UTF-16 packed into the remaining words. Only text of
  printable ASCII is kept. An array that does not fit is counted and its words are not written anywhere;
- the measured columns of the table `Data` are of class double and are never unpacked.

Output: cells_name.csv (label, position_1 to position_4, in the stored order of the four strings) for the files
that give exactly four names, and cells_name.json (every opened file, with what was found). Exit code 1 if a
processed file does not give exactly four single names. Standard library only.
"""
import csv
import json
import os
import struct
import sys
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a0_structure as ST                  # noqa: E402

WANTED = "/3_Module_level_experiments/Processed_data/"
MAX_WORDS = 64
FMT = {"miINT8": "b", "miUINT8": "B", "miINT16": "h", "miUINT16": "H", "miINT32": "i", "miUINT32": "I",
       "miINT64": "q", "miUINT64": "Q"}


def decode_words(words):
    """The strings of a saved string array given as its uint64 words, or None if the words do not fit that layout."""
    if len(words) < 5 or words[0] != 1:
        return None
    nd = words[1]
    if not 1 <= nd <= 4 or len(words) < 2 + nd:
        return None
    n = 1
    for d in words[2:2 + nd]:
        n *= d
    if not 1 <= n <= 16 or len(words) < 2 + nd + n:
        return None
    lens = words[2 + nd:2 + nd + n]
    rest = words[2 + nd + n:]
    raw = struct.pack("<%dQ" % len(rest), *rest)
    if any(not 1 <= k <= 64 for k in lens) or 2 * sum(lens) > len(raw):
        return None
    out, at = [], 0
    for k in lens:
        try:
            s = raw[at:at + 2 * k].decode("utf-16-le")
        except UnicodeDecodeError:
            return None
        if not all(32 < ord(c) < 127 for c in s):
            return None
        out.append(s)
        at += 2 * k
    return out


def subsystem_records(data):
    """(the subsystem's payload, its arrays' records with the place of each numeric payload), or (None, [])."""
    e = "<" if data[126:128] == b"IM" else ">"
    sub_off = struct.unpack_from(e + "q", data, 116)[0]
    if not 128 <= sub_off < len(data):
        return None, []
    dtype, nbytes = struct.unpack_from(e + "II", data, sub_off)
    if dtype == 15:
        buf = zlib.decompress(data[sub_off + 8:sub_off + 8 + nbytes])
        idt, inb, idp, _ = ST.tag(buf, 0, e)
    elif dtype == 14:
        buf, idt, inb, idp = data, 14, nbytes, sub_off + 8
    else:
        return None, []
    top = []
    ST.parse_matrix(buf, idp, inb, e, "", top)
    if not top or top[0]["class"] != "uint8" or "_at" not in top[0]:
        return None, []
    dp, nb = top[0]["_at"]
    pay = buf[dp:dp + nb]
    e2 = "<" if pay[2:4] == b"IM" else ">"
    recs, pos = [], 8
    while pos + 8 <= len(pay):
        dt, n, p, pos = ST.tag(pay, pos, e2)
        if dt == 14:
            ST.parse_matrix(pay, p, n, e2, "", recs)
    return (pay, e2), recs


def names_of(data):
    """What one processed file says of its cells: the table's variable names and the decoded strings, in stored order."""
    if data[:10] == b"MATLAB 7.3":
        return {"error": "MAT-file of version 7.3, not parsed"}
    got, recs = subsystem_records(data)
    if got is None:
        return {"error": "no subsystem found"}
    pay, e = got
    strings, others = [], 0
    for r in recs:
        if r["class"] != "uint64" or "_at" not in r:
            continue
        n = 1
        for d in r["dims"]:
            n *= d
        fmt = FMT.get(r.get("storage"))
        if not 1 <= n <= MAX_WORDS or fmt is None:
            others += 1
            continue
        dp, nb = r["_at"]
        if nb != n * struct.calcsize(fmt):
            others += 1
            continue
        words = list(struct.unpack_from(e + "%d%s" % (n, fmt), pay, dp))
        dec = decode_words(words) if min(words) >= 0 else None
        if dec is None:
            others += 1
        else:
            strings.append({"array": r["path"], "words": n, "strings": dec})
    pos = [r["text"] for r in recs if r["class"] == "char" and r.get("text", "").startswith("Position_")]
    flat = [s for x in strings for s in x["strings"]]
    return {"position_names": pos, "string_arrays": strings, "uint64_not_strings": others,
            "four_names": len(strings) == 4 and len(flat) == 4, "names": flat}


def main(archive, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    entries = []
    with zipfile.ZipFile(archive) as z:
        for info in sorted(z.infolist(), key=lambda i: i.filename):
            if info.is_dir() or WANTED not in info.filename or not info.filename.lower().endswith(".mat"):
                continue
            rec = {"label": info.filename.rsplit("/", 1)[-1][:-4], "path": info.filename}
            try:
                rec.update(names_of(z.read(info)))
            except Exception as err:                  # a file the pass cannot follow is named, not guessed at
                rec["error"] = "%s: %s" % (type(err).__name__, err)
            rec.setdefault("four_names", False)
            entries.append(rec)
            print("%2d %-28s %s" % (len(entries), rec["label"], " ".join(rec["names"]) if rec["four_names"] else
                                    "NOT FOUR NAMES: " + rec.get("error", str(rec.get("names")))), flush=True)
    with open(os.path.join(out_dir, "cells_name.json"), "w", encoding="utf-8") as f:
        json.dump({"archive": os.path.basename(archive), "opened": len(entries), "entries": entries}, f, indent=1)
    with open(os.path.join(out_dir, "cells_name.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label", "position_1", "position_2", "position_3", "position_4"])
        for r in entries:
            if r["four_names"]:
                w.writerow([r["label"]] + r["names"])
    bad = [r["label"] for r in entries if not r["four_names"]]
    print("%d processed module files opened, %d with four names, %d without" % (len(entries), len(entries) - len(bad), len(bad)))
    return 1 if bad or not entries else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python -I a0_cellnames.py ARCHIVE.zip OUT_DIR")
    sys.exit(main(sys.argv[1], sys.argv[2]))
