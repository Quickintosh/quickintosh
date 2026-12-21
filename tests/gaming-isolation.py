"""Only run inside gaming-isolation.sh with a disposable parent display."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import gaming_session


home = Path.home()
out = Path(sys.argv[1])
assert os.environ["QUICKINTOSH_ISOLATED"] == "1" and os.environ["WLR_BACKENDS"] == "headless"
assert os.environ["WAYLAND_DISPLAY"] == "wayland-2" and os.environ["XDG_RUNTIME_DIR"] == str(home/"run")
assert not os.getenv("DISPLAY") and gaming_session.compositor().is_relative_to(home/"run")
procs = []


def ctl(*args):
    return subprocess.check_output(["hyprctl", *args], text=True, timeout=3).strip()


def info(*args):
    return json.loads(ctl("-j", *args))


def wait(key, check):
    end = time.monotonic() + 16
    while True:
        try:
            value = check()
            if value:
                return value
        except (subprocess.CalledProcessError, json.JSONDecodeError) as e:
            value = str(e)
        if time.monotonic() >= end:
            raise AssertionError((key, value))
        time.sleep(.12)


def spawn(name, text=None, **extra):
    path = home/(name+".qml")
    if text:
        path.write_text("import QtQuick\nimport Quickshell\nimport Quickshell.Wayland\nShellRoot { "+text+" }\n")
    log = (out/(name+".log")).open("w")
    proc = subprocess.Popen(["qs","-p",str(path)],stdout=log,stderr=log,env=dict(os.environ,**extra))
    procs.append(proc)
    return proc


def window(name, color, **extra):
    spawn(name, 'FloatingWindow { visible:true;implicitWidth:512;implicitHeight:384;color:"#'+color+'";title:"'+name+'" }',**extra)
    return wait(name,lambda: next((item for item in info("clients") if item["title"]==name),None))


def act(action="status"):
    raw = subprocess.check_output(["qs","-p",str(home/"test.qml"),"ipc","call","test","act",action],
                                  text=True,stderr=subprocess.DEVNULL,timeout=3)
    if not raw.strip().startswith("{"): print("Unexpected IPC",action,repr(raw[:360]))
    return json.loads(raw.strip().splitlines()[-1])


def capture(name, color, output="WAYLAND-1"):
    # PPM is lossless. Inspect the whole frame so a small invading popup
    # cannot pass a simple focus assertion or center-pixel comparison.
    time.sleep(.4)
    data = subprocess.check_output(["grim","-o",output,"-t","ppm","-"],timeout=6)
    pixels = data.split(b"\n",3)[3]
    (out/(name+".ppm")).write_bytes(data)
    expected = bytes.fromhex(color)
    fraction = pixels.count(expected)*3 / len(pixels)
    print(name, f"{fraction:.1%}",pixels[len(pixels)//6*3:len(pixels)//6*3+3].hex(),flush=True)
    assert fraction > .985 and bytes.fromhex("dd1122") not in pixels, name


def options():
    keys = ["general:gaps_in","general:gaps_out","general:border_size",
          "animations:enabled","decoration:blur:enabled","decoration:rounding","decoration:shadow:enabled"]
    if os.getenv("QI_GLASS"):
        keys.extend(["plugin:hyprglass:"+key for key in ("enabled","layers:enabled","windows:live_resample","windows:background_cache")])
    return {k:info("getoption",k) for k in keys}


def run():
    assert ctl("quickgaming","status")=="idle"
    assert not ctl("configerrors")
    old = window("Desktop","333388")
    prior = info("monitors")[0]["activeWorkspace"]["name"]
    before = options()
    print("original",before, flush=True)
    for name, record in before.items():
        if name.startswith("plugin:"):
            assert record.get("bool",record.get("int",0)),(name,record)
    main = spawn("test")
    wait("shell",act)
    # The game's original workspace, focus and lifetime must survive. No
    # fallback to the home screen on a stale address or process mismatch.
    wait("foreground",lambda:info("activewindow").get("address")==old["address"])
    act(f"attach:{old['address']}:{old['pid']+1}")
    wait("stale PID rejected", lambda:act()["failed"])
    assert ctl("quickgaming","status")=="idle" and options()==before
    act("leave")
    act(f"attach:{old['address']}:{old['pid']}")
    wait("attach",lambda:act()["prepared"] and act()["shown"]==[old["address"]])
    assert info("monitors")[0]["activeWorkspace"]["name"]==prior
    assert info("activewindow")["address"]==old["address"]
    capture("attached","333388")
    parked=window("Parked","dd1122")
    assert info("activewindow")["address"]==old["address"]
    capture("attached-with-incoming","333388")
    act("leave")
    wait("attached restore",lambda:ctl("quickgaming","status")=="idle")
    assert options()==before
    assert all(w["workspace"]["name"]==prior for w in info("clients") if w["title"] in ("Parked","Desktop"))
    act("enter")
    wait("enter",lambda:act()["ready"])
    assert ctl("quickgaming","status")=="active"
    assert not gaming_session.send(gaming_session.compositor(),"leave")
    current = info("monitors")[0]["activeWorkspace"]["name"]
    assert current != prior
    reduced = options()
    print("reduced",reduced,flush=True)
    for k, record in reduced.items():
        assert record.get("bool", False) is False and record.get("int", 0)==0 and record.get("css", "0 0 0 0")=="0 0 0 0", k
    capture("home","226688")
    # A different process with an identical layer namespace and exclusive
    # keyboard request is still a foreign surface.
    enemy = spawn("foreign",'''PanelWindow {
        visible:true;anchors {top:true;left:true;right:true;bottom:true}
        WlrLayershell.namespace:"quickintosh:gaming"
        WlrLayershell.layer:WlrLayer.Overlay
        WlrLayershell.keyboardFocus:WlrKeyboardFocus.Exclusive
        exclusiveZone:-1;color:"#dd1122"
    }''')
    wait("overlay",lambda:json.dumps(info("layers")).count("quickintosh:gaming")>=2)
    window("Unrelated","dd1122")
    assert info("monitors")[0]["activeWorkspace"]["name"]==current
    capture("foreign","226688")
    if os.getenv("QI_MULTI"):
        assert ctl("output","create","wayland","GAMING-SECOND")=="ok"
        wait("second monitor",lambda:len(info("monitors"))==2)
        capture("secondary","08090d","GAMING-SECOND")
        capture("primary","226688")
    def remember(client, valid):
        act("remember:"+client["address"]+":"+str(client["pid"] if valid else client["pid"]+1))
        wait("background validation",lambda:act()["result"]==("remember:"+client["address"] if valid else "failed"))
    remember(old,False)
    remember(old,True)
    assert not act()["shown"] and info("monitors")[0]["activeWorkspace"]["name"]==current
    capture("background-registered","226688")
    act("expect")
    expected_token = wait("initial token",lambda:act()["token"])
    helper=window("Helper","dd1122",QUICKGAMING_LAUNCH=expected_token)
    wait("expected app ID",lambda:helper["address"] in act()["pending"])
    assert not act()["shown"]
    act("reset")
    act("launch")
    token = wait("token",lambda:act()["token"])
    assert len(token)==32
    pending = window("Unidentified","dd1122")
    wait("candidate",lambda:pending["address"] in act()["pending"])
    game = window("Game","338855",QUICKGAMING_LAUNCH=token)
    wait("game",lambda:game["address"] in act()["shown"])
    act("hide")
    capture("game","338855")
    wait("focused",lambda:info("activewindow").get("address")==game["address"])
    window("Incoming","dd1122")
    inherited=window("Inherited","dd1122",QUICKGAMING_LAUNCH=token)
    assert inherited["pid"] != game["pid"] and inherited["class"] == game["class"]
    assert inherited["workspace"] != game["workspace"]
    assert act()["shown"]==[game["address"]] and not act()["pending"]
    act("pick:"+pending["address"])
    capture("playing","338855")
    assert act()["shown"]==[game["address"]]
    if os.getenv("QI_MULTI"):
        capture("playing-secondary","08090d","GAMING-SECOND")
        assert ctl("output","remove","GAMING-SECOND")=="ok"
        wait("single monitor",lambda:len(info("monitors"))==1)
        capture("primary-restored","338855")
    assert info("activewindow").get("address")==game["address"]
    assert not gaming_session.send(gaming_session.compositor(),"reset")
    act("cover")
    capture("menu","226688")
    def transition(operation, client, ok=True):
        request = operation+":"+client["address"]
        act(request)
        wait(operation,lambda:act()["result"]==(request if ok else "failed"))
    transition("restore",pending,False)
    transition("close",pending,False)
    transition("store",game)
    act("launch")
    extra_token = wait("second launch",lambda:act()["token"] not in ("",token) and act()["token"])
    other = window("Second Game","778844",QUICKGAMING_LAUNCH=extra_token)
    wait("second game",lambda:other["address"] in act()["shown"])
    act("hide")
    transition("focus",other)
    capture("secondary-game","778844")
    transition("focus",game,False)
    transition("close",game,False)
    act("cover")
    transition("restore",game)
    act("hide")
    transition("focus",game)
    wait("return focus",lambda:info("activewindow").get("address")==game["address"])
    capture("first-return","338855")
    act("cover")
    transition("restore",old)
    transition("focus",old)
    assert info("monitors")[0]["activeWorkspace"]["name"]==prior
    capture("restored-old-menu","226688")
    transition("restore",game)
    assert info("monitors")[0]["activeWorkspace"]["name"]==current
    transition("restore",other)
    act("hide")
    transition("focus",other)
    transition("close",other)
    wait("closed",lambda:other["address"] not in act()["shown"])
    act("cover")
    act("reset")
    transition("restore",game)
    act("reset")
    act("hide")
    capture("background","08090d")
    act("launch")
    wait("new token",lambda:act()["token"] not in ("",token))
    controlled = window("Pick","553388")
    wait("picker",lambda:controlled["address"] in act()["pending"])
    act("pick:"+controlled["address"])
    wait("chosen",lambda:controlled["address"] in act()["shown"])
    capture("picked","553388")
    enemy.terminate()
    enemy.wait(timeout=4)
    act("leave")
    wait("restore",lambda:ctl("quickgaming","status")=="idle")
    assert info("monitors")[0]["activeWorkspace"]["name"]==prior
    assert all(any(w["address"]==item["address"] and w["workspace"]["name"]==prior for w in info("clients")) for item in (old,parked))
    after = options()
    print("restored",after,flush=True)
    assert after == before
    # Restoring a game that lives on the original workspace must not lose a
    # special workspace which was open before the lease. Cover both a normal
    # exit and loss of the client which owns the lease.
    notes = window("Notes","775588")
    wait("notes focused",lambda:info("activewindow").get("address")==notes["address"])
    ctl("dispatch",'hl.dsp.window.move({ workspace = "special:quickgaming-test" })')
    def special():
        return info("monitors")[0]["specialWorkspace"]["address"]
    wait("notes assigned",lambda:any(w["address"]==notes["address"] and
                                     w["workspace"].get("address")=="special:quickgaming-test" for w in info("clients")))
    if not special():
        ctl("dispatch",'hl.dsp.workspace.toggle_special("quickgaming-test")')
    wait("special visible",lambda:special()=="special:quickgaming-test")
    act("enter")
    wait("special hidden",lambda:act()["ready"] and not special())
    remember(old,True)
    transition("restore",old)
    wait("returned to original workspace",lambda:info("monitors")[0]["activeWorkspace"]["name"]==prior)
    assert not special()
    act("leave")
    wait("special restored",lambda:ctl("quickgaming","status")=="idle" and special()=="special:quickgaming-test")
    assert options()==before
    act("enter")
    wait("second",lambda:act()["ready"] and not special())
    assert ctl("reload")=="ok"
    wait("profile after reload",lambda:options()==reduced)
    capture("reloaded","226688")
    remember(old,True)
    transition("restore",old)
    assert not special()
    main.kill()
    main.wait(timeout=4)
    wait("watchdog",lambda:ctl("quickgaming","status")=="idle")
    assert info("monitors")[0]["activeWorkspace"]["name"]==prior and options()==before
    assert special()=="special:quickgaming-test"
    print("PASS scoped window admission, exclusive overlays, switching, reset, restoration and crash recovery")


try:
    run()
finally:
    for proc in reversed(procs):
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
