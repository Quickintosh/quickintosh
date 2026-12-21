"""Wi-Fi transaction and input tests, without access to the system bus."""
import json
import os
import pwd
from unittest import mock
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"modules/quickintosh/gaming/library"))
import game_network as nm


class Stub(nm.Network):
    def __init__(self):
        self.calls = []
        self.failure = ""
        self.flags = 0x100
        self.auth = "wpa-psk"
        self.current = "/old"
        self.available = ["/existing"]
        self.accept = True

    def call(self, path, interface, method, signature=None, values=()):
        from gi.repository import GLib
        self.calls.append((path, method, values))
        if signature:
            GLib.Variant(signature, values)
        if method == self.failure:
            raise nm.NetworkError("permission")
        if method == "GetDevices":
            return ["/ethernet", "/radio"],
        if method == "GetAllAccessPoints":
            return ["/beacon"],
        if method == "Get":
            name = values[-1]
            return {"DeviceType": 2 if path == "/radio" else 1,
                    "Managed": True, "AvailableConnections": self.available,
                    "ActiveConnection": self.current, "ActiveAccessPoint": "/now", "Ssid": b"Casa",
                    "HwAddress": "02:00:00:00:00:01", "State": 2 if self.accept else 4}[name],
        if method == "GetAll":
            return {"Ssid": list("Andar 2".encode()), "Mode": 2,
                    "Flags": 0, "RsnFlags": self.flags},
        if method == "GetSettings":
            return {nm.SSID: {"ssid": list("Andar 2".encode())}, nm.SECURITY: {"key-mgmt": self.auth}},
        if method == "CheckpointCreate":
            return "/guard",
        if method == "AddAndActivateConnection2":
            self.current = "/active"
            return "/new", self.current, {}
        if method == "ActivateConnection":
            self.current = "/active"
            return self.current,
        if method in ("Save", "CheckpointDestroy", "Delete", "DeactivateConnection", "CheckpointRollback"):
            return ()
        raise AssertionError(method)

    def matching(self, name):
        return [call for call in self.calls if call[1] == name]


class PrivateProfile(Stub):
    def __init__(self):
        super().__init__()
        self.user = "user:" + pwd.getpwuid(os.getuid()).pw_name + ":"
        self.connection = {"permissions": [self.user], "type": nm.SSID,
                           "uuid": "00000000-0000-4000-8000-000000000123"}
        self.access = "/beacon"
        self.props = {"Unsaved": False, "Flags": 0, "ActiveConnections": ["/old"],
                      "Connection": "/existing", "ConnectivityCheckEnabled": True,
                      "Ip4Connectivity": 3, "Ip6Connectivity": 0}

    def call(self, path, interface, method, signature=None, values=()):
        if method == "Get" and values[-1] in self.props:
            return self.props[values[-1]],
        if method == "Get" and values[-1] == "ActiveAccessPoint":
            return self.access,
        if method == "CheckConnectivity":
            self.calls.append((path, method, values))
            return 4,
        response = super().call(path, interface, method, signature, values)
        if method == "GetSettings":
            response[0]["connection"] = self.connection
        return response


class Management(unittest.TestCase):
    def setUp(self):
        self.network = PrivateProfile()
        self.data = dict(name="Andar 2", address="02:00:00:00:00:01", mode="wpa-psk")
        self.start = self.network.run(dict(self.data, op="details"))
        self.edit = dict(self.data, op="change", stamp=self.start["stamp"], key="auto", value=False)
        self.forget = dict(self.data, op="forget", stamp=self.start["stamp"], confirmed=True)

    def test_private_settings_only(self):
        self.assertEqual(set(self.start), {"stamp", "active", "known", "metered", "auto"})
        self.assertTrue(self.start["auto"])
        self.assertEqual(self.start["metered"], 0)
        self.assertNotIn(self.network.connection["uuid"], json.dumps(self.start))
        self.assertFalse(self.network.matching("GetSecrets"))
        self.assertFalse(self.network.matching("CheckConnectivity"))
        self.assertFalse(self.network.matching("Delete"))

    def test_ineligible_profile(self):
        patch = {"type": "ethernet", "uuid": "broken", "read-only": True}
        for changes in ([{k: v} for k, v in patch.items()] +
                        [{"permissions": p} for p in ([], ["user:other:"], ["user:other:", self.network.user])]):
            with self.subTest(list(changes)), mock.patch.dict(self.network.connection, changes):
                self.assertNotIn("stamp", self.network.run(dict(self.data, op="details")))
                with self.assertRaisesRegex(nm.NetworkError, "changed"):
                    self.network.run(self.forget)
        for changes in ({"Unsaved": True}, {"Flags": 4}, {"Connection": "/second"},
                        {"ActiveConnections": ["/old", "/another"]}):
            with self.subTest(list(changes)), mock.patch.dict(self.network.props, changes):
                self.assertNotIn("stamp", self.network.run(dict(self.data, op="details")))
        self.assertFalse(self.network.matching("Delete"))

    def test_no_edit_or_removal_after_switch(self):
        with mock.patch.object(nm.subprocess, "run") as run:
            for change in ({"autoconnect": False}, {"metered": 1},
                           {"uuid": "00000000-0000-4000-8000-000000000456"}):
                with mock.patch.dict(self.network.connection, change):
                    for request in (self.forget, self.edit):
                        with self.assertRaisesRegex(nm.NetworkError, "changed"):
                            self.network.run(request)
            self.network.available.append("/duplicate")
            with self.assertRaisesRegex(nm.NetworkError, "ambiguous"):
                self.network.run(self.forget)
            self.network.available.pop()
            self.network.access = "/other"
            self.network.props["Connection"] = "/other"
            with self.assertRaisesRegex(nm.NetworkError, "changed"):
                self.network.run(self.forget)
            self.network.failure = "GetSettings"
            with self.assertRaisesRegex(nm.NetworkError, "permission"):
                self.network.run(self.edit)
            run.assert_not_called()
        self.assertFalse(self.network.matching("Delete"))

    def test_one_profile_requires_explicit_delete(self):
        for flags in ({"stamp": ""}, {"confirmed": 1}, {"confirmed": False}):
            with self.assertRaises(nm.NetworkError):
                self.network.run(dict(self.forget, **flags))
        self.assertFalse(self.network.matching("Delete"))
        self.assertEqual(self.network.run(self.forget), {"forgotten": True})
        self.assertEqual(self.network.matching("Delete"), [("/existing", "Delete", ())])

    def test_nmcli_allowlist_has_no_secret_or_network_name(self):
        with mock.patch.object(nm.subprocess, "run") as run:
            for key, value in (("auto", 0), ("metered", False), ("metered", -1),
                               ("psk", "secret"), ("auto", "--help"), ("permissions", "all")):
                with self.assertRaisesRegex(nm.NetworkError, "invalid"):
                    self.network.run(dict(self.edit, key=key, value=value))
            run.assert_not_called()
            run.return_value.returncode = 0
            with self.assertRaisesRegex(nm.NetworkError, "notUpdated"):
                self.network.run(self.edit)
            run.assert_called_once_with(["nmcli", "--wait", "5", "connection", "modify",
                                         "path", "/existing", "connection.autoconnect", "no"],
                                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, timeout=7)

    def test_properties_rechecked_after_explicit_edit(self):
        def update(args, **_):
            key = args[-2].split(".")[-1]
            self.network.connection[key] = (args[-1] == "yes" if key == "autoconnect" else
                                            {"unknown": 0, "yes": 1, "no": 2}[args[-1]])
            return subprocess.CompletedProcess(args, 0)
        with mock.patch.object(nm.subprocess, "run", side_effect=update):
            current = self.network.run(self.edit)
            self.assertFalse(current["auto"])
            for value in (1, 2, 0):
                current = self.network.run(dict(self.edit, stamp=current["stamp"], key="metered", value=value))
                self.assertFalse(current["auto"])
                self.assertEqual(current["metered"], value)
        self.assertFalse(self.network.matching("Update"))
        self.assertFalse(self.network.matching("GetSecrets"))

    def test_connectivity_is_specific_to_current_radio(self):
        check = dict(self.data, op="check")
        with mock.patch.dict(self.network.props, {"ConnectivityCheckEnabled": False}):
            self.assertEqual(self.network.run(check), {"connectivity": "unknown"})
        self.assertFalse(self.network.matching("CheckConnectivity"))
        for v4, v6, result in ((1, 0, "none"), (2, 3, "portal"), (3, 0, "limited"),
                               (0, 0, "unknown"), (1, 4, "full")):
            self.network.props.update(Ip4Connectivity=v4, Ip6Connectivity=v6)
            self.assertEqual(self.network.run(check), {"connectivity": result})
        self.network.access = "/other"
        with self.assertRaisesRegex(nm.NetworkError, "changed"):
            self.network.run(check)
        self.assertEqual(len(self.network.matching("CheckConnectivity")), 5)


class Network(unittest.TestCase):
    def setUp(self):
        self.service = Stub()
        self.data = dict(op="join", name="Andar 2", previous="Casa", address="02:00:00:00:00:01",
                         mode="wpa-psk", password=" local test ")

    def test_switch_stale_confirmation(self):
        for previous in ("", None, "Sala"):
            with self.assertRaisesRegex(nm.NetworkError, "changed"):
                self.service.join(dict(self.data, previous=previous))
        self.assertFalse(self.service.matching("CheckpointCreate"))
        self.assertFalse(self.service.matching("AddAndActivateConnection2"))

    def test_saved_requires_same_auth(self):
        self.service.auth = "wpa-eap"
        with self.assertRaisesRegex(nm.NetworkError, "missing"):
            self.service.join(dict(self.data, op="saved"))
        self.service.flags = 0
        with self.assertRaisesRegex(nm.NetworkError, "changed"):
            self.service.join(dict(self.data, op="saved"))
        self.assertFalse(self.service.matching("ActivateConnection"))

    def test_private_volatile(self):
        self.assertEqual(self.service.join(self.data), {"connected": True})
        new, = self.service.matching("AddAndActivateConnection2")
        settings, dev, point, options = new[2]
        self.assertEqual((dev, point), ("/radio", "/beacon"))
        self.assertEqual(settings[nm.SECURITY]["psk"].unpack(), self.data["password"])
        self.assertEqual(options["persist"].unpack(), "volatile")
        self.assertFalse(settings["connection"]["autoconnect"].unpack())
        self.assertRegex(settings["connection"]["permissions"].unpack()[0], "^user:[^:]+:$")
        self.assertEqual(self.service.matching("CheckpointDestroy")[0][2], ("/guard",))
        self.assertFalse(self.service.matching("Save"))
        self.assertFalse(self.service.matching("Delete"))

    def test_dont_submit_to_changed_network(self):
        for key, change in [("address", "01:00:00:00:00:ff"), ("name", "Andar 3"), ("mode", "open")]:
            with self.assertRaisesRegex(nm.NetworkError, "changed"):
                self.service.join(dict(self.data, **{key: change}))
        self.assertFalse(self.service.matching("AddAndActivateConnection2"))
        self.assertFalse(self.service.matching("CheckpointCreate"))

    def test_hidden_sae_and_persistence(self):
        self.service.current = "/"
        request = dict(self.data, op="hidden", remember=True, mode="sae", password="á#")
        self.service.join(request)
        self.assertFalse(self.service.matching("CheckpointCreate"))
        self.assertFalse(self.service.matching("GetAllAccessPoints"))
        new, = self.service.matching("AddAndActivateConnection2")
        settings, _, path, options = new[2]
        self.assertEqual(path, "/")
        self.assertTrue(settings[nm.SSID]["hidden"].unpack())
        self.assertEqual(options["persist"].unpack(), "memory")
        self.assertEqual(settings[nm.SECURITY]["key-mgmt"].unpack(), "sae")
        self.assertTrue(settings["connection"]["autoconnect"].unpack())
        self.assertEqual(self.service.matching("Save")[0][0], "/new")
        self.assertEqual(self.service.calls[-1][1], "Save")

    def test_save_refused_keeps_live_connection(self):
        self.service.failure = "Save"
        self.assertEqual(self.service.join(dict(self.data, remember=True)), {"connected": True, "warning": "unsaved"})
        self.assertFalse(self.service.matching("Delete"))
        self.assertFalse(self.service.matching("DeactivateConnection"))

    def test_failed_new_network_rolls_back(self):
        self.service.accept = False
        with self.assertRaisesRegex(nm.NetworkError, "failed"):
            self.service.join(dict(self.data, remember=True))
        self.assertEqual([v[1] for v in self.service.calls[-3:]],
                         ["DeactivateConnection", "CheckpointRollback", "Delete"])
        self.assertEqual(self.service.matching("Delete")[0][0], "/new")
        self.assertFalse(self.service.matching("Save"))

    def test_no_permission_to_guard_existing_connection(self):
        self.service.failure = "CheckpointCreate"
        with self.assertRaisesRegex(nm.NetworkError, "permission"):
            self.service.join(self.data)
        self.assertFalse(self.service.matching("AddAndActivateConnection2"))
        self.assertFalse(self.service.matching("Delete"))

    def test_saved_requires_exact_profile(self):
        for profiles, message in (([], "missing"), (["/a", "/b"], "ambiguous")):
            self.service.available = profiles
            with self.assertRaisesRegex(nm.NetworkError, message):
                self.service.join(dict(self.data, op="saved"))
        self.assertFalse(self.service.matching("ActivateConnection"))

    def test_saved_never_writes(self):
        self.service.accept = False
        with self.assertRaisesRegex(nm.NetworkError, "failed"):
            self.service.join(dict(self.data, op="saved"))
        self.assertEqual(self.service.matching("ActivateConnection")[0][2],
                         ("/existing", "/radio", "/beacon"))
        self.assertFalse(self.service.matching("Save"))
        self.assertFalse(self.service.matching("Delete"))
        self.assertTrue(self.service.matching("CheckpointRollback"))

    def test_open_and_enhanced_open(self):
        for mode, flags in (("open", 0), ("owe", 0x800)):
            service = Stub()
            service.flags = flags
            service.join(dict(self.data, mode=mode, password=""))
            settings = service.matching("AddAndActivateConnection2")[0][2][0]
            self.assertNotIn("psk", settings.get(nm.SECURITY, {}))
            self.assertEqual(nm.SECURITY in settings, mode == "owe")
            with self.assertRaisesRegex(nm.NetworkError, "changed"):
                nm.credentials(mode, "ignored")

    def test_enterprise_and_legacy_rejected(self):
        for point in ({"RsnFlags": 0x200}, {"RsnFlags": 0x2000}, {"Flags": 1}):
            with self.assertRaisesRegex(nm.NetworkError, "unsupported"):
                nm.credentials(nm.protection(point), "invalid")

    def test_invalid_input_before_activation(self):
        for key, change in [("name", "á"*17), ("name", "x\n"), ("password", "x"*64),
                            ("password", "short"), ("op", "forget")]:
            with self.assertRaises(nm.NetworkError):
                self.service.join(dict(self.data, **{key: change}))
        nm.credentials("wpa-psk", "1"*64)
        self.assertFalse(self.service.matching("CheckpointCreate"))

    def test_worker_discloses_no_input_on_error(self):
        payload = json.dumps(self.data).encode()
        for data in (payload, b"[" + payload, payload + b"!"*9000):
            result = subprocess.run([sys.executable, "-B", nm.__file__], input=data, capture_output=True,
                                    env={"DBUS_SYSTEM_BUS_ADDRESS":"unix:path=/nonexistent/quickgaming"},
                                    timeout=8, check=True)
            self.assertIn(json.loads(result.stdout)["error"], ["unavailable", "invalid"])
            for marker in ("Andar 2", self.data["password"], self.data["address"]):
                self.assertNotIn(marker.encode(), result.stdout+result.stderr)
