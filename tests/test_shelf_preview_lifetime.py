"""Successful deferred previews keep their disk cache, not a permanent job key."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'modules/quickintosh/island-shelf'))
from file_ops import FileOperations

class Deferred:
    def __init__(self): self.jobs = []
    def submit(self, job): self.jobs.append(job)
    def finish(self): self.jobs.pop(0)()

class Previews(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.file = self.root / 'file.png'
        self.file.write_bytes(b'original')
        self.ops = FileOperations()
        self.ops.root = self.root
        self.ops.defer_previews = True
        self.ops.preview_pending = set()
        self.ops.preview_executor = Deferred()
        self.ops.emit_preview = Mock()
        self.key = hashlib.sha256((str(self.file)+str(self.file.stat().st_mtime_ns)).encode()).hexdigest()
        self.cache = self.root/'previews'/(self.key+'.png')
        def prepare(*_):
            self.cache.parent.mkdir(exist_ok=True)
            self.cache.write_bytes(b'ready thumbnail')
            return self.cache.as_uri()
        self.ops.make_thumbnail = Mock(side_effect=prepare)
    def tearDown(self): self.tmp.cleanup()
    def thumbnail(self): return self.ops.thumbnail(self.file, 'image/png')
    def test_only_one_job_until_ready_then_disk_cache_is_immediate(self):
        self.assertEqual(self.thumbnail(), '')
        self.assertEqual(self.thumbnail(), '')
        self.assertEqual(len(self.ops.preview_executor.jobs), 1)
        self.assertEqual(self.ops.preview_pending, {self.key})
        self.ops.preview_executor.finish()
        self.assertFalse(self.ops.preview_pending)
        self.assertEqual(self.thumbnail(), self.cache.as_uri())
        self.assertFalse(self.ops.preview_executor.jobs)
        self.ops.make_thumbnail.assert_called_once()
        self.ops.emit_preview.assert_called_once_with(dict(type='preview',path=str(self.file),preview=self.cache.as_uri()))
        self.assertEqual(self.file.read_bytes(), b'original')
    def test_real_worker_preserves_thumbnail_bytes_and_cache(self):
        from concurrent.futures import ThreadPoolExecutor
        from PIL import Image
        Image.new('RGBA', (800, 600), (25, 100, 200, 160)).save(self.file)
        self.ops.make_thumbnail = FileOperations.make_thumbnail.__get__(self.ops)
        expected = self.ops.make_thumbnail(self.file, 'image/png')
        png = Path(expected.removeprefix('file://'))
        original = png.read_bytes()
        png.unlink()
        with ThreadPoolExecutor(max_workers=1) as pool:
            self.ops.preview_executor = pool
            self.assertEqual(self.thumbnail(), '')
        self.assertFalse(self.ops.preview_pending)
        self.assertEqual(png.read_bytes(), original)
        self.assertEqual(self.thumbnail(), expected)

    def test_failed_jobs_keep_existing_no_retry_policy(self):
        self.ops.make_thumbnail.side_effect = None
        self.ops.make_thumbnail.return_value = ''
        self.thumbnail(); self.ops.preview_executor.finish(); self.thumbnail()
        self.assertEqual(self.ops.preview_pending, {self.key})
        self.assertFalse(self.ops.preview_executor.jobs)
        self.ops.emit_preview.assert_not_called()
    def test_success_key_released_even_if_event_delivery_fails(self):
        self.ops.emit_preview.side_effect = RuntimeError('disconnected consumer')
        self.thumbnail()
        with self.assertRaises(RuntimeError): self.ops.preview_executor.finish()
        self.assertFalse(self.ops.preview_pending)
        self.assertEqual(self.thumbnail(), self.cache.as_uri())
    def test_many_completed_versions_do_not_accumulate(self):
        for i in range(500):
            self.file = self.root/('version-'+str(i)+'.png')
            self.file.touch()
            self.key = hashlib.sha256((str(self.file)+str(self.file.stat().st_mtime_ns)).encode()).hexdigest()
            self.cache = self.root/'previews'/(self.key+'.png')
            self.thumbnail(); self.ops.preview_executor.finish()
        self.assertFalse(self.ops.preview_pending)
        self.assertEqual(self.ops.make_thumbnail.call_count, 500)
        self.assertEqual(len(list((self.root/'previews').iterdir())), 500)

if __name__ == '__main__': unittest.main()
