#!/usr/bin/env python3
"""A self-check of this checker's own statistical functions against the study's registered ones, on a few inputs.

The registered analysis functions this checker re-implements are the paired-t sample size of Stage 4
(src/stage4/experiment.py: lognormal_shape, power_t, n_required) and Stage 5's detectable lever
(src/stage5/s5_power.py: detectable_calc). They are imported here only, in this separate script, never by ind7.py;
ind7.py uses this checker's own ind7_stats.py throughout. The study's power comes from scipy's noncentral t, this
checker's from a quadrature over the chi distribution of the standard deviation, so agreement is a check of both.

Usage: python3 -I verification/stage7/independent/ind7_selfcheck.py [--out FILE.json]
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ind7_common as CM          # noqa: E402
import ind7_stats as ST          # noqa: E402

for p in (os.path.join(CM.ROOT, "src", "stage4"), os.path.join(CM.ROOT, "src", "stage5")):
    if p not in sys.path:
        sys.path.append(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    import experiment as EX4        # noqa: E402  src/stage4/experiment.py, unchanged
    import s5_power as P5           # noqa: E402  src/stage5/s5_power.py, unchanged
    rows = []
    fl = CM.read_floors()
    # (1) the log-normal shape of D61
    for name, f in fl.items():
        mine = ST.lognormal_shape(f["mean"], f["p95"])
        theirs = EX4.lognormal_shape(f["mean"], f["p95"])
        for k in ("mu", "sigma", "sd_e"):
            rows.append({"what": f"lognormal_shape {name} {k}", "mine": mine[k], "study": theirs[k],
                         "rel_diff": (mine[k] - theirs[k]) / abs(theirs[k])})
    # (2) the power of the paired t-test
    for n in (2, 3, 5, 12, 40, 500):
        for delta, sd in ((0.02, 0.0445), (0.1, 0.1041), (0.5, 0.0445)):
            mine = ST.power_n(n, delta, sd)
            theirs = EX4.power_t(n, delta, sd)
            rows.append({"what": f"power n = {n}, delta = {delta}, sd = {sd}", "mine": mine, "study": theirs,
                         "rel_diff": (mine - theirs) / abs(theirs)})
    # (3) the sample size
    for delta, sd in ((0.02, 0.0445), (0.0026, 0.0445), (0.00024924664616124415, 0.0562), (0.1, 0.1041)):
        mine = ST.n_required(delta, sd)
        theirs = EX4.n_required(delta, sd)
        rows.append({"what": f"n_required delta = {delta}, sd = {sd}", "mine": mine, "study": theirs,
                     "rel_diff": 0.0 if mine == theirs else (mine - theirs) / theirs})
    # (4) Stage 5's detectable lever at the three held-apart packs' dT
    dT = np.array([25.0, 25.0, 12.5])
    rms = math.sqrt(float(dT @ dT) / 3.0)
    for name, f in fl.items():
        sd = ST.lognormal_shape(f["mean"], f["p95"])["sd_e"]
        mine = ST.detectable_within(sd, dT, 2)
        theirs = P5.detectable_calc(3, rms, sd)
        rows.append({"what": f"detectable within-pack |s| ({name} floor, Stage 5's calculation)", "mine": mine,
                     "study": theirs, "rel_diff": (mine - theirs) / theirs})
    # (5) the A0 power table of results/stage7_a0_power.json, which the study computed before any outcome
    a0 = json.load(open(CM.path("results/stage7_a0_power.json")))
    for name in ("Geslin", "KIT"):
        sd = ST.lognormal_shape(fl[name]["mean"], fl[name]["p95"])["sd_e"]
        t = a0["floors"][name]
        for dTb in (12.5, 25.0):
            rows.append({"what": f"A0 between-pack |s| at {dTb} K, t(3) ({name})",
                         "mine": ST.detectable_between(sd, dTb, 3), "study": t["between"]["dT_%g" % dTb]["t_df3"],
                         "rel_diff": (ST.detectable_between(sd, dTb, 3) - t["between"]["dT_%g" % dTb]["t_df3"]) /
                                     t["between"]["dT_%g" % dTb]["t_df3"]})
            rows.append({"what": f"A0 between-pack |s| at {dTb} K, normal ({name})",
                         "mine": ST.detectable_between(sd, dTb, math.inf), "study": t["between"]["dT_%g" % dTb]["normal"],
                         "rel_diff": (ST.detectable_between(sd, dTb, math.inf) - t["between"]["dT_%g" % dTb]["normal"]) /
                                     t["between"]["dT_%g" % dTb]["normal"]})
        for key, df in (("stage5_calc_df2", 2), ("t_df3", 3), ("normal", math.inf)):
            mine = ST.detectable_within(sd, dT, df)
            rows.append({"what": f"A0 within-pack |s| {key} ({name})", "mine": mine, "study": t["within"][key],
                         "rel_diff": (mine - t["within"][key]) / t["within"][key]})
        for key, df in (("t_df2", 2), ("t_df3", 3), ("normal", math.inf)):
            mine = ST.nc_needed(df)
            rows.append({"what": f"A0 noncentrality needed, {key}", "mine": mine,
                         "study": a0["designs"]["nc_needed"][key],
                         "rel_diff": (mine - a0["designs"]["nc_needed"][key]) / a0["designs"]["nc_needed"][key]})
    worst = max(rows, key=lambda r: abs(r["rel_diff"]))
    doc = {"what": "this checker's own statistical functions against the study's registered ones",
           "rows": rows, "largest_abs_rel_diff": abs(worst["rel_diff"]), "largest_at": worst["what"],
           "pass_1e-9": abs(worst["rel_diff"]) < 1e-9}
    for r in rows:
        print(f"{r['what']:62s} mine {r['mine']!r:24s} study {r['study']!r:24s} rel {r['rel_diff']:+.3e}")
    print(f"\nlargest relative difference {doc['largest_abs_rel_diff']:.3e} at {doc['largest_at']}")
    if a.out:
        json.dump(doc, open(a.out, "w"), indent=1)
    return 0 if doc["pass_1e-9"] else 1


if __name__ == "__main__":
    sys.exit(main())
