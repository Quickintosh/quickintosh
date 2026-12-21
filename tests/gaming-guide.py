"""Guide hold through the real manager, using only an SDL virtual joystick."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from controller_report import connect_manager


def check(binary):
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.clear()
        os.environ.update(HOME=tmp, XDG_RUNTIME_DIR=tmp, LANG="C.UTF-8")
        with subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
            assert process.stdout.readline() == b"ready\n"
            with connect_manager() as stream:
                def receive(kind, *, measuring=False):
                    item = json.loads(stream.readline())
                    # The test route emits stick samples on its own clock.
                    # They can arrive before either acknowledgement of leaving
                    # the profile editor. No inputs or commands may be skipped.
                    while measuring and item["type"] == "telemetry":
                        assert item["id"] == uid
                        item = json.loads(stream.readline())
                    assert item["type"] == kind, (kind, item["type"], item.get("reason"))
                    return item

                def keys(sequence, delay=.22):
                    process.stdin.write(sequence.encode())
                    process.stdin.flush()
                    time.sleep(delay)

                def request(kind, **fields):
                    stream.write(json.dumps(dict(type=kind, version=1, **fields)).encode()+b"\n")

                def quiet():
                    request("snapshot")
                    receive("snapshot")

                def route(mode, guide=True, context="desktop", *, measuring=False):
                    request("route", route=mode, guide=guide, context=context)
                    state = receive("routingChanged", measuring=measuring)
                    assert state["route"] == mode
                    assert state["guide"] == (guide and (mode in {"observe", "shortcuts", "navigate"} or mode=="direct" and context=="gaming"))

                initial = receive("snapshot")
                uid = initial["devices"][0]["id"]
                route("observe")
                keys("aG")
                keys("Hb")
                time.sleep(.75)
                quiet()
                keys("G", .45)
                quiet()
                assert receive("quickGaming")["id"] == uid
                time.sleep(.88)
                quiet()
                route("navigate", False)
                keys("H")
                quiet()
                route("shortcuts")
                keys("G")
                quiet()
                keys("H")
                assert receive("input")["button"] == 5
                assert not receive("input")["down"]
                keys("G")
                assert receive("input")["button"] == 104
                keys("H")
                assert not receive("input")["down"]
                route("observe")
                keys("G")
                route("suspended", False)
                time.sleep(.9)
                quiet()
                route("observe")
                time.sleep(1)
                quiet()
                keys("H")
                route("direct")
                keys("G", 1.1)
                keys("H")
                quiet()
                route("direct", context="gaming")
                keys("aGb")
                keys("H")
                quiet()
                keys("G", 1.1)
                assert receive("quickGaming")["id"] == uid
                keys("H")
                quiet()
                route("direct", False, context="gaming")
                keys("G", 1.1)
                keys("H")
                quiet()
                route("observe", False)
                keys("G", 1.1)
                keys("H")
                quiet()
                route("test", False)
                assert initial["lastAction"] >= 120
                for code in range(114, 121):
                    request("profile", id=uid, bindings={"2":{"tap":code}})
                    receive("profileChanged", measuring=True)
                    route("navigate", False, measuring=True)
                    keys("xz")
                    for down in (True, False):
                        event = receive("input")
                        assert event["button"] == code and event["down"] == down
                    route("test", False)
                request("profile", id=uid, bindings={"2":{"tap":121}})
                assert receive("diagnostics", measuring=True)["reason"] == "invalid"
                print("PASS native console, screenshot, replay, music and keyboard bindings")
                for bad in ({"doubleTapMs": 99}, {"holdMs": 1601}, {"holdMs": None}):
                    request("profile", id=uid, **bad)
                    assert receive("diagnostics", measuring=True)["reason"] == "invalid"
                request("profile", id=uid, doubleTapMs=640, holdMs=340, sequential=True, doubleForHold=True,
                        bindings={"2":{"double":3,"hold":6}, "3":{"with":10,"chord":4,"hold":7}})
                updated = receive("profileChanged", measuring=True)["devices"][0]
                assert (updated["doubleTapMs"], updated["holdMs"]) == (640, 340)
                route("navigate", False, measuring=True)
                keys("xz", .4)
                keys("xz")
                keys("x", .46)
                keys("z")
                keys("RSYZ")  # release RB before pressing Y
                keys("YZYZ")  # short alternative to holding Y
                keys("RS", .8)  # expired first button becomes a single tap
                for code in (3, 6, 4, 7, 10):
                    for down in (True, False):
                        event = receive("input")
                        assert event["button"] == code and event["down"] == down
                quiet()
                route("test", False)
                # A held modifier must work without a tap, while the sticky
                # variant applies exactly once after releasing the modifier.
                for sticky, sequence in [(False,"RxzSxz"), (True,"RSxzxz")]:
                    request("profile", id=uid, sticky=sticky, sequential=False, doubleForHold=False,
                            bindings={"10":{"tap":103}, "2":{"layer":117}})
                    receive("profileChanged", measuring=True)
                    route("navigate", False, measuring=True)
                    keys(sequence)
                    for code in (117, 2):
                        for down in (True, False):
                            event = receive("input")
                            assert (event["button"], event["down"]) == (code, down), event
                    quiet()
                    route("test", False)
                request("profile", id=uid, bindings={"5":{"hold":-1}})
                receive("profileChanged", measuring=True)
                route("observe", measuring=True)
                keys("G", 1.1)
                keys("H")
                quiet()
                print("PASS Guide tap, hold, debounce, release, lock, desktop opt-out, direct routing and profile override")
            process.stdin.close()
            assert process.wait(5) == 0


if __name__ == "__main__":
    check(sys.argv[1])
