"""Measure a disposable VM after the real compositor and Dock report ready."""
from pathlib import Path
import os
import time


def cpu(line):
    fields = list(map(int, line.split()[1:9]))
    return sum(fields), fields[3]+fields[4]


def sample():
    return cpu(Path('/proc/stat').read_text().splitlines()[0])


def utilization(before, after):
    elapsed = after[0]-before[0]
    idle = after[1]-before[1]
    if not 0 <= idle <= elapsed or elapsed <= 0:
        raise ValueError('Invalid CPU sample')
    return 100*(elapsed-idle)/elapsed


def memory(text):
    stats = {parts[0]: int(parts[1]) for parts in map(str.split,text.splitlines()) if parts}
    return (stats['MemTotal:'] - stats['MemAvailable:'])/1024


def measure():
    if os.geteuid() or Path('/sys/class/dmi/id/product_serial').read_text().strip() != 'qi-disposable':
        raise SystemExit('Run only inside a marked test guest')
    start = float(Path('/run/qi-session-start').read_text())
    ready = float(Path('/run/qi-session-ready').read_text())
    if ready <= start:
        raise ValueError('Invalid startup sample')
    print(f'QI_STARTUP_MS={(ready-start)*1000:.0f}', flush=True)
    time.sleep(15)
    counters = list(Path('/sys/class/drm').glob('card[0-9]*/device/gpu_busy_percent'))
    gpu, ram = [], []
    print('QI_IDLE_BEGIN', flush=True)
    before = sample()
    for _ in range(30):
        time.sleep(1)
        ram.append(memory(Path('/proc/meminfo').read_text()))
        if counters:
            gpu.append(max(int(path.read_text()) for path in counters))
    after = sample()
    print('QI_IDLE_END', flush=True)
    print(f'QI_IDLE_CPU_PERCENT={utilization(before,after):.2f}')
    print(f'QI_IDLE_RAM_MIB={sum(ram)/len(ram):.2f}')
    if gpu:
        print(f'QI_GPU_BUSY_PERCENT={sum(gpu)/len(gpu):.2f}')
    else:
        print('QI_GPU_BUSY_UNAVAILABLE')


if __name__ == '__main__':
    measure()
