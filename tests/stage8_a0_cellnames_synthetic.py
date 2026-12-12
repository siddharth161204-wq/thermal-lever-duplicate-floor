"""Check src/stage8/a0_cellnames.py and src/stage8/a0_cellnames_check.py on a made-up archive.

The structure listing found that each processed file's `Cells_name` is a MATLAB table of four variables whose
values are string objects, kept in the file's subsystem as small uint64 arrays. This check writes such files with
the standard library, from the layout a saved string is understood to have (a version word 1, the number of
dimensions, the dimensions, each string's length, then the characters as UTF-16 packed into the remaining words),
so it is a check against that understanding, not against MATLAB. Planted values stand in every cell-temperature
and branch-current column of the made-up tables; none may appear in any output.

Checks: the four names of each processed module file are returned in their stored order; a small uint64 array
that is not a string is named as such and its words are not written; no other entry of the archive is opened;
a file without four names makes the run end with exit code 1 and is flagged; the comparison with the data
article's Table 5 counts agreements, names disagreements and applies the rule on test 32 both ways.
"""
import csv
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "src", "stage8"))
import stage8_a0_synthetic as SY           # noqa: E402  (the small MAT-file writer and the planted values)
import a0_cellnames as CN                  # noqa: E402
import a0_cellnames_check as CK            # noqa: E402

SCRIPT = os.path.join(HERE, "..", "src", "stage8", "a0_cellnames.py")
ok = True


def check(name, good, detail=""):
    global ok
    ok &= bool(good)
    print("%-5s %s %s" % ("ok" if good else "FAIL", name, detail))


def string_words(texts, dims=None):
    """A saved string array as uint64 words."""
    dims = dims or [1, len(texts)]
    raw = b"".join(t.encode("utf-16-le") for t in texts)
    raw += b"\0" * ((8 - len(raw) % 8) % 8)
    return [1, len(dims)] + dims + [len(t) for t in texts] + list(struct.unpack("<%dQ" % (len(raw) // 8), raw))


def u64(words):
    return SY.matrix(15, "", [1, len(words)], SY.el(13, struct.pack("<%dQ" % len(words), *words)))


def processed(names, n=12, decoy=True):
    """A processed module file: the table Data (fifteen columns, planted values) and the table Cells_name."""
    cols = ["Test_Times", "Step_Times", "Step_Index", "Cycle_Index", "VoltageV", "CurrentA",
            "TemperatureC_Cell_1", "TemperatureC_Cell_2", "TemperatureC_Cell_3", "TemperatureC_Cell_4",
            "Ambient_TemperatureC", "CurrentA_Cell_1", "CurrentA_Cell_2", "CurrentA_Cell_3", "CurrentA_Cell_4"]
    data = []
    for c in cols:
        if "TemperatureC_Cell" in c:
            v = [SY.T_SENT[int(c[-1]) - 1]] * n
        elif "CurrentA_Cell" in c:
            v = [SY.I_SENT[int(c[-1]) - 1]] * n
        else:
            v = [float(i) for i in range(n)]
        data.append(SY.dbl("", n, 1, v))
    heap = b"table\0data\0varnames\0string\0any\0"
    heap += b"\0" * ((8 - (40 + len(heap)) % 8) % 8)
    meta = struct.pack("<II", 4, 5) + struct.pack("<8I", *([40 + len(heap)] * 8)) + heap
    items = [SY.u8("", meta), SY.matrix(6, "", [0, 0], SY.el(9, b"")),
             SY.cell("", [1, 15], data), SY.cell("", [1, 15], [SY.char("", c) for c in cols])]
    if decoy:
        items.append(u64([7, 2, 1, 1, 2, 0x0041004100410041]))          # six words, not a string (first word not 1)
        items.append(u64([int(SY.T_SENT[0]), 3, 5]))                      # too short to be one
    items += [u64(string_words([t])) for t in names]
    items.append(SY.cell("", [1, 4], [SY.char("", "Position_%d" % i) for i in (1, 2, 3, 4)]))
    fw = SY.opaque("", "FileWrapper__", SY.cell("", [len(items), 1], items))
    return SY.mat_file([SY.ref("Data", 1), SY.ref("Cells_name", 2)], SY.struct_("", {"MCOS": fw}))


P = SY.LONG + "3_Module_level_experiments/Processed_data/"
FILES = {"NMC_cells/Unaged/R_1/T_25/M2_NMC_Unaged_R1_T25.mat": ["P20", "P11", "P17", "Y1"],
         "NMC_cells/Aged/R_0/T_25/M1_NMC_Aged_R0_T25.mat": ["P4", "P6", "P2", "Y1"],
         "Mixed_cells/Aged/R_0/T_25/M1_Mixed_Aged_R0_T25.mat": ["F18", "GS3", "P10", "Y1"]}


def build(path, files=FILES):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for k, names in files.items():
            zf.writestr(P + k, processed(names))
        # entries the pass must not open: unreadable on purpose, so opening one would end the run with an error
        zf.writestr(SY.LONG + "3_Module_level_experiments/Raw_data/NMC_cells/Unaged/R_1/T_25/M2_NMC_Unaged_R1_T25.xlsx", b"not a zip")
        zf.writestr(SY.LONG + "1_Single_cell_characterisation/NMC_cells/OCV/OCVDis_P14.mat", b"not a MAT-file")
        zf.writestr(SY.LONG + "2_Hall_sensors_calibration/H1.mat", b"not a MAT-file")


def run(*args):
    return subprocess.run([sys.executable, "-I", SCRIPT] + list(args), capture_output=True, text=True)


def main():
    # ---------------- the decoding of one array's words
    check("1 one short string", CN.decode_words(string_words(["Y1"])) == ["Y1"])
    check("1 six words for a name of three letters, as the listing found", len(string_words(["P20"])) == 6)
    check("1 a string of five letters takes two words of characters", CN.decode_words(string_words(["LONG1"])) == ["LONG1"])
    check("1 an array of two strings", CN.decode_words(string_words(["ab", "cde"])) == ["ab", "cde"])
    check("1 first word not 1: not a string", CN.decode_words([7, 2, 1, 1, 2, 0x0041004100410041]) is None)
    check("1 too few words: not a string", CN.decode_words([1, 2, 1]) is None)
    check("1 lengths that pass the words there are: not a string", CN.decode_words([1, 2, 1, 1, 9, 0x41]) is None)
    check("1 characters that are not printable ASCII: not a string", CN.decode_words([1, 2, 1, 1, 2, 0x00010002]) is None)
    with tempfile.TemporaryDirectory() as d:
        # ---------------- the pass over a made-up archive
        zp = os.path.join(d, "archive.zip")
        build(zp)
        out = os.path.join(d, "names")
        r = run(zp, out)
        check("2 the pass runs and ends with exit code 0", r.returncode == 0, r.stderr[-300:] + r.stdout[-200:])
        rows = list(csv.DictReader(open(os.path.join(out, "cells_name.csv"), newline="")))
        got = {x["label"]: [x["position_1"], x["position_2"], x["position_3"], x["position_4"]] for x in rows}
        want = {os.path.basename(k)[:-4]: v for k, v in FILES.items()}
        check("2 the four names of each processed file, in their stored order", got == want, str(got))
        J = json.load(open(os.path.join(out, "cells_name.json")))
        e = [x for x in J["entries"] if x["label"] == "M2_NMC_Unaged_R1_T25"][0]
        check("2 only the processed module files are opened", J["opened"] == 3 and len(J["entries"]) == 3, str(J["opened"]))
        check("2 the table's variable names are read", e["position_names"] == ["Position_1", "Position_2", "Position_3", "Position_4"],
              str(e["position_names"]))
        check("2 two small uint64 arrays that are not strings are counted, their words not written",
              e["uint64_not_strings"] == 2 and "0x" not in json.dumps(J) and str(0x0041004100410041) not in json.dumps(J),
              str(e["uint64_not_strings"]))
        check("2 no planted value in any output", SY.no_sentinel(out) == [], str(SY.no_sentinel(out)[:3]))
        # ---------------- a file without four names
        zp2 = os.path.join(d, "archive2.zip")
        bad = dict(FILES)
        bad["NCA_cells/Unaged/R_0/T_25/M1_NCA_Unaged_R0_T25.mat"] = ["F7", "F14", "F15"]
        build(zp2, bad)
        out2 = os.path.join(d, "names2")
        r2 = run(zp2, out2)
        J2 = json.load(open(os.path.join(out2, "cells_name.json")))
        flagged = [x["label"] for x in J2["entries"] if not x["four_names"]]
        check("3 a file with three names: exit code 1, the file flagged, the others still written",
              r2.returncode == 1 and flagged == ["M1_NCA_Unaged_R0_T25"] and
              len(list(csv.DictReader(open(os.path.join(out2, "cells_name.csv"), newline="")))) == 3, "%s %s" % (r2.returncode, flagged))
        # ---------------- the comparison with Table 5
        t5 = os.path.join(d, "t5.csv")
        with open(t5, "w", newline="") as f:
            f.write("# made up\n")
            w = csv.writer(f)
            w.writerow("test_no,module_no,chemistry,ageing,r_int_mohm,temp_c,pos1,pos2,pos3,pos4,link_label".split(","))
            w.writerow([32, 2, "NMC", "Unaged", 1, 25, "P20", "P11", "P17", "Y1", "M2_NMC_UNAGED_1_25"])
            w.writerow([3, 1, "NMC", "Aged", 0, 25, "P4", "P6", "P2", "Y1", "M1_NMC_AGED_0_25"])
            w.writerow([2, 1, "Mixed", "Aged", 0, 25, "F18", "P10", "GS3", "Y1", "M1_Mixed_AGED_0_25"])
            w.writerow([1, 1, "NCA", "Unaged", 0, 25, "F7", "F14", "F15", "F3", "M1_NCA_UNAGED_0_25"])
        res = CK.compare(os.path.join(out, "cells_name.csv"), t5)
        check("4 agreements, a disagreement named by test and position, a test with no file named",
              res["tests_in_table"] == 4 and res["files_with_names"] == 3 and res["agree"] == 2 and
              [(x["test_no"], x["positions_that_differ"]) for x in res["disagree"]] == [(2, [2, 3])] and
              res["no_file_for_test"] == [1], json.dumps(res)[:300])
        check("4 test 32: the file names Y1 in position 4, so it is read as aged, 26 against 28",
              res["test_32"]["file_names_its_cells"] and res["test_32"]["position_4"] == "Y1" and
              res["test_32"]["registered_reading"] == "aged" and res["test_32"]["factorial"] == "26 unaged and 28 aged")
        raw = open(os.path.join(out, "cells_name.csv"), "rb").read()
        check("4 the names file's size and SHA-256 are written beside the comparison",
              res.get("names_file") == {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
              str(res.get("names_file")))
        alt = os.path.join(d, "alt.csv")
        txt = open(os.path.join(out, "cells_name.csv")).read().replace("P20,P11,P17,Y1", "P20,P11,P17,P5")
        open(alt, "w").write(txt)
        res2 = CK.compare(alt, t5)
        check("4 test 32 with a fresh cell in position 4: unaged, 27 and 27, and the table's row disagrees",
              res2["test_32"]["registered_reading"] == "unaged" and res2["test_32"]["factorial"] == "27 unaged and 27 aged" and
              32 in [x["test_no"] for x in res2["disagree"]])
        none = os.path.join(d, "none.csv")
        open(none, "w").write("\n".join(l for l in txt.splitlines() if "M2_NMC_Unaged_R1_T25" not in l) + "\n")
        res3 = CK.compare(none, t5)
        check("4 test 32 with no names in its file: it keeps its label, unaged",
              not res3["test_32"]["file_names_its_cells"] and res3["test_32"]["registered_reading"] == "unaged")
    print("ALL OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
