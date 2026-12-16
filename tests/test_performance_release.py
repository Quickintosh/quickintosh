"""Exercise the isolated release transition with disposable manifests only."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

path = Path(__file__).resolve().parents[1] / "tools/performance/release.py"
spec = importlib.util.spec_from_file_location("release", path)
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class Release(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.session = release.Session(self.home, self.home/"bin/qs")
        self.record = self.session.record
        self.record.parent.mkdir(parents=True)
        self.record.write_bytes(b"original")
        self.events = []

    def restart(self):
        self.events.append(("restart", self.record.read_bytes()))

    def verify(self):
        self.events.append(("verify", self.record.read_bytes()))

    def switch(self, restart=None, verify=None):
        release.switch(self.record, b"original", b"candidate", restart or self.restart,
                       verify or self.verify)

    def test_health_accepts_every_wallpaper(self):
        shell = self.home/"hash-quickintosh-source-test"
        shell.mkdir()
        (self.home/"bundle").mkdir()
        (self.home/"bundle/shell").symlink_to(shell)
        self.record.write_text(json.dumps({"bundle": str(self.home/"bundle")}))
        self.session.config.parent.mkdir(parents=True)
        self.session.config.write_text(json.dumps({"wallpaper": {"path": "/a.jpg"}}))
        display = dict(name="eDP-1", width=1920, height=1200, scale=1, refreshRate=165.0)
        playing = dict(busy=False, error="Video preparation stopped", streams=[dict(path="/a.mp4")])
        for video, streams in (("Target not found.", []), (json.dumps(playing), ["/a.mp4"])):
            def output(*command, **_):
                if "list" in command:
                    return json.dumps([dict(pid=7, config_path=str(shell/"shell.qml"))])
                if "monitors" in command:
                    return json.dumps([display])
                return video if "wallpaperVideo" in command else "ready"
            with self.subTest(video=video), patch.object(release, "output", side_effect=output):
                pid, state = self.session.health()
                self.assertEqual((pid, state[2]), (7, streams))

    def test_success_restarts_once(self):
        self.switch()
        self.assertEqual(self.events, [("restart", b"candidate"), ("verify", b"candidate")])
        self.assertEqual(self.record.stat().st_mode & 0o777, 0o600)

    def test_preflight_conflict_preserves_edits(self):
        self.record.write_bytes(b"edited")
        with self.assertRaisesRegex(RuntimeError, "changed during staging"):
            self.switch()
        self.assertEqual(self.record.read_bytes(), b"edited")
        self.assertFalse(self.events)

    def test_rollback_on_timeout_and_interrupt(self):
        for exc in (TimeoutError, KeyboardInterrupt):
            with self.subTest(error=exc):
                self.events.clear()
                def interrupted():
                    self.restart()
                    if self.record.read_bytes() == b"candidate":
                        raise exc
                with self.assertRaises(exc):
                    self.switch(restart=interrupted)
                self.assertEqual(self.events, [("restart", b"candidate"), ("restart", b"original"),
                                               ("verify", b"original")])

    def test_late_crash_and_display_change(self):
        for bad in [(123, "same"), (42, "changed")]:
            self.events.clear()
            def verify():
                self.verify()
                if self.record.read_bytes() == b"candidate":
                    observations = [(42, "same")]*5 + [bad]
                    with patch.object(self.session, "health", side_effect=observations), \
                            patch.object(release.time, "sleep"):
                        self.session.verify("same")
            with self.assertRaisesRegex(RuntimeError, "after readiness"):
                self.switch(verify=verify)
            self.assertEqual(self.record.read_bytes(), b"original")
            self.assertEqual(self.events[-2:], [("restart", b"original"), ("verify", b"original")])

    def test_concurrent_changes_are_not_overwritten(self):
        def conflict():
            self.record.write_bytes(b"new edit")
            raise RuntimeError("failed")
        with self.assertRaisesRegex(RuntimeError, "Concurrent"):
            self.switch(verify=conflict)
        self.assertEqual(self.record.read_bytes(), b"new edit")

    @unittest.skipUnless(os.getenv("QI_PREVIOUS") and os.getenv("QI_CANDIDATE"), "two bundles required")
    def test_staged_bundle_and_backup(self):
        old = Path(os.environ["QI_PREVIOUS"]).resolve(strict=True)
        new = Path(os.environ["QI_CANDIDATE"]).resolve(strict=True)
        session = self.session
        session.private.mkdir(parents=True)
        session.config.parent.mkdir(parents=True)
        session.config.write_text('{"wallpaper":{}}')
        (session.state / "rice").mkdir()
        (session.state / "rice/active-shell").write_text("quickintosh")
        original = json.dumps(dict(platform="nixos", bundle=str(old), build=str(old))).encode()
        self.record.write_bytes(original)
        def stage(exe, option, link, action, target, **kwargs):
            self.assertEqual((exe, option, action), ("nix-store", "--add-root", "--realise"))
            link.symlink_to(target)
        def fail_new(_):
            if session.selected() == new:
                raise RuntimeError("broken candidate")
            self.assertEqual(session.selected(), old)
        with patch.dict(os.environ, QUICKINTOSH_SESSION="1"), patch.object(release, "output", stage), \
                patch.object(session, "health", return_value=(1, "good")), \
                patch.object(session, "restart", self.restart), patch.object(session, "verify", fail_new):
            with self.assertRaisesRegex(RuntimeError, "broken candidate"):
                session.activate(new, apply=True)
        self.assertEqual(self.record.read_bytes(), original)
        self.assertEqual(len(self.events), 2)
        backup, = (session.state / "backups").iterdir()
        self.assertEqual((backup/"installation.json").read_bytes(), original)
        self.assertEqual((backup/"shell-config.json").read_bytes(), session.config.read_bytes())
