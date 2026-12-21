"""Exercise the private TV profile without starting a server or accessing the session."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"modules/quickintosh/gaming/library"))
import game_tv as tv
import game_lan as lan


class TV(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.enterContext(patch.multiple(tv,ROOT=root,SECRET=root/"secret",
                                         CERT=root/"server.pem"))

    def test_private_profile(self):
        with patch.object(tv.shutil, "which", return_value="/test path/quickintosh"):
            tv.prepare()
            secret = tv.SECRET.read_text()
            tv.prepare()
        self.assertEqual(tv.SECRET.read_text(), secret)
        apps = json.loads((tv.ROOT/"apps.json").read_text())["apps"]
        self.assertEqual(apps,[{"name":"Desktop"},{"name":"QuickGaming","detached":["'/test path/quickintosh' ipc call rice gaming"]}])
        conf = (tv.ROOT/"sunshine.conf").read_text()
        self.assertIn("origin_web_ui_allowed = pc",conf)
        self.assertIn("upnp = disabled",conf)
        self.assertIn("system_tray = disabled",conf)
        self.assertIn("gamepad = xone",conf)
        self.assertNotIn(secret,conf)

    def test_modes(self):
        with patch.object(tv.shutil, "which", return_value="/bin/quickintosh"):
            for index, allowed in enumerate(("kmc", "", "k", "m", "c", "km")):
                with patch.object(tv, "active", return_value=False):
                    tv.handle("configure", "", {"key":"mode","index":index})
                tv.prepare()
                config = (tv.ROOT/"sunshine.conf").read_text()
                for key in ("keyboard","mouse","controller"):
                    self.assertIn(key + " = " + ("enabled" if key[0] in allowed else "disabled"),config)
                self.assertNotIn("QUICKINTOSH_REMOTE",config)

    def test_restore_requires_opt_in(self):
        with patch.object(tv, "active", return_value=False), patch.object(tv, "start") as start:
            tv.handle("restore","")
            start.assert_not_called()
            tv.handle("enable","")
            tv.handle("restore","")
            self.assertEqual(start.call_count,2)
            tv.handle("disable","")
            tv.handle("restore","")
            self.assertEqual(start.call_count,2)

    def test_firewall_scope_and_rollback(self):
        self.assertNotIn("47990", ",".join(lan.PORTS.values()))
        calls = []
        def invoke(args, **kwargs):
            calls.append(args)
            if args[3] == "-I" and args[6] == lan.NETWORKS[1]:
                raise RuntimeError()
            return tv.subprocess.CompletedProcess(args, 1 if args[3]=="-C" else 0)
        with patch.object(lan.subprocess, "run", side_effect=invoke):
            self.assertRaises(RuntimeError, lan.change, True)
        self.assertEqual([args[3] for args in calls[-2:]], ["-D","-D"])
        self.assertTrue(all(args[6] in lan.NETWORKS for args in calls))

    def test_pairing(self):
        with patch.object(tv, "api", side_effect=[{"pairings":[{"id":"device"}]}, {"status":True}]) as api:
            self.assertTrue(tv.pair("0021"))
            self.assertEqual(api.call_args.args[1]["pairing_id"],"device")
            self.assertEqual(api.call_args.args[1]["pin"],"0021")
        with patch.object(tv,"api",side_effect=[{},{"status":False}]) as api:
            self.assertFalse(tv.pair("0123"))
            self.assertNotIn("pairing_id",api.call_args.args[1])
        with patch.object(tv,"api",return_value={"pairings":[{},{}]}) as api:
            self.assertFalse(tv.pair("123"))
            self.assertFalse(tv.pair("0021"))
            api.assert_called_once_with("pin")

    def test_no_autostart(self):
        with patch.object(tv,"start") as start:
            self.assertRaises(ValueError,tv.handle,"resume","")
            start.assert_not_called()

    def test_status_does_not_start_server(self):
        with patch.object(tv,"active",return_value=False), patch.object(tv,"start") as start:
            self.assertEqual(tv.handle("status",""),{"active":False})
            start.assert_not_called()

    def test_stop_keeps_pairings(self):
        state = tv.ROOT/"state.json"
        state.write_text("saved")
        with patch.object(tv,"active",side_effect=[True,False]), patch.object(tv,"stop") as stop:
            self.assertFalse(tv.handle("stop","")["active"])
            stop.assert_called_once()
        self.assertEqual(state.read_text(),"saved")


if __name__ == "__main__":
    unittest.main()
