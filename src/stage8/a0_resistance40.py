#!/usr/bin/env python3
"""Stage 8, Part A0, item 6: the cell's resistance at 40 C by Stage 4's procedure, for the forecast.

Stage 4 archived the registered resistance at 35, 25 and 10 C (results/stage4_resistance.json); the dataset's
warmest ambient is 40 C. This runs Stage 4's own function (src/stage4/resistance.py, procedure, unchanged: the DFN
with the ORegan2022 set, isothermal at the ambient, 2.5 to 4.2 V, the mean of the C/2 discharge and C/2 charge
values of the time-averaged irreversible heat over I^2) at 40 C, and again at 25 C as a check: the 25 C value must
be the archived one to 1e-9 relative, or the run stops and nothing is written.

Needs PyBaMM 26.9.0.0 as requirements.txt pins it. Usage: python3 src/stage8/a0_resistance40.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
sys.path.insert(0, SRC)
sys.path.insert(0, os.path.join(SRC, "stage4"))
import resistance as S4R            # noqa: E402  (Stage 4's procedure, unchanged)


def main():
    archived = float(json.load(open(os.path.join(ROOT, "results", "stage4_resistance.json")))["R_used_ohm"]["25"])
    again = S4R.procedure(25.0)["registered"]["R_DC_ohm"]
    if abs(again - archived) > 1e-9 * archived:
        raise SystemExit(f"25 C does not reproduce: {again!r} against the archived {archived!r}; nothing written")
    doc = S4R.procedure(40.0)
    S4R.LR.T_K = 35.0 + 273.15                                       # restore Stage 1's value
    doc["check_25C"] = {"rerun_ohm": again, "archived_ohm": archived, "difference_ohm": again - archived}
    with open(os.path.join(ROOT, "results", "stage8_a0_resistance40.json"), "w") as f:
        json.dump(doc, f, indent=1)
    print(f"40 C: R = {doc['registered']['R_DC_ohm']:.12g} ohm; 25 C rerun minus archived {again - archived:.3e} ohm")


if __name__ == "__main__":
    main()
