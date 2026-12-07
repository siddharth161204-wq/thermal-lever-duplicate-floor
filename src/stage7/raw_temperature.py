#!/usr/bin/env python3
"""Stage 7, post hoc (DECISIONS.md D114): the channels named as temperatures in the raw archive.

The raw archive (Raw_Data.zip of doi.org/10.5281/zenodo.10207731) was read after every outcome
of Stage 7 was opened; what it gives enters beside the set points only, never in a scored result
(D102 (6), D113 (6)).

What is read, and what is not:
- From each of the 96 pack-cycling exports of the cycler,
  Raw_Data/Data/Pack/<pack folder>/Cycling_Data/NN_..._Cycling_<from>_<to>_Cyc_....txt,
  only the time (~Time[s]) and the fields whose header names a temperature (T1[...] and, where
  the export has it, T_2[...]) are converted; no other field of a row is converted or kept.
  The header lines (the test's name, the battery serial, the test channel, the start) are kept.
- The TC-08 files (Raw_Data/Data/Pack/Pico/) are not opened: their header names 18 channels,
  each in mV, which the authors' code (Pack_Import_and_Synchronise.m) calls shunts, three per pack.
- The earlier copy in Cycling_Data/Prior_Synchro/ is not read.

Per member and channel it records the rows, the range, the time-weighted mean (trapezoidal in
~Time[s], every value as logged), a histogram of the values, and beside them the same mean with
the values below 0 C left out (no part of the rig was below 0 C: the chiller's water was at 15 C).

Standard library only. Python's zipfile lists the archive but cannot inflate its Deflate64
members, so each member is streamed through Info-ZIP's `unzip -p`.

Usage:
  python3 -I raw_temperature.py extract ZIP OUTDIR [PACK_FOLDER ...]
      one JSON per member in OUTDIR; members already done are skipped
  python3 -I raw_temperature.py collect OUTDIR SETPOINTS_CSV RESULTS_CSV SUMMARY_JSON
"""
import csv
import json
import os
import re
import subprocess
import sys
import zipfile

MEMBER_RE = re.compile(
    r"^Raw_Data/Data/Pack/(Pack_\d_\d\d_\d\d)/Cycling_Data/(\d\d)_1S2P_Deg_"
    r"(P\d_\d_\d_\d{4}_\d{4}_CH\d\d)_Cycling_(\d+)_(\d+)_Cyc_[^/]*\.txt$")
TEMP_RE = re.compile(r"^(T1|T_2)\[")


def members(zip_path, packs=None):
    """The 96 pack-cycling exports, by the names in the archive's central directory."""
    out = []
    for name in zipfile.ZipFile(zip_path).namelist():
        m = MEMBER_RE.match(name)
        if m and (not packs or m.group(1) in packs):
            out.append((name, m))
    return sorted(out, key=lambda x: (x[1].group(1), int(x[1].group(2))))


def read_member(zip_path, name):
    """Stream one export; convert only the time and the temperature-named fields."""
    proc = subprocess.Popen(["unzip", "-p", zip_path, name], stdout=subprocess.PIPE)
    meta = {}
    idx = None
    names = None
    acc = {}
    rows = 0
    t_prev = None
    nonincreasing = 0
    for raw in proc.stdout:
        line = raw.decode("latin-1").rstrip("\r\n")
        if idx is None:
            if line.startswith("~Time"):
                names = line.split(",")
                idx = {names[i].split("[")[0]: i for i in range(len(names))
                       if TEMP_RE.match(names[i])}
                acc = {k: {"n": 0, "bad": 0, "min": None, "max": None, "sum": 0.0,
                           "tw": 0.0, "span": 0.0, "last": None,
                           "below0": 0, "tw0": 0.0, "span0": 0.0, "last0": None,
                           "hist": {}}
                       for k in idx}
            elif line.startswith("~") and ":" in line:
                key, _, val = line[1:].partition(":")
                if key.strip() in ("Name of Test", "Battery serial", "Testchannel",
                                   "Start of Test", "End of Test"):
                    meta[key.strip()] = val.strip()
            continue
        if not line or line.startswith("~"):
            continue
        f = line.split(",")
        t = float(f[0])
        if t_prev is not None and t <= t_prev:
            nonincreasing += 1
        for k, i in idx.items():
            a = acc[k]
            try:
                v = float(f[i])
            except (ValueError, IndexError):
                a["bad"] += 1
                continue
            a["n"] += 1
            a["sum"] += v
            a["min"] = v if a["min"] is None else min(a["min"], v)
            a["max"] = v if a["max"] is None else max(a["max"], v)
            if a["last"] is not None:
                t0, v0 = a["last"]
                dt = t - t0
                if dt > 0:
                    a["tw"] += 0.5 * (v + v0) * dt
                    a["span"] += dt
            a["last"] = (t, v)
            key = round(v, 3)
            a["hist"][key] = a["hist"].get(key, 0) + 1
            # beside: the same mean with the values below 0 C left out (no part of the rig was
            # below 0 C; such values are the logger's, not a temperature)
            if v < 0.0:
                a["below0"] += 1
                continue
            if a["last0"] is not None:
                t0, v0 = a["last0"]
                dt = t - t0
                if dt > 0:
                    a["tw0"] += 0.5 * (v + v0) * dt
                    a["span0"] += dt
            a["last0"] = (t, v)
        t_prev = t
        rows += 1
    proc.stdout.close()
    if proc.wait() != 0:
        raise RuntimeError("unzip failed on " + name)
    ch = {}
    for k, a in acc.items():
        ch[k] = {"values": a["n"], "unreadable": a["bad"], "min_C": a["min"], "max_C": a["max"],
                 "mean_rows_C": a["sum"] / a["n"] if a["n"] else None,
                 "mean_time_weighted_C": a["tw"] / a["span"] if a["span"] > 0 else None,
                 "span_s": a["span"], "values_below_0C": a["below0"],
                 "mean_time_weighted_without_below_0C_C": a["tw0"] / a["span0"] if a["span0"] > 0 else None,
                 "span_without_below_0C_s": a["span0"],
                 "histogram": sorted([v, n] for v, n in a["hist"].items())}
    return {"header_names": names, "metadata": meta, "rows": rows,
            "time_steps_not_increasing": nonincreasing, "channels": ch}


def extract(zip_path, outdir, packs):
    os.makedirs(outdir, exist_ok=True)
    for name, m in members(zip_path, packs):
        out = os.path.join(outdir, "%s_%s.json" % (m.group(1), m.group(2)))
        if os.path.exists(out):
            continue
        res = read_member(zip_path, name)
        res.update({"member": name, "pack_folder": m.group(1), "interval": int(m.group(2)),
                    "serial_in_name": m.group(3), "cycles_from": int(m.group(4)),
                    "cycles_to": int(m.group(5))})
        tmp = out + ".part"
        with open(tmp, "w") as fo:
            json.dump(res, fo, indent=1)
        os.replace(tmp, out)
        print(out, res["rows"], {k: round(v["mean_time_weighted_C"], 3)
                                 for k, v in res["channels"].items()}, flush=True)


def median_of(hist):
    """The median of the logged values (each row once), from [value, count] pairs in value order."""
    total = sum(n for _, n in hist)
    lo, hi = (total - 1) // 2, total // 2
    seen, out = 0, []
    for v, n in hist:
        for want in (lo, hi):
            if seen <= want < seen + n and len(out) < 2:
                out.append(v)
        seen += n
    return 0.5 * (out[0] + out[-1])


def collect(outdir, setpoints_csv, results_csv, summary_json):
    recs = []
    for fn in sorted(os.listdir(outdir)):
        if fn.endswith(".json"):
            with open(os.path.join(outdir, fn)) as f:
                recs.append(json.load(f))
    sp = list(csv.DictReader(open(setpoints_csv)))
    by_folder = {}
    for r in sp:
        by_folder.setdefault(r["pack_folder"], {})[r["position"]] = r
    rows = []
    for r in sorted(recs, key=lambda r: (r["pack_folder"], r["interval"])):
        cells = r["serial_in_name"].split("_")[3:5]
        b1, b2 = by_folder[r["pack_folder"]]["B1"], by_folder[r["pack_folder"]]["B2"]
        assert [b1["cell"], b2["cell"]] == ["B" + c for c in cells], r["member"]
        for k, c in sorted(r["channels"].items()):
            rows.append({"pack": b1["pack"], "pack_folder": r["pack_folder"],
                         "test_channel": r["metadata"].get("Testchannel", ""),
                         "interval": r["interval"], "cycles": "%d to %d" % (r["cycles_from"], r["cycles_to"]),
                         "start_of_test": r["metadata"].get("Start of Test", ""),
                         "channel": k, "rows": r["rows"], "values": c["values"],
                         "unreadable": c["unreadable"],
                         "time_steps_not_increasing": r["time_steps_not_increasing"],
                         "span_h": c["span_s"] / 3600.0,
                         "mean_time_weighted_C": c["mean_time_weighted_C"],
                         "mean_rows_C": c["mean_rows_C"], "min_C": c["min_C"], "max_C": c["max_C"],
                         "values_below_0C": c["values_below_0C"],
                         "mean_time_weighted_without_below_0C_C": c["mean_time_weighted_without_below_0C_C"],
                         "span_without_below_0C_h": c["span_without_below_0C_s"] / 3600.0,
                         "median_rows_C": median_of(c["histogram"]),
                         "set_point_B1_C": float(b1["set_point_C"]),
                         "set_point_B2_C": float(b2["set_point_C"])})
    with open(results_csv, "w", newline="") as fo:
        w = csv.DictWriter(fo, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    # per pack and channel: the whole cycling, each interval weighted by its span
    summ = {"members_read": len(recs), "packs": {}}
    for folder in sorted(by_folder):
        b1, b2 = by_folder[folder]["B1"], by_folder[folder]["B2"]
        pk = {"pack": b1["pack"], "B1": b1["cell"], "B2": b2["cell"],
              "set_point_B1_C": float(b1["set_point_C"]), "set_point_B2_C": float(b2["set_point_C"]),
              "channels": {}}
        for k in ("T1", "T_2"):
            rr = [x for x in rows if x["pack_folder"] == folder and x["channel"] == k]
            if not rr:
                continue
            span = sum(x["span_h"] for x in rr)
            mean = sum(x["mean_time_weighted_C"] * x["span_h"] for x in rr) / span
            span0 = sum(x["span_without_below_0C_h"] for x in rr)
            mean0 = sum(x["mean_time_weighted_without_below_0C_C"] * x["span_without_below_0C_h"]
                        for x in rr) / span0
            hist = {}
            for r in recs:
                if r["pack_folder"] == folder and k in r["channels"]:
                    for v, n in r["channels"][k]["histogram"]:
                        hist[v] = hist.get(v, 0) + n
            pk["channels"][k] = {
                "intervals": len(rr), "span_h": span, "mean_time_weighted_C": mean,
                "values": sum(x["values"] for x in rr),
                "values_below_0C": sum(x["values_below_0C"] for x in rr),
                "mean_time_weighted_without_below_0C_C": mean0,
                "median_rows_C": median_of(sorted([v, n] for v, n in hist.items())),
                "interval_means_lowest_C": min(x["mean_time_weighted_C"] for x in rr),
                "interval_means_highest_C": max(x["mean_time_weighted_C"] for x in rr),
                "min_C": min(x["min_C"] for x in rr), "max_C": max(x["max_C"] for x in rr),
                "mean_minus_set_point_B1_K": mean - float(b1["set_point_C"]),
                "mean_minus_set_point_B2_K": mean - float(b2["set_point_C"])}
        summ["packs"][b1["pack"]] = pk
    # where an export also carries T_2, find the pack whose T1 it repeats, interval by interval
    t1 = {(x["pack"], x["interval"]): x for x in rows if x["channel"] == "T1"}
    for x in rows:
        if x["channel"] != "T_2":
            continue
        best = None
        for (p, i), y in t1.items():
            if i != x["interval"]:
                continue
            d = abs(y["mean_time_weighted_C"] - x["mean_time_weighted_C"])
            dm = max(abs(y["min_C"] - x["min_C"]), abs(y["max_C"] - x["max_C"]))
            if best is None or d < best[1]:
                best = (p, d, dm)
        summ.setdefault("T_2", []).append({"pack": x["pack"], "interval": x["interval"],
                                           "nearest_T1_pack": best[0],
                                           "abs_difference_of_means_K": best[1],
                                           "largest_difference_of_min_or_max_K": best[2]})
    with open(summary_json, "w") as fo:
        json.dump(summ, fo, indent=1)
    print(json.dumps({p: {k: round(v["mean_time_weighted_C"], 3) for k, v in d["channels"].items()}
                      for p, d in summ["packs"].items()}, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "extract":
        extract(sys.argv[2], sys.argv[3], set(sys.argv[4:]))
    elif sys.argv[1] == "collect":
        collect(*sys.argv[2:6])
    else:
        sys.exit(__doc__)
