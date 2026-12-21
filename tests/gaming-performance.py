"""Measure a private manager. SDL attachment and tests require the test executable."""
import argparse
import json
import os
from pathlib import Path
import runpy
import statistics
import subprocess
import tempfile
import time

ipc=runpy.run_path(str(Path(__file__).with_name("gaming-routing.py")))
expect,request,send,connect_manager=(ipc[k] for k in ("expect","request","send","connect_manager"))


def sample(pid):
    proc=Path("/proc")/str(pid)
    stat=(proc/"stat").read_text().split(") ",1)[1].split()
    memory={line.split(":")[0]:int(line.split()[1]) for line in (proc/"smaps_rollup").read_text().splitlines()
            if line.startswith(("Private_Clean:","Private_Dirty:","Pss:"))}
    switches=sum(int(line.split()[1]) for line in (proc/"status").read_text().splitlines()
                 if line.startswith("voluntary_ctxt_switches:"))
    return dict(time=time.monotonic(),ticks=int(stat[11])+int(stat[12]),switches=switches,
                pss=memory["Pss"],private=memory["Private_Clean"]+memory["Private_Dirty"],
                descriptors=len(list((proc/"fd").iterdir())))


def compare(test,start,end,**details):
    seconds=end["time"]-start["time"]
    print(json.dumps(dict(test=test,seconds=round(seconds,3),
                 cpu_percent=round((end["ticks"]-start["ticks"])*100/os.sysconf("SC_CLK_TCK")/seconds,4),
                 voluntary_switches_per_second=round((end["switches"]-start["switches"])/seconds,2),
                 **{k:[start[k],end[k]] for k in ("private","pss","descriptors")},**details)),flush=True)


def run(binary,virtual,seconds,cycles,soak):
    with tempfile.TemporaryDirectory() as home:
        os.environ.clear()
        os.environ.update(HOME=home,XDG_RUNTIME_DIR=home,LANG="C.UTF-8")
        before=time.monotonic()
        process=subprocess.Popen([binary],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        try:
            assert process.stdout.readline()==b"ready\n"
            ready=(time.monotonic()-before)*1000
            with connect_manager() as stream:
                snapshot=expect(stream,"snapshot")
                assert snapshot["ready"] and snapshot["route"]=="observe"
                assert len(snapshot["devices"])==int(virtual), "Benchmark requires no real joysticks"
                assert all(p["origin"]=="SDL Virtual" for p in snapshot["devices"])
                def measure(label,**details):
                    time.sleep(2)
                    start=sample(process.pid)
                    time.sleep(seconds)
                    compare(label,start,sample(process.pid),**details)
                measure("one idle" if virtual else "empty",ready_ms=round(ready,1),udev=snapshot["monitor"])
                if not virtual:
                    return
                for _ in range(3):
                    send(process,"+")
                    state=expect(stream,"deviceAdded")
                assert len({p["player"] for p in state["devices"]})==4
                assert not any(p["motion"] or p["accelerometerActive"] for p in state["devices"])
                measure("four idle")
                request(stream,"route",route="navigate")
                expect(stream,"routingChanged")
                measure("four navigating")
                durations=[]
                start=sample(process.pid)
                for _ in range(cycles):
                    for command,button in ((">",14),("<",13)):
                        before=time.perf_counter_ns()
                        send(process,command)
                        message=json.loads(stream.readline())
                        durations.append((time.perf_counter_ns()-before)/1e6)
                        assert (message["type"],message["button"],message["down"])==("input",button,True)
                        send(process,".")
                        message=json.loads(stream.readline())
                        assert (message["type"],message["button"],message["down"])==("input",button,False)
                compare("ordered input",start,sample(process.pid),events=cycles*4,
                        median_ms=round(statistics.median(durations),2),
                        p95_ms=round(statistics.quantiles(durations,n=100)[94],2),max_ms=round(max(durations),2))
                request(stream,"route",route="observe")
                expect(stream,"routingChanged")
                start=sample(process.pid)
                def reconnect():
                    send(process,"-")
                    assert len(expect(stream,"deviceRemoved")["devices"])==3
                    send(process,"+")
                    pads=expect(stream,"deviceAdded")["devices"]
                    assert len(pads)==4 and len({p["id"] for p in pads})==4 and sorted(p["player"] for p in pads)==[1,2,3,4]
                for _ in range(cycles):
                    reconnect()
                end=sample(process.pid)
                compare("hotplug",start,end,cycles=cycles)
                assert start["descriptors"]==end["descriptors"]
                if soak:
                    start=sample(process.pid)
                    number=0
                    checkpoint=start["time"]
                    while time.monotonic()-start["time"]<soak:
                        reconnect()
                        number+=1
                        time.sleep(.5)
                        if time.monotonic()-checkpoint>=60:
                            checkpoint=time.monotonic()
                            compare("soak sample",start,sample(process.pid),cycles=number)
                    end=sample(process.pid)
                    compare("soak",start,end,cycles=number)
                    assert end["descriptors"]==start["descriptors"]
        finally:
            if virtual:
                process.stdin.close()
            else:
                process.terminate()
            try:
                process.wait(5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manager")
    parser.add_argument("fixture")
    parser.add_argument("--seconds",type=int,default=30)
    parser.add_argument("--cycles",type=int,default=100)
    parser.add_argument("--soak",type=int,default=0)
    args=parser.parse_args()
    assert args.cycles>=2 and args.seconds>0 and args.soak>=0
    run(args.manager,False,args.seconds,args.cycles,0)
    run(args.fixture,True,args.seconds,args.cycles,args.soak)
