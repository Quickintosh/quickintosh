"""Read-only Linux cgroup samples. Use a dedicated scope per benchmark run."""
import argparse
import json
import os
from pathlib import Path
import time


def fields(path):
    return dict(line.split(":", 1) for line in path.read_text().splitlines() if ":" in line)


def drm(proc, engines):
    for fd in (proc / "fd").iterdir():
        try:
            if not os.readlink(fd).startswith("/dev/dri/"):
                continue
            data = fields(proc / "fdinfo" / fd.name)
            key = (data["drm-pdev"], data["drm-client-id"])
            for name, value in data.items():
                if name.startswith("drm-engine-") and value.endswith(" ns"):
                    engines[(*key, name[11:])] = int(value.split()[0])
        except (KeyError, OSError):
            continue


def identity(proc):
    return (proc / "stat").read_text().rsplit(")", 1)[1].split()[19]


def snapshot(group):
    rows, engines, missing = {}, {}, []
    when = time.monotonic_ns()
    cpu = int(dict(line.split() for line in (group / "cpu.stat").read_text().splitlines())["usage_usec"])
    for pid in (group / "cgroup.procs").read_text().split():
        proc = Path("/proc") / pid
        try:
            start = identity(proc)
            mem = fields(proc / "smaps_rollup")
            io = fields(proc / "io")
            drm(proc, engines)
            if identity(proc) != start:
                missing.append(pid)
                continue
            rows[pid, start] = dict(
                name=(proc / "comm").read_text().strip(),
                pss_kib=sum(int(mem[k].split()[0]) for k in ("Pss", "SwapPss")),
                **{key: int(io[key]) for key in ("read_bytes", "write_bytes", "rchar", "wchar")})
        except (OSError, KeyError, IndexError):
            missing.append(pid)
    return when, cpu, rows, engines, missing


def delta(first, second):
    t0, cpu0, before, gpu0, missing0 = first
    t1, cpu1, after, gpu1, missing1 = second
    elapsed = t1 - t0
    shared = before.keys() & after.keys()
    engines = {}
    for key in gpu0.keys() & gpu1.keys():
        engine = key[-1]
        engines[engine] = engines.get(engine, 0) + 100 * (gpu1[key] - gpu0[key]) / elapsed
    return dict(seconds=elapsed / 1e9, cpu_one_core_pct=(cpu1 - cpu0) * 1e5 / elapsed,
                drm_engine_pct=engines, drm_clients_changed=gpu0.keys() != gpu1.keys(),
                pss_swap_kib=sum(row["pss_kib"] for row in after.values()),
                memory=[(pid, row["name"], row["pss_kib"]) for (pid, _), row in after.items()],
                survivor_io={k: sum(after[p][k] - before[p][k] for p in shared)
                             for k in ("read_bytes", "write_bytes", "rchar", "wchar")},
                missing=missing0 + missing1, joined=len(after)-len(shared), left=len(before)-len(shared))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pid", type=int)
    parser.add_argument("label")
    parser.add_argument("--interval", type=float, default=10)
    parser.add_argument("--count", type=int, default=60)
    args = parser.parse_args()
    proc = Path("/proc") / str(args.pid)
    start = identity(proc)
    path = next(line[3:] for line in (proc / "cgroup").read_text().splitlines() if line.startswith("0::"))
    group = Path("/sys/fs/cgroup") / path.lstrip("/")
    previous = snapshot(group)
    for _ in range(args.count):
        time.sleep(args.interval)
        current = snapshot(group)
        if identity(proc) != start or (str(args.pid), start) not in current[2]:
            raise SystemExit("Target exited or changed group")
        print(json.dumps(dict(label=args.label, **delta(previous, current))), flush=True)
        previous = current
