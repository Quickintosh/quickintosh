"""Private D-Bus integration. This test refuses to talk to the system bus."""
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import threading
import unittest

from jeepney import (DBusAddress, HeaderFields, MessageType, message_bus, new_method_return, new_error,
                     new_signal)
from jeepney.wrappers import unwrap_msg
from jeepney.io.blocking import open_dbus_connection

modules = Path(__file__).resolve().parents[1]/"modules/quickintosh/controllers/backends"
sys.path.insert(0, str(modules))
import plumber as ip

PAD = ip.ROOT+"/CompositeDevice0"
ENDPOINT = ip.ROOT+"/devices/target/dbus0"
NODE = "/dev/input/event7801"
ORIGINAL = {"version":1, "kind":"DeviceProfile", "name":"Original", "mapping":[]}


class Service:
    def __init__(self):
        self.bus = open_dbus_connection("SESSION")
        self.profile = dict(ORIGINAL)
        self.state = {"GamepadOrder": ("as", [PAD]), "SourceDevicePaths": ("as", [NODE]),
                      "DbusDevices": ("as", [ENDPOINT]), "DeviceClass": ("s", "joystick"),
                      "TargetDevices": ("as", ["gamepad0"]), "DevicePath": ("s", NODE),
                      "PersistentId": ("s", "fixture"), "InterceptMode": ("u", 0),
                      "Capabilities": ("as", ["Gamepad:Button:"+k for k in ("Guide","South","East")]),
                      "TargetCapabilities": ("as", ["Keyboard:KeySpace","Gamepad:Button:East"])}
        response = unwrap_msg(self.bus.send_and_get_reply(message_bus.RequestName(ip.SERVICE,4), timeout=1))
        assert response == (1,)
        self.pending = []
        self.stop = threading.Event()
        self.worker = threading.Thread(target=self.run, daemon=True)
        self.worker.start()

    def close(self):
        self.stop.set()
        self.worker.join(timeout=2)
        self.bus.close()

    def run(self):
        while not self.stop.is_set():
            if self.pending:
                name, value = self.pending.pop(0)
                if name == "ui_guide" and value > .5:
                    self.state["InterceptMode"] = ("u", 2)
                sender = DBusAddress(ENDPOINT, interface="org.shadowblip.Input.DBusDevice")
                self.bus.send(new_signal(sender, "InputEvent","sd",(name,value)))
            try:
                m = self.bus.receive(timeout=.01)
            except TimeoutError:
                continue
            if m.header.message_type != MessageType.method_call:
                continue
            method = m.header.fields[HeaderFields.member]
            if method == "Get" and m.body[1] in self.state:
                r = new_method_return(m,"v",(self.state[m.body[1]],))
            elif method == "Get" and m.body[1] == "ProfileName":
                r = new_method_return(m, "v", (("s", self.profile["name"]),))
            elif method == "Set" and m.body[1] == "InterceptMode":
                self.state["InterceptMode"] = m.body[2]
                r = new_method_return(m)
            elif method == "GetProfileYaml":
                r = new_method_return(m, "s", (json.dumps(self.profile),))
            elif method == "LoadProfileFromYaml":
                self.profile = json.loads(m.body[0])
                r = new_method_return(m)
            else:
                r = new_error(m,"org.example.Invalid")
            self.bus.send(r)


class Managed(unittest.TestCase):
    def setUp(self):
        self.server=Service()
        self.addCleanup(self.server.close)
        self.client=open_dbus_connection("SESSION")
        self.addCleanup(self.client.close)

    def device(self):
        return ip.Device(self.client, lambda node: node==NODE)

    def test_shared(self):
        with self.assertRaises(ip.Unavailable):
            ip.Device(self.client)
        self.server.state["DeviceClass"]=("s","keyboard")
        with self.assertRaises(ip.Unavailable):
            self.device()
        self.server.state["DeviceClass"]=("s","joystick")
        self.server.state["GamepadOrder"]=("as",[PAD, PAD+"1"])
        with self.assertRaises(ip.Unavailable):
            self.device()
        self.assertEqual(self.server.profile,ORIGINAL)

    def test_mapping(self):
        for illegal in ["key:Alt+F4","command:echo","mouse:Button0","button:Guide","key:LeftMeta+R","key:Q+W"]:
            with self.assertRaises(ValueError):
                ip.rules({"button:South":illegal})
        with self.assertRaises(ValueError):
            ip.rules({"button:Guide":"off"})
        device=self.device()
        with self.assertRaises(ip.Unavailable):
            device.begin({"button:South":"mouse:Left"})
        self.assertEqual(self.server.profile,ORIGINAL)
        device.begin({"button:South":"key:Space"})
        self.assertEqual(self.server.profile["mapping"][0]["target_events"],[{"keyboard":"KeySpace"}])
        device.overlay(True)
        self.assertEqual(self.server.state["InterceptMode"],("u",2))
        self.assertEqual(device.event("ui_back",1),{"button":1,"down":True})
        self.assertIsNone(device.event("ui_back",1))
        device.overlay(False)
        self.assertEqual(self.server.state["InterceptMode"],("u",1))
        device.restore()
        self.assertEqual(self.server.state["InterceptMode"],("u",0))
        self.assertEqual(self.server.profile,ORIGINAL)

    def test_external_changes(self):
        device=self.device()
        device.begin({})
        self.server.profile={**ORIGINAL, "name":"Another application"}
        with self.assertRaises(ip.Unavailable):
            device.verify()
        with self.assertRaises(ip.Unavailable):
            device.restore()
        self.assertEqual(self.server.profile["name"],"Another application")

    def test_restore_interception_after_external_reset(self):
        device = self.device()
        device.begin({})
        device.overlay(True)
        self.server.profile = dict(ORIGINAL)
        device.restore()
        self.assertEqual(self.server.state["InterceptMode"], ("u", 0))
        self.assertFalse(device.active or device.intercepted or device.changed)
        device.restore()

    def test_no_interception_ownership(self):
        device = self.device()
        device.changed = True
        self.server.state["InterceptMode"] = ("u", 2)
        with self.assertRaises(ip.Unavailable):
            device.restore()
        self.assertEqual(self.server.state["InterceptMode"], ("u", 2))

    def test_capability_failure_preserves_specific_reason(self):
        code = """
import plumber
plumber.hidden_source = lambda p: p == "/dev/input/event7801"
try:
    plumber.run()
except plumber.Unavailable as exc:
    plumber.output(dict(error=str(exc)))
"""
        env = {**os.environ,"DBUS_SYSTEM_BUS_ADDRESS":os.environ["DBUS_SESSION_BUS_ADDRESS"]}
        output = subprocess.check_output([sys.executable, "-c", code, "--guard"],cwd=modules,env=env,
                                       input=b'{"button:South":"mouse:Left"}\n',timeout=4)
        self.assertEqual(json.loads(output), {"error":"capability"})
        self.assertEqual(self.server.profile, ORIGINAL)

    def test_controller_edges_require_interception(self):
        device = self.device()
        device.begin({})
        events = dict(ui_accept=0, ui_back=1, ui_action=2, ui_context=3,
                      ui_option=6, ui_quick=15, ui_osk=119, ui_screenshot=116)
        for key in events:
            self.assertIsNone(device.event(key, 1))
        device.overlay(True)
        for key, code in events.items():
            self.assertEqual(device.event(key, 1), {"button":code, "down":True})
            self.assertIsNone(device.event(key, .96))
        for key, code in events.items():
            self.assertEqual(device.event(key, 0), {"button":code, "down":False})
        self.assertIsNone(device.event("ui_unknown", 1))
        device.overlay(False)
        self.assertIsNone(device.event("ui_screenshot", 1))
        device.restore()
        self.assertEqual(self.server.profile, ORIGINAL)

    def test_restore_on_eof(self):
        code='import plumber;plumber.hidden_source=lambda p:p=="/dev/input/event7801";plumber.run()'
        env={**os.environ,"DBUS_SYSTEM_BUS_ADDRESS":os.environ["DBUS_SESSION_BUS_ADDRESS"]}
        with subprocess.Popen([sys.executable,"-c",code,"--guard"],cwd=modules,env=env,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0) as proc:
            def line():
                if not select.select([proc.stdout],[],[],3)[0]:
                    raise TimeoutError()
                return json.loads(proc.stdout.readline())
            try:
                proc.stdin.write(b'{"button:South":"button:East"}\n')
                self.assertEqual(line(),{"managed":True})
                self.server.pending.extend([("ui_guide",1.),("ui_guide",0.),("ui_left",1.),("ui_left",0.)])
                self.assertEqual(line(),{"overlay":True})
                self.assertEqual(line(),{"button":5,"down":False})
                self.assertEqual(line(),{"button":13,"down":True})
                self.assertEqual(line(),{"button":13,"down":False})
                proc.stdin.close()
                self.assertEqual(line(),{"restored":True})
                self.assertEqual(proc.wait(3),0)
                self.assertEqual(self.server.profile,ORIGINAL)
                self.assertEqual(self.server.state["InterceptMode"],("u",0))
            finally:
                if not proc.stdin.closed:
                    proc.stdin.close()
                try:
                    proc.wait(3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise


if __name__=="__main__":
    if not os.getenv("QI_PRIVATE_BUS"):
        with tempfile.TemporaryDirectory(prefix='qi-plumber-') as root:
            args = ["dbus-run-session"]
            if os.environ.get("QI_BUS_CONFIG"):
                args.append("--config-file="+os.environ["QI_BUS_CONFIG"])
            raise SystemExit(subprocess.call([*args,"--",sys.executable, str(Path(__file__).absolute())],
                       env={"HOME":root,"XDG_RUNTIME_DIR":root,"PATH":os.environ["PATH"],"LANG":"C.UTF-8",
                        "DBUS_SYSTEM_BUS_ADDRESS":"unix:path="+root+"/blocked", "QI_PRIVATE_BUS":root,
                        "TMPDIR":tempfile.gettempdir(), "PYTHONPATH":os.getenv("PYTHONPATH","")}))
    assert os.environ.get("DBUS_SYSTEM_BUS_ADDRESS")=="unix:path="+os.environ["QI_PRIVATE_BUS"]+"/blocked"
    home=Path(os.environ["HOME"])
    assert home==Path(os.environ["QI_PRIVATE_BUS"])==Path(os.environ["XDG_RUNTIME_DIR"])
    assert home.parent==Path(tempfile.gettempdir()) and home.name.startswith("qi-plumber-")
    assert not home.is_symlink() and home.stat().st_uid==os.getuid() and home.stat().st_mode & 0o077==0
    unittest.main()
