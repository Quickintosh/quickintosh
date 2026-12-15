"""Compare wallpaper worker memory and completion time in disposable caches."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

from PIL import Image


def run(script, cache, paths, extra):
    env = dict(os.environ)
    if extra:
        k, v = extra.split("=", 1)
        env[k] = v
    request = json.dumps({"action": "thumbnails", "paths": paths}) + "\n"
    with subprocess.Popen([sys.executable, "-B", str(script), "--worker", str(cache)],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env) as proc:
        if json.loads(proc.stdout.readline())["type"] != "ready":
            raise RuntimeError("Missing worker readiness")
        start = time.monotonic_ns()
        proc.stdin.write(request)
        proc.stdin.flush()
        replies = [json.loads(proc.stdout.readline()) for _ in range(len(paths) * 2)]
        duration = (time.monotonic_ns() - start) / 1e6
        if {r["path"] for r in replies if r["type"] == "thumbnail" and r.get("url")} != set(paths):
            raise RuntimeError("Incomplete batch")
        time.sleep(.15)
        memory = Path(f"/proc/{proc.pid}/smaps_rollup").read_text().splitlines()
        pss = int(next(row.split()[1] for row in memory if row.startswith("Pss:")))
        proc.stdin.close()
    return dict(batch_ms=duration, pss_kib=pss,
                hashes=sorted(hashlib.sha256(f.read_bytes()).hexdigest() for f in cache.glob("*.jpg")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--candidate-env")
    parser.add_argument("--pairs", type=int, default=5)
    args = parser.parse_args()
    records = {"baseline": [], "candidate": []}
    expected = None
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        paths = []
        for n in range(8):
            f = root / f"test-{n}.png"
            Image.new("RGB", (2240+n*7, 1260+n*7), (18, 50, 23+n)).save(f, compress_level=1)
            paths.append(str(f))
        for pair in range(args.pairs):
            for name in list(records)[::(-1 if pair % 2 else 1)]:
                sample = run(getattr(args, name), root / f"{pair}-{name}", paths,
                             args.candidate_env if name == "candidate" else None)
                hashes = sample.pop("hashes")
                if len(hashes) != len(paths) or (expected is not None and hashes != expected):
                    raise RuntimeError("Output bytes differ")
                expected = hashes
                records[name].append(sample)
    medians = {name: {key: statistics.median(row[key] for row in rows)
                      for key in ("batch_ms", "pss_kib")} for name, rows in records.items()}
    print(json.dumps(dict(samples=records, medians=medians, hashes=expected)))


if __name__ == "__main__":
    main()
