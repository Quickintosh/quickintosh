"""Exercise eviction on temporary files only. Never visit the user's cache."""
import fcntl
import importlib.util
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / "modules/quickintosh/experience/wallpaper_cache.py"
spec = importlib.util.spec_from_file_location("cache", PATH)
cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cache)


class Derivatives(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "original.png"
        self.source.write_bytes(b"source")
        self.token = cache.family(self.source)

    def entry(self, char, suffix=".jpg", age=35):
        path = self.root / (char * 64 + suffix)
        path.write_bytes(b"derivative")
        when = time.time() - age * 86400
        os.utime(path, (when, when))
        cache.mark(path, path, self.source)
        return path

    def test_only_verified_obsolete_idle_derivatives(self):
        current = self.entry("a")
        obsolete = self.entry("b")
        fresh = self.entry("c", age=29)
        unknown = self.root / ("e" * 64 + ".jpg")
        unknown.write_bytes(b"unmarked")
        os.utime(unknown, (1, 1))
        link = self.root / ("d" * 64 + ".jpg")
        link.symlink_to(unknown)
        modified = self.entry("f")
        modified.write_bytes(b"replacement")
        os.utime(modified, (1, 1))
        mapping = {self.token: current}
        self.assertEqual(cache.prune(self.root, ".jpg", mapping), 0)
        self.assertEqual(cache.prune(self.root, ".jpg", {self.token: self.root/"absent"}, 0), 0)
        with obsolete.open("rb"):
            self.assertEqual(cache.prune(self.root, ".jpg", mapping, 0), 0)
        self.assertEqual(cache.prune(self.root, ".jpg", mapping, 0), 1)
        self.assertFalse(obsolete.exists())
        for keep in (current, fresh, unknown, link, modified, self.source):
            self.assertTrue(keep.exists(), keep)

    def test_explicit_access_on_noatime_preserves_version_and_throttles_writes(self):
        old = self.entry("a")
        replacement = self.entry("b")
        stamp = old.stat().st_mtime_ns
        cache.hit(old)
        self.assertEqual(old.stat().st_mtime_ns, stamp)
        self.assertGreater(old.stat().st_atime, time.time() - 5)
        with patch.object(os, "utime") as update:
            cache.hit(old)
            cache.hit(self.source)
            update.assert_not_called()
        self.assertEqual(cache.prune(self.root, ".jpg", {self.token: replacement}, 0), 0)

    def test_conversions_and_unavailable_leases(self):
        old = self.entry("1", ".mp4")
        new = self.entry("2", ".mp4")
        mapping = {self.token: new}
        with old.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertEqual(cache.prune(self.root, ".mp4", mapping, 0), 0)
        with patch.object(fcntl, "fcntl", side_effect=OSError):
            self.assertEqual(cache.prune(self.root, ".mp4", mapping, 0), 0)
        self.assertEqual(cache.prune(self.root, ".mp4", mapping, 0), 1)
        self.assertFalse(old.exists())
        self.assertTrue(new.exists())
