"""QuickGaming's private Sunshine profile. No global service or router changes."""
import base64
import fcntl
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import time

ROOT = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")/"quickintosh"/"tv"
UNIT = "quickintosh-tv.service"
CERT = ROOT/"server.pem"
SECRET = ROOT/"secret"


def prepare():
    cli = shutil.which("quickintosh")
    if not cli:
        raise RuntimeError("launcher")
    import shlex
    app = {"name": "QuickGaming", "detached": [shlex.quote(cli) + " ipc call rice gaming"]}
    (ROOT/"apps.json").write_text(json.dumps({"env": {}, "apps": [app]}))
    settings = dict(file_apps=ROOT/"apps.json", file_state=ROOT/"state.json",
                    credentials_file=ROOT/"login.json", cert=CERT, pkey=ROOT/"key.pem",
                    log_path=ROOT/"sunshine.log", origin_web_ui_allowed="pc",
                    upnp="disabled", system_tray="disabled", sunshine_name="QuickGaming · " + socket.gethostname(),
                    capture="wlr", gamepad="xone")
    (ROOT/"sunshine.conf").write_text("".join(f"{k} = {v}\n" for k,v in settings.items()))
    if not SECRET.exists():
        SECRET.write_text(secrets.token_urlsafe(36))


def api(endpoint, payload=None):
    # Only trust this profile's own self-signed certificate, even on loopback.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.load_verify_locations(cafile=str(CERT))
    ctx.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    conn = http.client.HTTPSConnection("127.0.0.1", 47990, timeout=2, context=ctx)
    auth = base64.b64encode(("quickgaming:" + SECRET.read_text()).encode()).decode()
    headers = {"Authorization": "Basic " + auth, "Content-Type": "application/json",
               "Origin": "https://localhost:47990"}
    try:
        conn.request("GET" if payload is None else "POST", "/api/" + endpoint,
                     None if payload is None else json.dumps(payload), headers)
        response = conn.getresponse()
        if response.status == 404 and endpoint == "pin" and payload is None:
            return {}  # Older releases only support POST.
        if response.status != 200:
            raise RuntimeError("api")
        return json.loads(response.read(1048576))
    finally:
        conn.close()


def pair(pin):
    if not re.fullmatch(r"[0-9]{4}", pin):
        return False
    pending = api("pin")
    request = {"pin": pin, "name": "QuickGaming TV"}
    if "pairings" in pending:
        if len(pending["pairings"]) != 1:
            return False
        request["pairing_id"] = pending["pairings"][0]["id"]
    return api("pin", request).get("status") in (True, "true")


def active():
    return subprocess.run(["systemctl","--user","is-active","--quiet",UNIT],timeout=4).returncode == 0


def stop():
    subprocess.run(["systemctl","--user","stop",UNIT],timeout=15,check=True)


def start():
    if not os.access("/dev/uinput", os.W_OK):
        raise RuntimeError("input")
    binary = shutil.which("sunshine")
    if not binary or not os.getenv("WAYLAND_DISPLAY"):
        raise RuntimeError("host")
    prepare()
    env = ["--setenv="+key for key in ("PATH","WAYLAND_DISPLAY","DISPLAY","XDG_RUNTIME_DIR",
           "XDG_CONFIG_HOME","PULSE_SERVER","LD_LIBRARY_PATH","LIBVA_DRIVERS_PATH",
           "LIBGL_DRIVERS_PATH","__EGL_VENDOR_LIBRARY_FILENAMES") if os.getenv(key)]
    subprocess.run(["systemd-run","--user","--quiet","--collect","--unit="+UNIT,
                    "--property=PartOf=graphical-session.target","--property=UMask=0077",
                    "--property=Type=exec",*env,binary,str(ROOT/"sunshine.conf")],check=True,timeout=8)
    try:
        deadline = time.monotonic()+15
        while True:
            try:
                if not (ROOT/"login.json").exists():
                    password = SECRET.read_text()
                    api("password", {"newUsername":"quickgaming","newPassword":password,
                                     "confirmNewPassword":password})
                if api("clients/list").get("status") in (True, "true"):
                    return
            except (OSError, http.client.HTTPException):
                pass
            if time.monotonic() >= deadline or not active():
                raise RuntimeError("host")
            time.sleep(.35)
    except Exception:
        if active():
            stop()
        raise


def address():
    # A UDP route lookup does not send a packet.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        except OSError:
            return socket.gethostname()


def handle(action, pin):
    if action == "stop":
        if active():
            stop()
    elif action == "start":
        if not active():
            start()
    elif action == "pair":
        if not active() or not pair(pin):
            return {"active":active(),"error":"pin"}
    elif action == "forget":
        if not active() or api("clients/unpair-all",{}).get("status") not in (True,"true"):
            raise RuntimeError("api")
    elif action != "status":
        raise ValueError()
    if not active():
        return {"active":False}
    clients = api("clients/list").get("named_certs") or []
    return {"active":True,"address":address(),"clients":len(clients),"paired":action=="pair"}


def main():
    os.umask(0o077)
    request = json.loads(sys.stdin.readline(512))
    if request["action"] == "status" and not ROOT.exists():
        print(json.dumps({"active":False}))
        return
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (ROOT/"lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:
            result = handle(request["action"],request.get("pin",""))
        except (RuntimeError,ValueError,OSError,subprocess.SubprocessError,http.client.HTTPException) as exc:
            result = {"error":"input" if str(exc)=="input" else "host","active":active()}
        print(json.dumps(result))


if __name__ == "__main__":
    main()
