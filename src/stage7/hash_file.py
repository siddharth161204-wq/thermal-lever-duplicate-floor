"""Hash one file with MD5 and SHA-256 in one pass (standard library only).

Usage: python3 -I hash_file.py PATH OUT_JSON
Writes OUT_JSON.progress while running and OUT_JSON when done.
"""
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

path, out = sys.argv[1], sys.argv[2]
CHUNK = 16 * 1024 * 1024
md5, sha = hashlib.md5(), hashlib.sha256()
n = 0
t0 = time.time()
started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
with ThreadPoolExecutor(2) as ex, open(path, "rb", buffering=0) as f:
    b = f.read(CHUNK)
    k = 0
    while b:
        f1 = ex.submit(md5.update, b)
        f2 = ex.submit(sha.update, b)
        nxt = f.read(CHUNK)
        f1.result()
        f2.result()
        n += len(b)
        k += 1
        if k % 16 == 0:
            with open(out + ".progress", "w") as p:
                p.write("%d %.1f\n" % (n, time.time() - t0))
        b = nxt
res = {
    "path": path,
    "bytes": n,
    "md5": md5.hexdigest(),
    "sha256": sha.hexdigest(),
    "started_utc": started,
    "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "seconds": round(time.time() - t0, 1),
}
with open(out, "w") as fo:
    json.dump(res, fo, indent=1)
print(json.dumps(res, indent=1))
