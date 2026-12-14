#!/usr/bin/env python3
"""Stage 8, Part A0: the Hall sensors' calibration files, each sensor's straight line and the scatter about it.

Reads the eight calibration files straight from the archive, in memory, and no other entry of it. Standard library
only; meant to run where the archive is:  python -I a0_calibration.py ARCHIVE.zip OUT_DIR

The calibration files are not a module test's: the registered definitions take a sensor's scatter from them and
say they may be opened whole (DECISIONS, D118 (7)). Each holds one table `Data` of nine columns (the structure
listing, D124), laid out as the processed tables are, so the table is found and its columns unpacked by
a0_processed.py's way. The data article names the files by the sensor's number, which is its location: sensors 1
to 4 are module 1's positions 1 to 4 and sensors 5 to 8 module 2's positions 1 to 4 (D126 (7)).

For each sensor, two straight lines fitted by least squares over all the samples of its file (D126 (7)): the
supplied current on the sensor's output voltage, the form the article describes, and the supplied current on the
output divided by the supply's voltage. For each: slope, intercept, the root mean square of the residuals in
amperes (the sensor's scatter of D118 (7), about the first line) and the largest residual. For each module: three
times the root sum of squares of its four sensors' scatter about the first line, D118 (7)'s tolerance.

Writes, in OUT_DIR: calibration.csv (one line a sensor) and calibration.json (the same and each column's range).
"""
import csv
import json
import math
import os
import re
import struct
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a0_cellnames as CN           # noqa: E402  (the subsystem's records)
import a0_read as RD                # noqa: E402  (Stop)
import a0_processed as PR           # noqa: E402  (the table's place in the subsystem, the storage types)

WANTED = "/2_Hall_sensors_calibration/"
NAME = re.compile(r"^H([1-8])_Calibration$")
NEED = ("Test_Times", "Step_Index", "CurrentA", "HallVoltage", "PowerSupplyVoltage", "CellTempData", "AmbientTempData")
SENSORS = 8


def read_file(data, label):
    """{column name: its values} for every column of the file's table."""
    if data[:10] == b"MATLAB 7.3":
        raise RD.Stop("%s: a MAT-file of version 7.3, not parsed" % label)
    got, recs = CN.subsystem_records(data)
    if got is None:
        raise RD.Stop("%s: no subsystem found" % label)
    pay, e = got
    names, cols = PR.find_table(recs, label)
    n = cols[0]["dims"][0]
    out = {}
    for name, c in zip(names, cols):
        fmt = PR.FMT.get(c.get("storage"))
        if c["class"] != "double" or c.get("complex") or fmt is None or "_at" not in c:
            raise RD.Stop("%s: the column %s is not a real array of class double" % (label, name))
        dp, nb = c["_at"]
        if nb != n * struct.calcsize(fmt):
            raise RD.Stop("%s: the column %s has %d bytes for %d rows" % (label, name, nb, n))
        out[name] = [float(x) for x in struct.unpack_from("%s%d%s" % (e, n, fmt), pay, dp)]
    return out


def line(x, y):
    """The least-squares line of y on x: slope, intercept, and the residuals' root mean square and largest size."""
    n = len(x)
    mx, my = math.fsum(x) / n, math.fsum(y) / n
    sxx = math.fsum((a - mx) ** 2 for a in x)
    if sxx == 0.0:
        raise RD.Stop("a line cannot be fitted: the sensor's output does not vary")
    slope = math.fsum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx
    icpt = my - slope * mx
    res = [b - (slope * a + icpt) for a, b in zip(x, y)]
    return {"slope": slope, "intercept": icpt, "rms_A": math.sqrt(math.fsum(r * r for r in res) / n),
            "largest_abs_A": max(abs(r) for r in res)}


def span(v):
    n = len(v)
    m = math.fsum(v) / n
    return {"smallest": min(v), "largest": max(v), "mean": m, "sd": math.sqrt(math.fsum((a - m) ** 2 for a in v) / n)}


def one(label, cols):
    """One sensor's record from its file's columns."""
    m = NAME.match(label)
    if not m:
        raise RD.Stop("%s: not named H<1 to 8>_Calibration" % label)
    missing = [k for k in NEED if k not in cols]
    if missing:
        raise RD.Stop("%s: column missing: %s" % (label, ", ".join(missing)))
    k = int(m.group(1))
    cur, out_v, sup = cols["CurrentA"], cols["HallVoltage"], cols["PowerSupplyVoltage"]
    if any(s == 0.0 for s in sup):
        raise RD.Stop("%s: a supply voltage of zero" % label)
    t = cols["Test_Times"]
    steps = 1 + sum(1 for a, b in zip(cols["Step_Index"], cols["Step_Index"][1:]) if a != b)
    return {"file": label, "sensor": k, "module": 1 if k <= 4 else 2, "position": k if k <= 4 else k - 4,
            "rows": len(cur), "steps": steps, "test_time_s": {"first": t[0], "last": t[-1]},
            "current_A": span(cur), "output_V": span(out_v), "supply_V": span(sup),
            "cell_C": span(cols["CellTempData"]), "ambient_C": span(cols["AmbientTempData"]),
            "columns": sorted(cols),
            "current_on_output": line(out_v, cur),
            "current_on_output_over_supply": line([a / b for a, b in zip(out_v, sup)], cur)}


def g10(x):
    return ("%d" % x) if isinstance(x, int) else ("%.10g" % x)


def main(archive, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sensors = []
    with zipfile.ZipFile(archive) as z:
        members = sorted(i.filename for i in z.infolist() if WANTED in i.filename and i.filename.lower().endswith(".mat"))
        if len(members) != SENSORS:
            raise RD.Stop("%d calibration files in the archive, %d expected" % (len(members), SENSORS))
        for m in members:
            label = m.rsplit("/", 1)[-1][:-4]
            s = one(label, read_file(z.read(m), label))
            s["member"] = m
            sensors.append(s)
            print("%s: %d rows, scatter %.6g A" % (label, s["rows"], s["current_on_output"]["rms_A"]), flush=True)
    sensors.sort(key=lambda s: s["sensor"])
    if [s["sensor"] for s in sensors] != list(range(1, SENSORS + 1)):
        raise RD.Stop("the calibration files are not those of sensors 1 to %d" % SENSORS)
    modules = {}
    for mod in (1, 2):
        mine = [s for s in sensors if s["module"] == mod]
        rss = math.sqrt(math.fsum(s["current_on_output"]["rms_A"] ** 2 for s in mine))
        modules[str(mod)] = {"sensors": [s["sensor"] for s in mine], "root_sum_of_squares_A": rss, "tolerance_A": 3.0 * rss}
    with open(os.path.join(out_dir, "calibration.json"), "w", encoding="utf-8") as f:
        json.dump({"archive": os.path.basename(archive), "sensors": sensors, "modules": modules}, f, indent=1)
    with open(os.path.join(out_dir, "calibration.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(("file", "sensor", "module", "position", "rows", "steps", "test_time_last_s", "current_min_A", "current_max_A",
                    "output_min_V", "output_max_V", "supply_mean_V", "supply_sd_V", "cell_mean_C", "ambient_mean_C",
                    "slope_A_per_V", "intercept_A", "rms_A", "largest_abs_A",
                    "ratio_slope_A", "ratio_intercept_A", "ratio_rms_A", "ratio_largest_abs_A"))
        for s in sensors:
            a, b = s["current_on_output"], s["current_on_output_over_supply"]
            w.writerow([s["file"], s["sensor"], s["module"], s["position"], s["rows"], s["steps"]] + [g10(x) for x in (
                s["test_time_s"]["last"], s["current_A"]["smallest"], s["current_A"]["largest"], s["output_V"]["smallest"],
                s["output_V"]["largest"], s["supply_V"]["mean"], s["supply_V"]["sd"], s["cell_C"]["mean"], s["ambient_C"]["mean"],
                a["slope"], a["intercept"], a["rms_A"], a["largest_abs_A"], b["slope"], b["intercept"], b["rms_A"], b["largest_abs_A"])])
    print("%d sensors read" % len(sensors))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python -I a0_calibration.py ARCHIVE.zip OUT_DIR")
    try:
        sys.exit(main(sys.argv[1], sys.argv[2]))
    except RD.Stop as err:
        print("STOP: %s" % err, file=sys.stderr)
        sys.exit(2)
