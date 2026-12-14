"""Measure Mesa software rasterizer CPU time in this test's VirGL QEMU."""
import argparse
from pathlib import Path
import re
import time


def workers(proc):
    counters = {}
    for thread in (proc/'task').iterdir():
        try:
            name = (thread/'comm').read_text().strip()
            if re.fullmatch(r'llvmpipe-\d+', name):
                counters[thread.name] = int((thread/'schedstat').read_text().split()[0])
        except FileNotFoundError:
            continue
    return counters


def usage(first, last, elapsed_ns):
    if not first or first.keys() != last.keys() or elapsed_ns <= 0:
        raise ValueError('Unstable renderer sample')
    times = [last[k]-v for k,v in first.items()]
    if min(times) < 0 or max(times) > elapsed_ns:
        raise ValueError('Invalid worker counter')
    return 100*sum(times)/(len(first)*elapsed_ns)


def measure(proc, serial):
    # Sample only a verified child of this launcher during the guest idle test.
    if b'virtio-vga-gl' not in (proc/'cmdline').read_bytes().split(b'\0'):
        raise ValueError('Expected the private VirGL guest')
    first = None
    while (proc/'task').is_dir():
        markers = serial.read_bytes().replace(b'\r', b'').splitlines() if serial.exists() else []
        if b'QI_IDLE_END' in markers:
            if first is None:
                raise ValueError('Missed idle interval')
            last = workers(proc)
            value = usage(first, last, time.monotonic_ns()-start)
            print(f'QI_LLVMPIPE_WORKERS={len(last)}')
            print(f'QI_LLVMPIPE_WORKER_CPU_PERCENT={value:.3f}')
            return
        if first is None and b'QI_IDLE_BEGIN' in markers:
            start = time.monotonic_ns()
            first = workers(proc)
        time.sleep(.2)
    raise ValueError('Guest exited before measurement')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('pid', type=int)
    parser.add_argument('serial', type=Path)
    args = parser.parse_args()
    measure(Path('/proc')/str(args.pid), args.serial)
