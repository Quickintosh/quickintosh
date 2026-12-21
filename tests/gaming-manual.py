"""Two identical joysticks with isolated trial maps, recovery and reconnect."""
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

def exercise(binary):
    with tempfile.TemporaryDirectory() as home:
        os.environ.clear()
        os.environ.update(HOME=home,XDG_RUNTIME_DIR=home,LANG="C.UTF-8")
        child=subprocess.Popen([binary],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        assert child.stdout.readline()==b"ready\n"
        try:
            with connect_manager() as channel:
                def issue(operation,**params):
                    request(channel,operation,**params)
                def read(event,criteria=lambda m:True):
                    return expect(channel,event,criteria)
                def pair(command,expected,uid):
                    send(child,command)
                    down=read("input")
                    assert (down["button"],down["down"],down["id"])==(expected,True,uid),down
                    up=read("input")
                    assert (up["button"],up["down"],up["id"])==(expected,False,uid),up
                base=read("snapshot")["devices"][0]
                send(child,"r")
                left=read("deviceAdded")["devices"][-1]
                send(child,"r")
                right=read("deviceAdded")["devices"][-1]
                assert left["model"]==right["model"] and left["id"]!=right["id"]
                assert not left["mapped"] and not right["mapped"] and right["hats"]==1
                uid=right["id"]
                issue("route",route="test",id=uid)
                read("routingChanged")
                mapping={"a":"b0","b":"b1","dpup":"h0.1","dpright":"h0.2","dpdown":"+a1","dpleft":"-a1","leftx":"a0~"}
                for bad in [None,[],{},{"a":"b0"},{"a":"b0","b":"b0"},dict(mapping,a="b00"),
                            dict(mapping,b="b16"),dict(mapping,b=1),dict(mapping,b="a1~"),
                            dict(mapping,b="h1.4"), dict(mapping,b="h0.3"),dict(mapping,b="h0.2"),
                            dict(mapping,b="+a1~"),dict(mapping,b="a0"),dict(mapping,other="b3")]:
                    issue("device",id=uid,mapping=bad)
                    assert read("diagnostics")["reason"]=="invalid"
                issue("device",id=uid,mapping=mapping,alias="bad")
                assert read("diagnostics")["reason"]=="invalid"
                issue("device",id=uid,mapping=mapping)
                trial=read("deviceChanged")
                assert trial["preview"]==uid and not trial["originalButtons"]
                assert not trial["devices"][1]["mapped"] and trial["devices"][2]["mapped"]
                assert trial["devices"][2]["buttons"]==[0,1,11,12,13,14]
                pair("10",0,uid)
                pair("54",11,uid)
                pair("76",12,uid)
                pair("86",13,uid)
                send(child,"94")
                diag=[read("input") for _ in range(4)]
                assert [(msg["button"],msg["down"]) for msg in diag]==[(14,True),(11,True),(14,False),(11,False)]
                issue("confirm",id=uid,save=True)
                saved=read("profileChanged")
                assert not saved["preview"] and saved["devices"][2]["manualMapping"]==mapping
                issue("device",id=uid,mapping={"a":"b1","b":"b0"})
                assert read("deviceChanged")["originalButtons"]
                send(child,"32")
                assert read("recovery")["button"]==1
                assert read("input")["button"]==0
                assert not read("input")["down"]
                issue("confirm",id=uid,save=False)
                assert read("profileChanged")["devices"][2]["manualMapping"]==mapping
                issue("device",id=uid,mapping={})
                assert not read("deviceChanged")["devices"][2]["mapped"]
                send(child,"10")
                assert read("recovery")["button"]==0
                read("input",lambda m:not m["down"])
                issue("confirm",id=uid,save=False)
                read("profileChanged")
                issue("select",id=left["id"])
                read("deviceChanged")
                issue("device",id=left["id"],mapping={"a":"b1","b":"b0","lefty":"a1"})
                read("deviceChanged")
                issue("confirm",id=left["id"],save=True)
                state=read("profileChanged")["devices"]
                assert state[1]["manualMapping"]["a"]=="b1" and state[2]["manualMapping"]["a"]=="b0"
                issue("route",route="navigate")
                read("routingChanged")
                pair("10",0,uid)
                send(child,"-")
                read("deviceRemoved")
                pair("10",1,left["id"])
                pair("76",12,left["id"])
                send(child,"r")
                restored=read("deviceAdded")["devices"][-1]
                assert restored["manualMapping"]==mapping
                uid=restored["id"]
                send(child,"10")
                time.sleep(.1)
                issue("snapshot")
                locked=json.loads(channel.readline())
                assert locked["type"]=="snapshot" and locked["navigator"]==left["id"]
                issue("take",id=uid)
                assert read("navigationChanged")["navigator"]==uid
                pair("10",0,uid)
                issue("route",route="test",id=base["id"])
                assert read("routingChanged")["navigator"]==uid
                send(child,"10")
                assert read("assist")["button"]==0
                issue("route",route="test",id=uid)
                read("routingChanged")
                issue("device",id=uid,mapping={})
                assert read("deviceChanged")["preview"]==uid
                time.sleep(16)
                assert read("profileChanged")["devices"][-1]["manualMapping"]==mapping
                issue("device",id=uid,mapping={})
                read("deviceChanged")
                issue("confirm",id=uid,save=True)
                state=read("profileChanged")["devices"]
                assert state[1]["mapped"] and not state[2]["mapped"]
                issue("take",id=uid)
                assert read("diagnostics")["reason"]=="inactive"
                issue("route",route="test",id=base["id"])
                read("routingChanged")
                issue("device",id=base["id"],mapping={"a":"b1","b":"b0"})
                assert read("deviceChanged")["originalButtons"]
                send(child,"ab")
                assert read("recovery")["button"]==0
                issue("confirm",id=base["id"],save=True)
                read("profileChanged")
                issue("route",route="navigate")
                read("routingChanged")
                pair("ab",1,base["id"])
                # An SDL gamepad also emits joystick events. No duplicate action.
                issue("snapshot")
                assert json.loads(channel.readline())["type"]=="snapshot"
                issue("route",route="direct")
                read("routingChanged")
                send(child,"ab10")
                time.sleep(.2)
                issue("snapshot")
                assert json.loads(channel.readline())["type"]=="snapshot"
            print("PASS per-instance mapping, physical and hat input, held keys, timed recovery, restore and direct route")
        finally:
            child.stdin.close()
            assert child.wait(5)==0


if __name__=="__main__":
    exercise(sys.argv[1])
