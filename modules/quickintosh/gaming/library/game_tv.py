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


OPTIONS = {
    "mode": ("full", "view", "keyboard", "mouse", "controller", "desktop"),
    "gamepad": ("xone", "ds5", "switch", "auto"),
    "encoder": ("auto", "vaapi", "nvenc", "software"),
    "max_bitrate": (0, 10000, 20000, 40000, 80000),
    "stream_audio": ("enabled", "disabled"),
}


def preferences():
    path = ROOT/"remote.json"
    values = json.loads(path.read_text()) if path.exists() else {}
    return {k: values.get(k) if values.get(k) in options else options[0]
            for k, options in OPTIONS.items()}


def save(values):
    temp = ROOT/"remote.tmp"
    temp.write_text(json.dumps(values))
    temp.replace(ROOT/"remote.json")


def prepare():
    cli = shutil.which("quickintosh")
    if not cli:
        raise RuntimeError("launcher")
    import shlex
    app = {"name": "QuickGaming", "detached": [shlex.quote(cli) + " ipc call rice gaming"]}
    apps = [{"name": "Desktop"}, app]
    (ROOT/"apps.json").write_text(json.dumps({"env": {}, "apps": apps}))
    settings = dict(file_apps=ROOT/"apps.json", file_state=ROOT/"state.json",
                    credentials_file=ROOT/"login.json", cert=CERT, pkey=ROOT/"key.pem",
                    log_path=ROOT/"sunshine.log", origin_web_ui_allowed="pc",
                    upnp="disabled", system_tray="disabled", sunshine_name="QuickGaming · " + socket.gethostname(),
                    capture="wlr", lan_encryption_mode=1, native_pen_touch="disabled")
    options = preferences()
    mode = options.pop("mode")
    for key in ("keyboard", "mouse", "controller"):
        allowed = mode in ("full", key) or (mode == "desktop" and key != "controller")
        settings[key] = "enabled" if allowed else "disabled"
    if options["encoder"] == "auto":
        del options["encoder"]
    settings.update(options)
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
    request = {"pin": pin, "name": "Moonlight"}
    if "pairings" in pending:
        if len(pending["pairings"]) != 1:
            return False
        request["pairing_id"] = pending["pairings"][0]["id"]
    return api("pin", request).get("status") in (True, "true")


def active():
    return subprocess.run(["systemctl","--user","is-active","--quiet",UNIT],timeout=4).returncode == 0


def stop():
    subprocess.run(["systemctl","--user","stop",UNIT],timeout=15,check=True)


def start(persistent=False):
    if preferences()["mode"] != "view" and not os.access("/dev/uinput", os.W_OK):
        raise RuntimeError("input")
    binary = shutil.which("sunshine")
    if not binary or not os.getenv("WAYLAND_DISPLAY"):
        raise RuntimeError("host")
    prepare()
    env = ["--setenv="+key for key in ("PATH","WAYLAND_DISPLAY","DISPLAY","XDG_RUNTIME_DIR",
           "XDG_CONFIG_HOME","PULSE_SERVER","LD_LIBRARY_PATH","LIBVA_DRIVERS_PATH",
           "LIBGL_DRIVERS_PATH","__EGL_VENDOR_LIBRARY_FILENAMES") if os.getenv(key)]
    if persistent:
        env.append("--setenv=QUICKINTOSH_REMOTE=1")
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


def handle(action, pin, request=None):
    request = request or {}
    enabled = ROOT/"enabled"
    if action in ("allow","revoke"):
        helper = Path(__file__).resolve().with_name("game_lan.py")
        if not helper.is_relative_to("/nix/store") or not helper.is_file():
            raise RuntimeError("firewall")
        if action == "allow" and not active():
            raise RuntimeError("firewall")
        code = subprocess.run(["/run/wrappers/bin/pkexec", sys.executable, "-I",
                               str(helper), action], timeout=120).returncode
        if code:
            raise RuntimeError("firewall")
        marker = ROOT/"lan-boot"
        if action == "allow":
            marker.write_text(Path("/proc/sys/kernel/random/boot_id").read_text())
        else:
            marker.unlink(missing_ok=True)
    elif action == "restore":
        if enabled.exists() and not active():
            start(True)
    elif action == "enable":
        if not enabled.exists() or not active():
            if active():
                stop()
            start(True)
            enabled.touch(mode=0o600)
    elif action == "configure":
        key, index = request["key"], request["index"]
        if key not in OPTIONS or type(index) is not int or not 0 <= index < len(OPTIONS[key]):
            raise ValueError()
        if key == "gamepad" and index == 1 and not os.access("/dev/uhid", os.W_OK):
            raise RuntimeError("uhid")
        old = preferences()
        values = dict(old)
        values[key] = OPTIONS[key][index]
        running = active()
        if running:
            stop()
        save(values)
        if running:
            try:
                start(enabled.exists())
            except Exception:
                save(old)
                start(enabled.exists())
                raise
    elif action == "remove":
        if not active() or api("clients/unpair", {"uuid":request["uuid"]}).get("status") not in (True,"true"):
            raise RuntimeError("api")
    elif action in ("disable","stop"):
        enabled.unlink(missing_ok=True)
        if active():
            stop()
    elif action == "start":
        if not active():
            start(enabled.exists())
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
    return {"active":True,"address":address(),"devices":clients,"clients":len(clients),"paired":action=="pair"}


def main():
    os.umask(0o077)
    request = {"action":"restore"} if sys.argv[1:] == ["restore"] else json.loads(sys.stdin.readline(2048))
    if request["action"] == "restore" and not (ROOT/"enabled").exists():
        return
    if request["action"] == "status" and not ROOT.exists():
        print(json.dumps({"active":False}))
        return
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (ROOT/"lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:
            result = handle(request["action"],request.get("pin",""),request)
        except (RuntimeError,ValueError,OSError,subprocess.SubprocessError,http.client.HTTPException) as exc:
            result = {"error":str(exc) if str(exc) in ("input","uhid","firewall") else "host","active":active()}
        marker = ROOT/"lan-boot"
        result["lan"] = marker.exists() and marker.read_text() == Path("/proc/sys/kernel/random/boot_id").read_text()
        result["firewall"] = Path("/run/current-system/sw/bin/iptables").exists() and Path("/run/wrappers/bin/pkexec").exists()
        result["enabled"] = (ROOT/"enabled").exists()
        result["options"] = {k: OPTIONS[k].index(v) for k,v in preferences().items()}
        print(json.dumps(result))


if __name__ == "__main__":
    main()
