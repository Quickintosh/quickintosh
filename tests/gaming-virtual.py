"""Exercise profiles and button/axis processing on an in-process SDL virtual pad."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from controller_profiles import DEFAULT, transfer
from controller_report import connect_manager, report


def start():
    process = subprocess.Popen([sys.argv[1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    assert process.stdout.readline() == b"ready\n"
    return process


def stop(process):
    process.stdin.close()
    try:
        assert process.wait(5) == 0
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        raise


with tempfile.TemporaryDirectory() as home:
    os.environ.clear()
    os.environ.update(HOME=home,XDG_RUNTIME_DIR=home,LANG="C.UTF-8")
    profile = dict(DEFAULT,swap=True,invert=True,threshold=70,west=6,
                   calibration=dict(DEFAULT["calibration"],inner=12,outer=5,radial=True))
    manager = start()
    try:
        assert report()["devices"][0]["virtual"]
        assert transfer(1)["threshold"] == 58
        assert transfer(1,dict(version=1,swap=True,invert=False,threshold=50))["threshold"] == 50
        assert transfer(1,profile) == profile
        with connect_manager() as stream:
            assert json.loads(stream.readline())["route"] == "observe"
            stream.write(b'{"version":1,"type":"route","route":"navigate"}\n')
            assert json.loads(stream.readline())["route"] == "navigate"
            for code, button, down in [(b"a",1,True),(b"b",1,False),(b"y",11,True)]:
                manager.stdin.write(code)
                manager.stdin.flush()
                event = json.loads(stream.readline())
                assert (event["type"],event["button"],event["down"]) == ("input",button,down),event
    finally:
        stop(manager)
    manager = start()
    try:
        assert transfer(1) == profile
    finally:
        stop(manager)
print("Virtual profile, persistence, button order and axis inversion passed")
