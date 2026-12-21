"""Controller setup is one transaction, with isolated calibration and navigation."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time

helpers=runpy.run_path(str(Path(__file__).with_name("gaming-routing.py")))
expect,request,send,connect_manager=(helpers[k] for k in ("expect","request","send","connect_manager"))


@contextmanager
def running(binary):
    process=subprocess.Popen([binary],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    assert process.stdout.readline()==b"ready\n"
    try:
        with connect_manager() as stream:
            initial=expect(stream,"snapshot")["devices"][0]
            send(process,"+")
            devices=expect(stream,"deviceAdded")["devices"]
            assert devices[0]["id"]==initial["id"]
            yield process,stream,devices
    finally:
        process.stdin.close()
        assert process.wait(5)==0


def check(binary):
    with tempfile.TemporaryDirectory() as folder:
        os.environ.clear()
        os.environ.update(HOME=folder,XDG_RUNTIME_DIR=folder,LANG="C.UTF-8")
        path=Path(folder)/".config/quickintosh/controllers-v3.json"
        travel={"center":[.14,-.02,.05,.1,0,0],"reach":[.8,.9,.77,.95,.9,.8]}
        with running(binary) as (process,stream,devices):
            first,second=[d["id"] for d in devices]
            request(stream,"route",route="test",id=first)
            expect(stream,"routingChanged")
            request(stream,"named",action="create",id=first,name="Shared")
            profile=expect(stream,"profileChanged")["profiles"][0]["id"]
            values=dict(profile=profile,layout="elite",travel=travel,id=first)
            saved=path.read_bytes()
            for broken in [dict(id=second),dict(layout="invalid"),dict(travel=dict(travel,center=[0]*5)),
                           dict(profile="missing"),dict(mapping={"a":"b0","b":"b1"}),dict(alias="bad")]:
                request(stream,"setup",**dict(values,**broken))
                assert expect(stream,"diagnostics")["reason"]=="invalid"
                assert path.read_bytes()==saved
            request(stream,"setup",**values)
            expect(stream,"configured")
            request(stream,"select",id=second)
            expect(stream,"deviceChanged")
            request(stream,"setup",id=second,profile=profile,layout="joyRight")
            expect(stream,"configured")
            request(stream,"profile",id=second,threshold=61)
            current=expect(stream,"profileChanged")["devices"]
            assert current[0]["threshold"]==current[1]["threshold"]==61
            assert current[0]["profile"]==current[1]["profile"]==profile
            assert current[0]["calibration"]["center"]==travel["center"]
            assert current[1]["calibration"]["center"]==[0]*6
            request(stream,"take",id=first)
            assert expect(stream,"navigationChanged")["navigator"]==first
            request(stream,"route",route="navigate")
            expect(stream,"routingChanged")
            send(process,"10ab")
            firstEvent=expect(stream,"input")
            assert firstEvent["id"]==first and firstEvent["down"]
            assert not expect(stream,"input")["down"]
            request(stream,"route",route="test",id=second)
            expect(stream,"routingChanged")
            send(process,"ab")
            assert expect(stream,"assist")["id"]==first
            request(stream,"take",id=second)
            assert expect(stream,"navigationChanged")["navigator"]==second
            send(process,"ab")
            # After moving navigation, only the selected controller owns the panel.
            time.sleep(.12)
            request(stream,"snapshot")
            message=json.loads(stream.readline())
            while message["type"]=="telemetry":
                message=json.loads(stream.readline())
            assert message["type"]=="snapshot" and message["navigator"]==second
            send(process,"-")
            assert not expect(stream,"deviceRemoved")["navigator"]
            send(process,"r")
            raw=expect(stream,"deviceAdded")["devices"][-1]["id"]
            request(stream,"select",id=raw)
            expect(stream,"deviceChanged")
            values=dict(id=raw,profile=profile,layout="arcade",mapping={"a":"b0","b":"b1","dpup":"h0.1"})
            before=path.read_bytes()
            request(stream,"setup",**values)
            assert expect(stream,"deviceChanged")["preview"]==raw
            request(stream,"confirm",id=raw,save=False)
            assert not expect(stream,"profileChanged")["devices"][-1]["mapped"]
            assert path.read_bytes()==before
            request(stream,"setup",**values)
            assert expect(stream,"deviceChanged")["preview"]==raw
            request(stream,"confirm",id=raw,save=True)
            assert expect(stream,"configured")["changed"]==raw
        with running(binary) as (process,stream,devices):
            assert [d["layout"] for d in devices]==["elite","joyRight"]
            assert devices[0]["calibration"]["reach"]==travel["reach"]
            assert devices[1]["calibration"]["reach"]==[1]*6
            assert all(d["threshold"]==61 for d in devices)
            send(process,"r")
            wheel=expect(stream,"deviceAdded")["devices"][-1]
            assert wheel["family"]=="Arcade" and wheel["profile"]==profile and wheel["manualMapping"]==values["mapping"]
            assert json.loads(path.read_text())["version"]==3
        print("PASS atomic on-boarding, cancel, assignment, navigation transfer, restart and separate physical travel")


if __name__=="__main__":
    check(sys.argv[1])
