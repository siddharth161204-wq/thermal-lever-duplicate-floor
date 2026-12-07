"""Check src/stage7/a0_matlist.py on made-up MAT-files with a known layout.

Writes MATLAB 5.0 files with scipy.io.savemat, compressed and not, holding
the kinds of array the Naylor Marlow et al. archive uses (nested structs of
numeric matrices, char labels, cells, logicals, empties, integers, a complex
and a sparse array), and checks that the lister finds every path with its
class and dimensions, that it agrees with scipy.io.whosmat at the top level,
and that a planted sentinel value never appears in its output.
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import scipy.io as sio
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
LISTER = os.path.join(HERE, "..", "src", "stage7", "a0_matlist.py")
SENTINEL = 31415.9265


def make(path, compress):
    pack = {"throughput_tot_cumsum": np.full((2001, 4), SENTINEL),
            "throughput_dch": np.arange(12.0).reshape(3, 4),
            "label": "Pack_1_06_20"}
    data = {
        "Ah_Throughput": {"Pack_1_06_20": pack, "Pack_2_08_19": pack},
        "names": np.array(["B1106", "B1120"], dtype=object),
        "flag": np.array([[True, False]]),
        "count": np.int32(7),
        "z": np.array([1 + 2j, 3 - 1j]),
        "sp": sp.csc_matrix(np.eye(4)),
        "empty": np.zeros((0, 3)),
        "cellmix": np.array([np.ones((2, 2)), "abc"], dtype=object),
    }
    sio.savemat(path, data, do_compression=compress, oned_as="column")


def main():
    ok = True
    with tempfile.TemporaryDirectory() as d:
        for compress in (True, False):
            fn = os.path.join(d, "synthetic_%d.mat" % compress)
            make(fn, compress)
            res = subprocess.run([sys.executable, "-I", LISTER, fn],
                                 capture_output=True, text=True, check=True)
            out = json.loads(res.stdout)[0]
            arrays = {a["path"]: a for v in out["variables"] for a in v["arrays"]}
            want = {
                "Ah_Throughput": ("struct", [1, 1]),
                "Ah_Throughput.Pack_1_06_20": ("struct", [1, 1]),
                "Ah_Throughput.Pack_1_06_20.throughput_tot_cumsum": ("double", [2001, 4]),
                "Ah_Throughput.Pack_2_08_19.throughput_dch": ("double", [3, 4]),
                "Ah_Throughput.Pack_1_06_20.label": ("char", [1, 12]),
                "names": ("cell", [2, 1]),
                "names{1}": ("char", [1, 5]),
                "flag": ("uint8", [1, 2]),
                "count": ("int32", [1, 1]),
                "z": ("double", [2, 1]),
                "sp": ("sparse", [4, 4]),
                "empty": ("double", [0, 3]),
                "cellmix{2}": ("char", [1, 3]),
            }
            for p, (cls, dims) in want.items():
                a = arrays.get(p)
                good = a is not None and a["class"] == cls and a["dims"] == dims
                ok &= good
                print("%-5s compress=%d %-55s %s" % ("ok" if good else "FAIL", compress, p,
                                                     (a["class"], a["dims"]) if a else None))
            good = arrays["flag"].get("logical") is True and arrays["z"].get("complex") is True
            ok &= good
            print("%-5s compress=%d logical and complex flags" % ("ok" if good else "FAIL", compress))
            good = arrays["Ah_Throughput.Pack_1_06_20.label"]["text"] == "Pack_1_06_20" \
                and arrays["names{2}"]["text"] == "B1120"
            ok &= good
            print("%-5s compress=%d char labels decoded" % ("ok" if good else "FAIL", compress))
            good = arrays["Ah_Throughput.Pack_1_06_20.throughput_tot_cumsum"]["data_bytes"] == 2001 * 4 * 8
            ok &= good
            print("%-5s compress=%d data bytes counted, not read" % ("ok" if good else "FAIL", compress))
            good = "31415" not in res.stdout
            ok &= good
            print("%-5s compress=%d sentinel value absent from the output" % ("ok" if good else "FAIL", compress))
            who = {n: (list(s), c) for n, s, c in sio.whosmat(fn)}
            top = {v["name"]: (v["arrays"][0]["dims"], v["arrays"][0]["class"]) for v in out["variables"]}
            for n, (s, c) in who.items():
                cls_map = {"logical": "uint8"}
                good = n in top and top[n][0] == s and top[n][1] == cls_map.get(c, c)
                ok &= good
                print("%-5s compress=%d whosmat %-10s %s %s / lister %s" % ("ok" if good else "FAIL", compress, n, s, c, top.get(n)))
    print("ALL PASS" if ok else "SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
