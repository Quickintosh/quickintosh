"""Measure a private shell subset and the controller manager, with identical settle time."""
import json
import os
from pathlib import Path
import socket
import struct
import sys
import time


def metrics(pid):
    proc=Path("/proc",str(pid))
    ticks=(proc/"stat").read_text().rsplit(") ",1)[1].split()
    memory={line.split(":")[0]:int(line.split()[1]) for line in (proc/"smaps_rollup").read_text().splitlines()
            if line.startswith(("Private_Clean:","Private_Dirty:","Pss:"))}
    tasks=list((proc/"task").glob("[0-9]*"))
    changes=0
    wakeups=[]
    for thread in tasks:
        try:
            changes+=sum(int(s.split(":")[1]) for s in (thread/"status").read_text().splitlines()
                         if s.startswith("voluntary_ctxt_switches:"))
            wakeups.extend(int(s.split(":")[1]) for s in (thread/"sched").read_text().splitlines()
                           if s.strip().startswith("se.statistics.nr_wakeups ") and ":" in s)
        except FileNotFoundError:
            continue
    return dict(ticks=int(ticks[11])+int(ticks[12]),pss=memory["Pss"],
                private=memory["Private_Clean"]+memory["Private_Dirty"],
                descriptors=len(list((proc/"fd").iterdir())),threads=len(tasks),
                voluntary_switches=changes,wakeups=sum(wakeups) if wakeups else None)


def run(mode, shell):
    assert os.environ["WLR_BACKENDS"]=="headless" and Path.cwd()==Path.home()
    ids={"shell":int(shell)}
    if mode!="baseline":
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(3)
            client.connect(str(Path(os.environ["XDG_RUNTIME_DIR"])/"qi-pads-wayland-1"))
            pid,uid,_=struct.unpack("iII",client.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            assert uid==os.getuid()
            ids["manager"]=pid
    assert all((Path("/proc",str(pid))/"cwd").resolve()==Path.home() for pid in ids.values())
    time.sleep(20)
    before=time.monotonic()
    start={name:metrics(pid) for name,pid in ids.items()}
    time.sleep(45)
    end={name:metrics(pid) for name,pid in ids.items()}
    elapsed=time.monotonic()-before
    results={}
    for name in ids:
        first,last=start[name],end[name]
        result={k:[first[k],last[k]] for k in ("pss","private","descriptors","threads")}
        result["cpu_percent"]=round((last["ticks"]-first["ticks"])*100/os.sysconf("SC_CLK_TCK")/elapsed,4)
        for field in ("voluntary_switches","wakeups"):
            result[field+"_per_second"]=(round((last[field]-first[field])/elapsed,3)
                if first[field] is not None and last[field] is not None and last[field]>=first[field] else None)
        results[name]=result
    print(json.dumps(dict(mode=mode,seconds=round(elapsed,3),processes=results,
                     cpu_percent=round(sum(v["cpu_percent"] for v in results.values()),4),
                     private_kib=sum(v["private"][1] for v in results.values()),
                     pss_kib=sum(v["pss"][1] for v in results.values()))))


if __name__=="__main__":
    run(*sys.argv[1:])
