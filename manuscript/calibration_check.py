#!/usr/bin/env python3
"""Brief 39, Part M7 (2): how often the registered paired tests reject at their nominal 5 % when the thermal term is
zero. A verification, not a registered result. Calls the registered code unchanged and nothing else:

- Stage 4's split-pair test (src/stage4/experiment.py, sim_power): n pairs of duplicates, d = -s dT + e with e drawn
  from the floor's registered log-normal shape; the paired t-test, two-sided at 5 %; here with s dT = 0.
- Stage 7's module-pair test, which Stage 8 reuses (src/stage7/s7_partC.py, v7_worker): n pairs of four-cell modules,
  one at the 0.471 K offsets and one at 0.227 K, no cell shared, Geslin floor; the paired t-test of the first-to-last
  gap differences, two-sided at 5 %; here with s = 0.

The floors are Stage 5's s5_inputs.noise() (the registered shapes, checked there against stage4_experiment.json).
Seeds are fixed here: [20261221, test, n]. Output: manuscript/calibration_check.json.
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in ("stage4", "stage5", "stage7"):
    sys.path.insert(0, os.path.join(ROOT, "src", p))
import experiment as EX4      # noqa: E402
import s5_inputs as S5        # noqa: E402
import s7_partC as S7         # noqa: E402

SEED = 20261221


def main():
    floors = S5.noise()
    out = {"what": __doc__.strip().splitlines()[0], "label": "verification, not a registered result", "seed": SEED,
           "stage4": [], "stage7_8": []}
    for name in ("Geslin", "KIT"):
        f = floors[name]
        shape = {"kind": "lognormal", "mu": f["mu"], "sigma": f["sigma"], "sd_e": f["sd_e"]}
        for n in (3, 6, 25, 128):
            n_exp = 200_000
            t0 = time.time()
            p = EX4.sim_power(n, 0.0, shape, [SEED, 4, n, 0 if name == "Geslin" else 1], n_exp=n_exp)
            out["stage4"].append({"floor": name, "pairs": n, "experiments": n_exp, "rejection_rate": p,
                                  "mc_sd": math.sqrt(p * (1 - p) / n_exp), "s": time.time() - t0})
            print("stage 4", name, n, p, flush=True)
    g = floors["Geslin"]
    for n, n_exp in ((115, 100_000), (256, 50_000), (906, 20_000), (2002, 10_000)):
        t0 = time.time()
        rej, done = S7.v7_worker((0.0, n, n_exp, [SEED, 7, n], g["mu"], g["sigma"], 24_000_000))
        p = rej / done
        out["stage7_8"].append({"floor": "Geslin", "pairs": n, "experiments": done, "rejection_rate": p,
                                "mc_sd": math.sqrt(p * (1 - p) / done), "s": time.time() - t0})
        print("stage 7/8", n, p, flush=True)
    with open(os.path.join(HERE, "calibration_check.json"), "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
