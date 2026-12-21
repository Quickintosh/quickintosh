"""Check composition policy and hotplug conflicts without pairing real devices."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

helpers=runpy.run_path(str(Path(__file__).with_name("gaming-routing.py")))
expect,request,send,connect_manager=(helpers[k] for k in ("expect","request","send","connect_manager"))


def check(binary):
    with tempfile.TemporaryDirectory() as home:
        os.environ.clear()
        os.environ.update(HOME=home,XDG_RUNTIME_DIR=home,LANG="C.UTF-8")
        for current,next_mode in (("separate","together"),("together","external"),("external","separate")):
            with subprocess.Popen([binary],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
                try:
                    assert proc.stdout.readline()==b"ready\n"
                    with connect_manager() as stream:
                        snap=expect(stream,"snapshot")
                        assert snap["joycons"]==snap["activeJoycons"]==current
                        request(stream,"joycons",mode=next_mode)
                        assert expect(stream,"diagnostics")["reason"]=="inactive"
                        request(stream,"route",route="test")
                        expect(stream,"routingChanged")
                        request(stream,"joycons",mode="unknown")
                        assert expect(stream,"diagnostics")["reason"]=="invalid"
                        request(stream,"joycons",mode=next_mode)
                        snap=expect(stream,"profileChanged")
                        assert snap["activeJoycons"]==current and snap["joycons"]==next_mode
                        send(proc,"N")
                        pad=expect(stream,"deviceAdded")["devices"][-1]
                        assert pad["detectedLayout"]=="joyLeft",pad["detectedLayout"]
                        assert pad["conflict"]==(current=="external")
                        if not pad["conflict"]:
                            request(stream,"take",id=pad["id"])
                            assert expect(stream,"navigationChanged")["navigator"]==pad["id"]
                        for code,name in (("J","joycond"),("I","InputPlumber"),("T","Steam Input")):
                            send(proc,code)
                            state=expect(stream,"deviceAdded")
                            first,left,virtual=state["devices"]
                            assert first["conflict"] is False
                            assert left["conflict"]==(code!="T" or current=="external")
                            assert virtual["origin"]==name and virtual["conflict"]
                            if code=="J":
                                assert virtual["composite"] and virtual["detectedLayout"]=="joyPair"
                                assert virtual["family"]=="Nintendo" and state["navigator"]==0
                            request(stream,"take",id=virtual["id"])
                            assert expect(stream,"diagnostics")["reason"]=="inactive"
                            request(stream,"feedback",id=virtual["id"],strength=20)
                            assert expect(stream,"diagnostics")["reason"]=="unsupported"
                            send(proc,"-")
                            state=expect(stream,"deviceRemoved")
                            assert state["devices"][1]["conflict"]==(current=="external")
                finally:
                    proc.stdin.close()
                    assert proc.wait(5)==0
    print("Joy-Con policy, external handoff and recovery passed")


if __name__=="__main__":check(sys.argv[1])
