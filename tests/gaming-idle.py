"""Sample incremental cost of the isolated manager, excluding shell and rendering."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

with tempfile.TemporaryDirectory() as folder:
    process = subprocess.Popen([sys.argv[1]],stdout=subprocess.PIPE,
        env={"HOME":folder,"XDG_RUNTIME_DIR":folder,"LANG":"C.UTF-8"})
    try:
        if process.stdout.readline() != b"ready\n":
            raise RuntimeError("Manager failed to start")
        proc = Path("/proc")/str(process.pid)
        def sample():
            fields = (proc/"stat").read_text().split(") ",1)[1].split()
            memory = (proc/"smaps_rollup").read_text().splitlines()
            private = sum(int(line.split()[1]) for line in memory
                          if line.startswith(("Private_Clean:", "Private_Dirty:")))
            return time.monotonic(), int(fields[11])+int(fields[12]), private
        time.sleep(2)
        start, ticks, rss = sample()
        time.sleep(15)
        end, last, current = sample()
        print(f"CPU {(last-ticks)*100/os.sysconf('SC_CLK_TCK')/(end-start):.3f}% of one core")
        print(f"Private {rss} → {current} KiB")
    finally:
        process.terminate()
        try:
            process.wait(3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise
