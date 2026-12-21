"""Controller routing, isolation, trial bindings, motion and recovery via virtual SDL."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from controller_report import connect_manager


def expect(stream,event,check=lambda item: True):
    for _ in range(120):
        msg=json.loads(stream.readline())
        if msg["type"]==event and check(msg):
            return msg
        if msg["type"]=="diagnostics" and not msg.get("ok"):
            raise AssertionError(msg)
    raise AssertionError(event)


def request(stream,category,**fields):
    msg={"version":1,"type":category,**fields}
    stream.write(json.dumps(msg).encode()+b"\n")
    if category == "panelAxes" and type(fields.get("enabled")) is bool:
        # The socket and fixture stdin are independent. Drain the acknowledgement
        # on the same socket before injecting stick movement through stdin.
        request(stream,"snapshot")
        expect(stream,"snapshot")


def send(proc,code):
    proc.stdin.write(code.encode())
    proc.stdin.flush()


def check(binary):
    with tempfile.TemporaryDirectory() as folder:
        os.environ.clear()
        os.environ.update(HOME=folder,XDG_RUNTIME_DIR=folder,LANG="C.UTF-8")
        process=subprocess.Popen([binary],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        assert process.stdout.readline()==b"ready\n"
        try:
            with connect_manager() as stream:
                initial=expect(stream,"snapshot")
                pad=initial["devices"][0]
                uid=pad["id"]
                assert initial["motionOptions"] and initial["lastAction"]>=120 and pad["lightOptions"]
                assert pad["rumble"] and pad["triggerRumble"] and pad["gyro"] and pad["accelerometer"]
                assert initial["prefix"] and not pad["link"]
                request(stream,"quick",id=uid,haptic=True)
                assert expect(stream,"profileChanged")["devices"][0]["haptic"]
                request(stream,"quick",id=uid,haptic=False)
                assert not expect(stream,"profileChanged")["devices"][0]["haptic"]
                request(stream,"quick",id=uid,identify=True)
                assert expect(stream,"feedback")["active"]
                request(stream,"route",route="direct",id=uid)
                expect(stream,"routingChanged")
                request(stream,"quick",id=uid,identify=True)
                assert expect(stream,"diagnostics")["reason"]=="inactive"
                time.sleep(.6)
                request(stream,"route",route="test",id=uid)
                expect(stream,"routingChanged")
                request(stream,"diagnostics",logging=True)
                assert expect(stream,"diagnostics")["logging"]
                send(process,"xz")
                expect(stream,"input",lambda m:m["button"]==2 and not m["down"])
                request(stream,"diagnostics")
                assert [e["event"] for e in expect(stream,"diagnostics")["history"] if e.get("button")==2]==["pressed","released"]
                request(stream,"diagnostics",clear=True)
                cleared=expect(stream,"diagnostics")
                assert cleared["logging"] and not cleared["history"]
                request(stream,"diagnostics",logging=False)
                assert not expect(stream,"diagnostics")["logging"]
                request(stream,"panelAxes",enabled="true")
                assert expect(stream,"diagnostics")["reason"]=="invalid"
                request(stream,"panelAxes",enabled=True)
                send(process,"y")
                assert expect(stream,"panelAxis",lambda a:a["down"])["button"]==12
                send(process,"n")
                assert not expect(stream,"panelAxis")["down"]
                send(process,"j")
                assert expect(stream,"stick")["dy"]>5
                send(process,"kP")
                assert expect(stream,"panelAxis",lambda a:a["down"])["button"]==102
                send(process,"Q")
                assert not expect(stream,"panelAxis")["down"]
                request(stream,"panelAxes",enabled=False)
                send(process,"y")
                expect(stream,"telemetry",lambda a:a["axes"][1]>.9)
                request(stream,"panelAxes",enabled=True)
                send(process,"in")
                # Holding a stick across a change of context must not move focus.
                time.sleep(.075)
                request(stream,"snapshot")
                while True:
                    event=json.loads(stream.readline())
                    if event["type"]=="snapshot":break
                    assert event["type"]=="telemetry",event
                request(stream,"panelAxes",enabled=False)
                assert pad["detectedLayout"]=="symmetric" and pad["layout"]==""
                for layout,family in [("joyLeft","Nintendo"),("dualshock","PlayStation"),("wheel","Wheel"),("","Generic")]:
                    request(stream,"device",id=uid,layout=layout)
                    result=expect(stream,"deviceChanged")["devices"][0]
                    assert (result["family"],result["hardware"],result["layout"])==(family,"Generic",layout)
                request(stream,"device",id=uid,layout="unknown")
                assert expect(stream,"diagnostics")["reason"]=="invalid"
                request(stream,"masterVibration",value=110)
                assert expect(stream,"diagnostics")["reason"]=="invalid"
                request(stream,"masterVibration",value=0)
                assert expect(stream,"profileChanged")["masterVibration"]==0
                request(stream,"feedback",id=uid,strength=80)
                assert expect(stream,"diagnostics")["reason"]=="limited"
                request(stream,"masterVibration",value=82)
                assert expect(stream,"profileChanged")["masterVibration"]==82
                request(stream,"motion",id=uid,enabled=True)
                expect(stream,"deviceChanged",lambda m:m["devices"][0]["motion"])
                send(process,"t")
                telemetry=expect(stream,"telemetry",lambda m:m.get("touch") and m.get("accel"))
                assert abs(telemetry["touch"][0]["x"]-.35)<.001
                assert telemetry["gyroFrame"]>0 and telemetry["accelFrame"]>0
                assert abs(telemetry["accel"][1]-9.81)<.01 and len(telemetry["gyro"])==3
                send(process,"K")
                fingers=expect(stream,"telemetry",lambda t:len(t["touch"])==2)["touch"]
                assert [(f["pad"],f["finger"]) for f in fingers]==[(0,0),(1,1)]
                send(process,"L")
                expect(stream,"telemetry",lambda t:len(t["touch"])==1)
                base={"inner":0,"outer":0,"gain":100,"radial":False,"noise":0,"exponential":False,
                      "custom":False,"points":[25,50,75],"invertX":False,"invertY":False}
                options=[dict(base,custom=True,points=[10,40,75],invertY=True),base,dict(base,exponential=True),base]
                calibrated=dict(pad["calibration"],tuning=options)
                request(stream,"profile",id=uid,calibration=calibrated)
                expect(stream,"profileChanged")
                result=expect(stream,"telemetry")
                raw=result["axes"]
                assert abs(raw[0]-12000/32768.)<.0001
                assert abs(result["adjusted"][0]-(.1+(raw[0]-.25)*1.2))<.0001
                assert result["adjusted"][1]>0 and abs(result["adjusted"][4]-raw[4]**2)<.0001
                request(stream,"profile",id=uid,calibration=pad["calibration"])
                expect(stream,"profileChanged")
                request(stream,"feedback",id=uid,motor="leftTrigger",strength=25)
                assert expect(stream,"feedback")["ok"]
                request(stream,"feedback",id=uid,motor="low",strength=100)
                assert expect(stream,"diagnostics")["reason"]=="limited"
                request(stream,"feedback",id=uid,motor="both",strength=0)
                assert not expect(stream,"feedback")["active"]
                request(stream,"mute",enabled=True)
                assert expect(stream,"profileChanged")["muted"]
                request(stream,"mute",enabled=False)
                assert not expect(stream,"profileChanged")["muted"]
                send(process,"e")
                send(process,"n")
                time.sleep(.1)
                request(stream,"profile",id=uid,motionSettings=dict(pad["motionSettings"],touch="gestures",mode="stick",hold=0))
                expect(stream,"profileChanged")
                request(stream,"route",route="navigate",id=uid)
                expect(stream,"routingChanged")
                send(process,"qwe")
                assert expect(stream,"input")["button"]==14
                assert not expect(stream,"input")["down"]
                send(process,"d")
                assert expect(stream,"input")["button"]==12
                send(process,"yu")
                time.sleep(.06)
                request(stream,"snapshot")
                assert json.loads(stream.readline())["type"]=="snapshot"
                send(process,"n")
                assert not expect(stream,"input")["down"]
                send(process,"a")
                assert expect(stream,"input")["button"]==0
                time.sleep(.06)
                send(process,"g")
                assert expect(stream,"input")["button"]==14
                send(process,"b")
                assert expect(stream,"input",lambda m:m["button"]==14)["down"] is False
                request(stream,"route",route="test",id=uid)
                expect(stream,"routingChanged")
                request(stream,"profile",id=uid,motionSettings=dict(pad["motionSettings"],touch="cursor"))
                expect(stream,"profileChanged")
                request(stream,"route",route="navigate",id=uid)
                expect(stream,"routingChanged")
                send(process,"qwe")
                move=expect(stream,"cursor")
                assert move["dx"]>500 and abs(move["dy"])<.01
                request(stream,"route",route="test",id=uid)
                expect(stream,"routingChanged")
                custom=dict(pad["motionSettings"],touch="gestures",touchGain=150,scroll=True,invertX=True,
                            gestures={"tap":101,"two":102,"right":118})
                lighting=dict(pad["lighting"],mode="color",indicators=False,lowBattery=True)
                request(stream,"profile",id=uid,motionSettings=custom,lighting=lighting)
                updated=expect(stream,"profileChanged")["devices"][0]
                assert updated["motionSettings"]==custom and updated["lighting"]==lighting
                request(stream,"route",route="navigate",id=uid)
                expect(stream,"routingChanged")

                def gesture(sequence,buttons):
                    send(process,sequence)
                    for button in buttons:
                        for down in (True,False):
                            event=expect(stream,"input")
                            assert (event["button"],event["down"])==(button,down),event

                gesture("qUDW",[102])       # one action on the last release
                gesture("qKDL",[101,101])   # separate touchpads
                gesture("qwe",[118])        # remapped right swipe
                send(process,"qUVWD")
                assert expect(stream,"scroll")["value"]<0
                # A finger that moved and returned must not also tap.
                gesture("qwqDqwe",[118])
                request(stream,"route",route="test",id=uid)
                expect(stream,"routingChanged")
                request(stream,"profile",id=uid,motionSettings=pad["motionSettings"],lighting=pad["lighting"])
                expect(stream,"profileChanged")
                request(stream,"profile",id=uid,swap=True,preview=True)
                assert expect(stream,"profileChanged")["preview"]==uid
                request(stream,"confirm",id=uid,save=False)
                assert not expect(stream,"profileChanged")["devices"][0]["swap"]
                request(stream,"profile",id=uid,bindings={"2":{"tap":2,"hold":6,"double":3}},preview=True)
                assert expect(stream,"profileChanged")["preview"]==uid
                request(stream,"confirm",id=uid,save=True)
                assert not expect(stream,"profileChanged")["preview"]
                request(stream,"named",action="reset",profile="",id=uid)
                trial=expect(stream,"profileChanged")
                assert trial["preview"]==uid and not trial["devices"][0]["bindings"]
                request(stream,"confirm",id=uid,save=False)
                assert expect(stream,"profileChanged")["devices"][0]["bindings"]["2"]["double"]==3
                request(stream,"named",action="create",name="Library",id=uid)
                created=expect(stream,"profileSaved")
                profile=expect(stream,"profileChanged")["profiles"][0]["id"]
                assert created["id"]==uid and created["action"]=="create" and created["profile"]==profile
                request(stream,"named",action="associate",scope="gaming",profile=profile,id=uid)
                expect(stream,"profileChanged")
                request(stream,"named",action="duplicate",profile=profile,name="Game override",id=uid)
                names=expect(stream,"profileChanged")["profiles"]
                other=next(d["id"] for d in names if d["id"]!=profile)
                request(stream,"named",action="associate",scope="game",target="manual:test",profile=other,id=uid)
                expect(stream,"profileChanged")
                for scope, target, selected in [("game","manual:test",other),("app","manual:test",""),
                                                ("device","",""),("gaming","",profile)]:
                    request(stream,"profileRule",id=uid,scope=scope,target=target)
                    rule=expect(stream,"profileRule")
                    assert rule["scope"]==scope and rule["target"]==target and rule["profile"]==selected
                    assert "rules" not in rule
                for invalid in [dict(scope="bad"),dict(scope="app",target="   "),dict(scope="device",name="x")]:
                    request(stream,"profileRule",id=uid,**invalid)
                    assert expect(stream,"diagnostics")["reason"]=="invalid"
                request(stream,"route",route="navigate",context="gaming",id=uid)
                current=expect(stream,"routingChanged")["devices"][0]
                assert current["profile"]==profile and not current["motion"]
                send(process,"x")
                time.sleep(.04)
                send(process,"z")
                time.sleep(.05)
                send(process,"x")
                assert expect(stream,"input")["button"]==3
                send(process,"z")
                assert not expect(stream,"input")["down"]
                send(process,"x")
                assert expect(stream,"input")["button"]==6
                send(process,"z")
                assert not expect(stream,"input")["down"]
                send(process,"d")
                assert expect(stream,"input")["button"]==12
                assert expect(stream,"input")["repeat"]
                send(process,"u")
                expect(stream,"input",lambda m:not m["down"])
                request(stream,"named",action="select",profile=other,id=uid)
                assert expect(stream,"profileChanged")["devices"][0]["profile"]==other
                request(stream,"named",action="select",profile="",id=uid)
                assert expect(stream,"profileChanged")["devices"][0]["profile"]==profile
                request(stream,"route",route="shortcuts",id=uid)
                assert expect(stream,"routingChanged")["mine"]
                send(process,"abdu")
                time.sleep(.12)
                request(stream,"snapshot")
                assert json.loads(stream.readline())["type"]=="snapshot"
                send(process,"G")
                assert expect(stream,"input")["button"]==5
                send(process,"H")
                assert not expect(stream,"input")["down"]
                request(stream,"route",route="direct",context="gaming",game="manual:test")
                current=expect(stream,"routingChanged")["devices"][0]
                assert current["profile"]==other
                request(stream,"route",route="overlay")
                assert expect(stream,"diagnostics")["reason"]=="exclusive-required"
                send(process,"a")
                time.sleep(.12)
                request(stream,"snapshot")
                assert json.loads(stream.readline())["type"]=="snapshot"
                request(stream,"route",route="test")
                expect(stream,"routingChanged")
                send(process,"b")
                for number in range(2,5):
                    send(process,"+")
                    devices=expect(stream,"deviceAdded")["devices"]
                    assert len(devices)==number
                ids=[p["id"] for p in devices]
                assert len({p["model"] for p in devices})==1
                request(stream,"device",id=ids[2],player=1,mapping={"a":"b1","b":"b1"})
                assert expect(stream,"diagnostics")["reason"]=="invalid"
                request(stream,"snapshot")
                assert [p["player"] for p in expect(stream,"snapshot")["devices"]]==[1,2,3,4]
                # A stale confirmation must not swap a newly connected pad,
                # move an already reassigned pad or change the menu driver.
                for source,occupant in ((3,ids[1]),(2,ids[0]),(3,0)):
                    request(stream,"device",id=ids[2],player=1,expectedPlayer=source,expectedOccupant=occupant)
                    assert expect(stream,"diagnostics")["reason"]=="assignment"
                request(stream,"take",id=ids[1],previous=ids[3])
                assert expect(stream,"diagnostics")["reason"]=="assignment"
                request(stream,"snapshot")
                snapshot=expect(stream,"snapshot")
                assert [p["player"] for p in snapshot["devices"]]==[1,2,3,4]
                request(stream,"take",id=ids[1],previous=snapshot["navigator"])
                assert expect(stream,"navigationChanged")["navigator"]==ids[1]
                request(stream,"take",id=uid,previous=ids[1])
                assert expect(stream,"navigationChanged")["navigator"]==uid
                request(stream,"device",id=ids[2],player=1,expectedPlayer=3,expectedOccupant=ids[0])
                assert [p["player"] for p in expect(stream,"deviceChanged")["devices"]]==[3,2,1,4]
                request(stream,"device",id=ids[2],player=1,alias="Player three")
                players=expect(stream,"deviceChanged")["devices"]
                assert [p["player"] for p in players]==[3,2,1,4]
                assert players[2]["name"]=="Player three" and players[0]["name"]!="Player three"
                request(stream,"select",id=uid)
                expect(stream,"deviceChanged")
                request(stream,"profile",id=ids[2],threshold=75,preview=True)
                assert expect(stream,"diagnostics")["reason"]=="inactive"
                request(stream,"select",id=ids[2])
                expect(stream,"deviceChanged")
                request(stream,"profile",id=ids[2],threshold=75)
                players=expect(stream,"profileChanged")["devices"]
                assert players[2]["threshold"]==75 and players[0]["threshold"]==58
                request(stream,"select",id=uid)
                expect(stream,"deviceChanged")
                request(stream,"profile",id=uid,bindings={"0":{"with":0,"chord":1}})
                assert expect(stream,"diagnostics")["reason"]=="invalid"
                request(stream,"profile",id=uid,swap=True,preview=True)
                assert expect(stream,"profileChanged")["preview"]==uid
                request(stream,"route",route="suspended")
                state=expect(stream,"routingChanged")
                assert not state["preview"] and not state["devices"][0]["swap"]
                request(stream,"feedback",id=uid,strength=50)
                assert expect(stream,"diagnostics")["reason"]=="inactive"
                request(stream,"route",route="test",id=uid)
                expect(stream,"routingChanged")
                send(process,"s")
                suspended=expect(stream,"routingChanged")
                assert suspended["route"]=="suspended" and not suspended["sessionActive"]
                request(stream,"route",route="navigate")
                assert expect(stream,"diagnostics")["reason"]=="inactive"
                send(process,"v")
                assert expect(stream,"routingChanged")["route"]=="observe"
                request(stream,"route",route="test",id=uid)
                expect(stream,"routingChanged")
                request(stream,"profile",id=uid,swap=True,preview=True)
                assert expect(stream,"profileChanged")["preview"]==uid
                time.sleep(16)
                after=expect(stream,"profileChanged")
                assert not after["preview"] and not after["devices"][0]["swap"]
                request(stream,"named",action="delete",profile=profile,id=uid)
                assert len(expect(stream,"profileChanged")["profiles"])==1
                send(process,"-")
                expect(stream,"deviceRemoved")
                send(process,"r")
                wheel=expect(stream,"deviceAdded")["devices"][-1]
                assert wheel["hardware"]=="Wheel"
                assert not wheel["mapped"], wheel
                tuning=dict(low=-1,high=.75,center=.2,pedal=False,invert=True,deadzone=5)
                request(stream,"device",id=wheel["id"],rawCalibration={"0":tuning})
                assert expect(stream,"deviceChanged")["devices"][-1]["rawCalibration"]["0"]==tuning
                for invalid in [{"0":dict(tuning,low=.5)},{"32":tuning},{"0":dict(tuning,center=-1)}]:
                    request(stream,"device",id=wheel["id"],rawCalibration=invalid)
                    assert expect(stream,"diagnostics")["reason"]=="invalid"
                request(stream,"device",id=wheel["id"],layout="xbox")
                changed=expect(stream,"deviceChanged")["devices"][-1]
                assert changed["hardware"]=="Wheel" and changed["family"]=="Xbox"
                request(stream,"select",id=wheel["id"])
                expect(stream,"deviceChanged")
                sample=expect(stream,"telemetry",lambda t:t["id"]==wheel["id"])
                assert abs(sample["adjusted"][0]-(.2/1.2-.05)/.95)<.001
                request(stream,"feedback",id=wheel["id"],strength=10)
                assert expect(stream,"diagnostics")["reason"]=="unsupported"
            path=Path(folder)/".config/quickintosh/controllers-v3.json"
            assert json.loads(path.read_text())["masterVibration"]==82
            assert path.stat().st_mode & 0o077==0
            print("PASS isolated virtual SDL, profile priority, trial rollback, multi-player, hold, double, repeat, sensors and direct routing")
        finally:
            process.stdin.close()
            try:
                process.wait(5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise


if __name__=="__main__":
    check(sys.argv[1])
