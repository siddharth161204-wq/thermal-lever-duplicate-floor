#!/usr/bin/env python3
"""Stage 7: when each commit of the stage was made and when GitHub received it (README, Stage 7; D113 (5)).

The push times are GitHub's own record of the branch's activity, read through its REST API
(GET /repos/{owner}/{repo}/activity?ref=refs/heads/stage7, which lists each push with its time, the commit before and
the commit after); the commit times are git's. Writes verification/stage7/push_times.json, which
src/stage7/s7_paper.py reads. Needs `gh` (signed in) and network access; the record it writes is kept, so later runs of
s7_paper.py need neither.

Usage: python3 -I verification/stage7/push_times.py
"""
import json
import os
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REPO = "siddharth161204-wq/thermal-lever-duplicate-floor"
BRANCH = "stage7"
COMMITS = {
    "a0": "3a2bb7d",
    "predictions": "bb51f42",
    "checker_frozen": "f872de7",
    "main_code": "dc55b34",
    "d111": "56b7e55",
}


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True, check=True).stdout.strip()


def main():
    api = f"repos/{REPO}/activity?ref=refs/heads/{BRANCH}&per_page=100"
    raw = subprocess.run(["gh", "api", api], capture_output=True, text=True, check=True).stdout
    acts = [{"time": a["timestamp"], "type": a["activity_type"], "before": a["before"], "after": a["after"]}
            for a in json.loads(raw)]
    out = {"what": "Stage 7: commit times (git) and push times (GitHub's activity record of the branch)",
           "read_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "api": "GET /" + api,
           "activity": acts, "commits": {}}
    for name, short in COMMITS.items():
        full, ctime = git("show", "-s", "--format=%H %cI", short).split()
        pushed = [a for a in acts if a["after"] == full]
        out["commits"][name] = {"short": short, "sha": full, "committed_utc": ctime,
                                "pushed_utc": pushed[0]["time"] if pushed else None,
                                "push_type": pushed[0]["type"] if pushed else None}
    pred = subprocess.run(["git", "-C", ROOT, "show", COMMITS["predictions"] + ":predictions_stage7.md"],
                          capture_output=True, check=True).stdout
    import hashlib
    out["predictions_sha256_at_commit"] = hashlib.sha256(pred).hexdigest()
    out["predictions_sha256_now"] = hashlib.sha256(open(os.path.join(ROOT, "predictions_stage7.md"), "rb").read()).hexdigest()
    path = os.path.join(HERE, "push_times.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    for name, c in out["commits"].items():
        print(f"{name:15s} {c['short']} committed {c['committed_utc']} pushed {c['pushed_utc']} ({c['push_type']})")
    print("predictions_stage7.md SHA-256 at its commit and now:", out["predictions_sha256_at_commit"],
          out["predictions_sha256_now"])


if __name__ == "__main__":
    main()
