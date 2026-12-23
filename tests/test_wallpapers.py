import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'shell/src/tools'))
spec = importlib.util.spec_from_file_location('wallpapers', Path(__file__).resolve().parents[1]/'shell/src/tools/wallpaper-library.py')
backend = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backend)


class WallpaperTests(unittest.TestCase):
    def test_inventory_unicode_uppercase_and_hidden_directories(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / '.hidden').mkdir()
            (root / '.hidden/skip.png').touch()
            for name in ['Foto #1 á.PNG', 'clip.MP4', 'skip.txt']:
                (root / name).touch()
            rows = backend.inventory(root)
            self.assertEqual(len(rows), 2)
            self.assertEqual(sum(item['video'] for item in rows), 1)

    def test_thumbnail_cache_is_bounded_and_invalidates_changed_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'wide.png'
            Image.new('RGB', (1600, 900), 'blue').save(source)
            original = source.read_bytes()
            row = backend.inventory(root)[0]
            cache = root / '.cache'
            first = backend.make_thumbnail(row, cache)
            self.assertEqual(source.read_bytes(), original)
            with Image.open(first) as image:
                self.assertLessEqual(image.width, 480)
                self.assertLessEqual(image.height, 320)
            stamp = first.stat().st_mtime_ns
            self.assertEqual(backend.make_thumbnail(row, cache).stat().st_mtime_ns, stamp)
            Image.new('RGB', (500, 500), 'red').save(source)
            second = backend.make_thumbnail(backend.inventory(root)[0], cache)
            self.assertNotEqual(first, second)

    def test_cached_request_does_not_start_decoder(self):
        import io
        import json
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = root / 'portrait.png'
            Image.new('RGB', (96, 128), 'blue').save(original)
            item = backend.inventory(root)[0]
            cache = root / '.cache'
            thumb = backend.make_thumbnail(item, cache)
            request = json.dumps({'action': 'thumbnails', 'paths': [str(original)]})
            events = []
            with patch.object(backend.sys, 'stdin', io.StringIO(request)), \
                    patch.object(backend, 'emit', events.append), \
                    patch.object(backend, 'make_thumbnail') as decode:
                backend.worker(cache)
            decode.assert_not_called()
            self.assertEqual([e['type'] for e in events], ['ready', 'asset', 'thumbnail'])
            self.assertEqual(events[-1]['url'], thumb.as_uri())
            self.assertEqual(events[-1]['version'], item['version'])

    def test_selected_file_outside_scanned_folders_gets_a_thumbnail(self):
        import subprocess, sys, json, selectors, time
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);image=root/'external.png';Image.new('RGB',(80,60),'green').save(image)
            worker=subprocess.Popen([sys.executable,str(Path(__file__).resolve().parents[1]/'shell/src/tools/wallpaper-library.py'),'--worker',str(root/'cache')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
            try:
                self.assertEqual(json.loads(worker.stdout.readline())['type'],'ready')
                worker.stdin.write((json.dumps({'action':'thumbnails','paths':[str(image)]})+'\n').encode());worker.stdin.flush()
                events=[];deadline=time.monotonic()+8
                selector=selectors.DefaultSelector();selector.register(worker.stdout,selectors.EVENT_READ)
                while time.monotonic()<deadline:
                    if not selector.select(.2):continue
                    event=json.loads(worker.stdout.readline());events.append(event)
                    if event['type']=='thumbnail':break
                self.assertTrue(any(event['type']=='asset' for event in events))
                result=next(event for event in events if event['type']=='thumbnail')
                self.assertFalse(result.get('failed',False));self.assertTrue(result['url'].startswith('file://'))
                self.assertTrue(image.is_file())
            finally:
                worker.terminate();worker.wait(timeout=5);worker.stdin.close();worker.stdout.close()


if __name__ == '__main__':
    unittest.main()
