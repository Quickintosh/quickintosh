"""Compare SDL virtual input with selection changes and Qt frameSwapped in a private Wayland test."""
import json
import os
from pathlib import Path
import re
import statistics
import sys
import time

runtime=Path(sys.argv[1])
log=Path(sys.argv[2])
samples=int(sys.argv[3])
home=Path.home()
assert runtime==home/"run" and runtime.resolve()==runtime and Path.cwd()==home
assert home.parent in (Path("/tmp"),Path("/dev/shm")) and re.fullmatch("qi-review-gaming-[a-zA-Z0-9]{8}",home.name)
assert os.environ.get("WLR_BACKENDS")=="headless" and os.environ.get("QUICKINTOSH_ISOLATED")=="1"
assert os.environ.get("WAYLAND_DISPLAY")=="wayland-1" and (runtime/"wayland-1").is_socket()
assert (runtime/"fixture").is_file() and not (runtime/"fixture").is_symlink()
assert samples>=10 and (runtime/"latency").exists()
# Scheduling stalls and coalesced frames must remain visible in the report.
# Keep the original cadence and require a one-to-one match, even on a busy host.
def pressure():
    values={}
    for name in ("io","memory","cpu"):
        try:
            rows=Path("/proc/pressure",name).read_text().splitlines()
        except OSError:
            continue
        for row in rows:
            match=re.match(r"(some|full) .*total=(\d+)",row)
            if match:
                values[name+"_"+match[1]]=int(match[2])
    return values

before=pressure()
t0=time.monotonic()
with (runtime/"fixture").open("a") as fixture:
    for i in range(samples):
        fixture.write((">" if i%2==0 else "<")+"\n")
        fixture.flush()
        time.sleep(.07)
        fixture.write(".\n")
        fixture.flush()
        time.sleep(.145+(i%5)*.009)
time.sleep(.5)
timestamps=list(map(int,(runtime/"latency").read_text().splitlines()))
results=[tuple(map(int,m)) for m in re.findall(r"QI_PRESENT ([0-9]+) ([0-9]+) ([0-9]+)",log.read_text())]
after=pressure()
context={
    "duration_ms":round(1000*(time.monotonic()-t0)),
    "system_pressure_ms":{k:round((v-before[k])/1000) for k,v in after.items() if k in before},
    "longest_input_gap_ms":max((b-a for a,b in zip(timestamps,timestamps[1:])),default=0),
    "longest_frame_gap_ms":max((b[1]-a[1] for a,b in zip(results,results[1:])),default=0),
}
(log.parent/"timings.json").write_text(json.dumps({"commands":timestamps,"frames":results,"context":context}))
if len(results)!=samples or len(timestamps)!=samples:
    raise RuntimeError(f"Expected {samples} directions, got {len(timestamps)} SDL events and {len(results)} frames. {context}")
for i,(selected,presented,index) in enumerate(results):
    assert index==1-i%2 and timestamps[i]<=selected<=presented, (i,results[i],timestamps[i])
def summary(column):
    values=[result[column]-start for result,start in zip(results,timestamps)]
    return {"median_ms":statistics.median(values),"p95_ms":statistics.quantiles(values,n=100)[94],
            "max_ms":max(values),"under_two_60Hz_frames":sum(x<=1000/30 for x in values)}
print(json.dumps({"count":samples,"context":context,"selection":summary(0),"frame_queued":summary(1)}))
