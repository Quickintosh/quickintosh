"""Rank applications outside the GUI thread, only while a consumer is visible."""
import json
import os
import re
import time

TICKS = os.sysconf("SC_CLK_TCK")
PAGE_KB = os.sysconf("SC_PAGE_SIZE") // 1024
EXCLUDE = re.compile(r"ps|awk|bash|sh|sleep|grep|cut|nproc|readlink|basename|cat|sort|head|find|dirname|mktemp|sample-processes\.sh|find-app-icon\.sh")


def snapshot(proc="/proc"):
    rows = {}
    for pid in os.listdir(proc):
        if not pid.isdigit():
            continue
        path = f"{proc}/{pid}"
        try:
            with open(path + "/stat", errors="replace") as f:
                comm, _, rest = f.read().rpartition(") ")
            fields = rest.split()
            # A PID may already have been reused between samples.
            key = (path, fields[19])
            ticks = int(fields[11]) + int(fields[12])
            rss = int(fields[21]) * PAGE_KB
            if rss <= 0:
                continue
            name = comm.partition("(")[2]
            if EXCLUDE.fullmatch(name):
                continue
            try:
                name = os.path.basename(os.readlink(path + "/exe"))
            except OSError:
                pass
            name = name.removeprefix(".").removesuffix("-wrapped").removesuffix(".wrapped")
            if name and not EXCLUDE.fullmatch(name):
                rows[key] = (name, ticks, rss)
        except (OSError, ValueError, IndexError):
            continue
    return rows


def memory(path):
    for filename, keys in (("smaps_rollup", ("Pss:", "SwapPss:")), ("status", ("VmRSS:", "VmSwap:"))):
        try:
            with open(path + "/" + filename, errors="replace") as f:
                values = {line.split()[0]: int(line.split()[1]) for line in f if line.startswith(keys)}
            return tuple(values.get(k, 0) for k in keys)
        except (OSError, ValueError, IndexError):
            continue
    return 0, 0


def rank(before, current, elapsed, cache=None):
    groups = {}
    for key, (name, ticks, rss) in current.items():
        group = groups.setdefault(name, [0, 0, []])
        old = before.get(key)
        if old and old[0] == name:
            group[0] += max(0, ticks - old[1])
        group[1] += rss
        group[2].append((key, rss))
    best = []
    # RSS is a cheap estimate, PSS charges shared pages proportionally.
    # Allow headroom for asynchronous kernel RSS accounting.
    for name, (ticks, rss, paths) in sorted(groups.items(), key=lambda item: -item[1][1]):
        cpu = ticks * 100 / (TICKS * elapsed)
        cutoff = best[-1]["rssMb"] if len(best) == 3 else (50 if cpu <= .3 else 0)
        if rss / 1024 + 4 * len(paths) < cutoff:
            continue
        pss = swap = 0
        for key, resident in paths:
            # Reading smaps_rollup walks page tables under the process mmap lock.
            # Bound its cadence even while the three-second CPU feed is visible.
            cached = cache.get(key) if cache is not None else None
            now = time.monotonic()
            if cached and now - cached[0] < 30 and abs(resident-cached[1]) < max(8192, resident*.05):
                used, swapped = cached[2]
            else:
                used, swapped = memory(key[0])
                if cache is not None:
                    cache[key] = now, resident, (used, swapped)
            pss += used
            swap += swapped
        if cpu > .3 or pss > 50 * 1024:
            best.append(dict(name=name, cpu=cpu, rssMb=pss/1024, swap=swap/1024))
            best.sort(key=lambda row: -row["rssMb"])
            del best[3:]
    return best


def main():
    os.nice(10)
    cache = {}
    previous = snapshot()
    start = time.monotonic()
    time.sleep(.6)
    while True:
        current = snapshot()
        now = time.monotonic()
        for stale in cache.keys() - current.keys():
            del cache[stale]
        print(json.dumps(rank(previous, current, now-start, cache)), flush=True)
        previous, start = current, now
        time.sleep(max(.1, 3 - (time.monotonic()-now)))


if __name__ == "__main__":
    main()
