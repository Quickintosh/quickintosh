"""Launch a temporary test binary through the assembled library without a desktop."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

script = Path(sys.argv[1]).resolve()/"tahoedock/games.py"
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    env = {"HOME":folder,"XDG_CONFIG_HOME":folder,"XDG_STATE_HOME":str(root/"state"),
           "XDG_DATA_HOME":folder,"XDG_DATA_DIRS":folder,"LANG":"C.UTF-8"}
    marker = root/"result"
    binary = root/"record arguments.py"
    binary.write_text("""import json,os,sys
with open("result","w") as output:
    json.dump([os.getcwd(),*sys.argv[1:]],output)
""")
    arguments = ["two words","; touch unexpected","$(false)","áéç"]
    config = root/"quickintosh/games.json"
    config.parent.mkdir()
    config.write_text(json.dumps({"version":1,"manual":{"sample":{
        "name":"Local example","argv":[sys.executable,str(binary),*arguments],"cwd":folder
    }}}))
    def run(action):
        entries = json.loads(subprocess.check_output([sys.executable,script,action,"manual:sample"],env=env))
        return next(row for row in entries if row["uid"]=="manual:sample")
    assert not run("list")["recent"]
    assert not run("launch")["recent"]
    for _ in range(100):
        if marker.exists() and marker.stat().st_size:
            break
        time.sleep(.05)
    assert json.loads(marker.read_text()) == [folder,*arguments]
    assert not (root/"unexpected").exists()
    assert not run("list")["recent"]
    assert json.loads(subprocess.check_output([sys.executable,script,"opened","manual:sample"],env=env))
    assert run("list")["recent"]>0
print("Launch, working directory, argument separation and separate window confirmation passed")
