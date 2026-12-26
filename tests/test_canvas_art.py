"""Exercise the lock screen artwork CLI without a network or a live player."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))
PROGRAM = ROOT / "assets/lockscreen/spotify-canvas.py"
TRACK = "aB12345678901234567890"
URL = "https://art.invalid/loop.mp4"
IMAGE = b"synthetic visual" * 100


class Canvas(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.cache = self.home / ".cache/maclock/canvas"
        self.cache.mkdir(parents=True)
        self.file = self.cache / (TRACK + ".mp4")
        self.miss = self.file.with_suffix(".none")
        self.requests = []
        self.responses = []
        self.players = []

    def http(self, request, **kwargs):
        self.requests.append(request)
        if not self.responses:
            raise AssertionError("Unexpected network request")
        body = self.responses.pop(0)
        if isinstance(body, Exception):
            raise body
        return io.BytesIO(body)

    def player(self, args, **kwargs):
        self.players.append(args)
        output = "other\nspotify.instance42\n" if "-l" in args else "spotify:track:" + TRACK
        return subprocess.CompletedProcess(args, 0, output, "")

    def invoke(self, *args, env=None):
        buf = io.StringIO()
        with patch.dict(os.environ, {"HOME": str(self.home), **(env or {})}, clear=True), \
                patch.object(sys, "argv", [str(PROGRAM), *map(str, args)]), \
                patch("subprocess.run", self.player), patch("urllib.request.urlopen", self.http), \
                contextlib.redirect_stdout(buf):
            runpy.run_path(str(PROGRAM), run_name="__main__")
        return buf.getvalue().strip()

    def test_local_formats(self):
        self.file.write_bytes(IMAGE)
        for identifier in [TRACK, "spotify:track:" + TRACK, "/com/spotify/track/" + TRACK,
                           "https://open.spotify.com/track/" + TRACK + "?si=example"]:
            self.assertEqual(self.invoke(identifier), str(self.file))
        self.assertEqual(self.players, [])
        self.assertEqual(self.requests, [])

    def test_player_fallback(self):
        self.file.write_bytes(IMAGE)
        self.assertEqual(self.invoke("artist title"), str(self.file))
        self.assertEqual(self.players, [["playerctl", "-l"],
                                      ["playerctl", "-p", "spotify.instance42", "metadata", "xesam:url"]])

    def test_visual_response(self):
        self.responses = [b'{"accessToken":"fixture"}', b"\\x00" + URL.encode() + b"\\x00", IMAGE]
        target = self.home / "another directory" / self.file.name
        self.assertEqual(self.invoke(TRACK, target.parent, env={"SP_DC": "example"}), str(target))
        self.assertEqual(target.read_bytes(), IMAGE)
        session, lookup, art = self.requests
        self.assertEqual(session.get_header("Cookie"), "sp_dc=example")
        self.assertEqual(lookup.data, bytes([10, 38, 10, 36]) + b"spotify:track:" + TRACK.encode())
        self.assertEqual(lookup.get_header("Authorization"), "Bearer fixture")
        self.assertEqual(art.full_url, URL)
        self.assertIsNone(art.get_header("Authorization"))
        self.assertIsNone(art.get_header("Cookie"))

    def test_miss_and_retry(self):
        self.responses = [b'{"accessToken":"fixture"}', b""]
        self.assertEqual(self.invoke(TRACK), "")
        self.assertTrue(self.miss.exists())
        self.assertEqual(self.invoke(TRACK), "")
        self.assertEqual(len(self.requests), 2)
        expired = time.time() - 8 * 86400
        os.utime(self.miss, (expired, expired))
        self.responses = [b'{"accessToken":"fixture"}', URL.encode(), IMAGE]
        self.assertEqual(self.invoke(TRACK), str(self.file))

    def test_session_file_and_redacted_error(self):
        config = self.home / ".config/maclock/sp_dc"
        config.parent.mkdir(parents=True)
        config.write_text("local-fixture")
        self.responses = [TimeoutError("local-fixture")]
        self.assertEqual(self.invoke(TRACK), "")
        self.assertEqual(self.requests[0].get_header("Cookie"), "sp_dc=local-fixture")
        self.assertNotIn("local-fixture", (self.cache / "last-error.log").read_text())

    def test_failed_publication(self):
        self.responses = [b'{"accessToken":"fixture"}', URL.encode(), IMAGE]
        with patch.object(Path, "replace", side_effect=OSError("disk error")):
            self.assertEqual(self.invoke(TRACK), "")
        self.assertEqual([p.name for p in self.cache.iterdir()], ["last-error.log"])

    def test_transient_failure(self):
        for responses in [[TimeoutError()], [b'{}'], [b'{"accessToken":"fixture"}', OSError()],
                          [b'{"accessToken":"fixture"}', URL.encode(), b"short"]]:
            self.responses = responses
            self.assertEqual(self.invoke(TRACK), "")
            self.assertFalse(self.miss.exists())
            self.assertFalse(self.file.exists())
        self.assertTrue((self.cache / "last-error.log").is_file())


if __name__ == "__main__":
    unittest.main()
