"""Workers start without Pillow and the D-Bus bindings, and have them when a request needs them."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(os.environ.get('QUICKINTOSH_TEST_SOURCE') or Path(__file__).resolve().parents[1] / 'shell/src')
LOAD = '''
import importlib.util, sys
from pathlib import Path
path = Path(sys.argv[1])
sys.path.insert(0, str(path.parent))
spec = importlib.util.spec_from_file_location('worker', path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
assert not {'PIL', 'gi'} & set(sys.modules), 'loaded at the start'
'''


class FirstUse(unittest.TestCase):
    def worker(self, name, code):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home, XDG_RUNTIME_DIR=home, DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
            result = subprocess.run([sys.executable, '-W', 'ignore', '-c', LOAD + code, str(SOURCE / name)],
                                    env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(importlib.util.find_spec('PIL'), 'needs Pillow')
    def test_pictures(self):
        self.worker('tahoedock/backend.py', '''
from PIL import Image
home = Path.home()
picture = home / 'picture.png'
Image.new('RGB', (900, 600), 'red').save(picture)
m.make_thumbnail(picture)
assert Image.open(m.thumbnail_path(picture)).size == (256, 171)
broken = home / 'broken.png'
broken.write_bytes(b'nonsense')
m.make_thumbnail(broken)
assert not m.thumbnail_path(broken).exists()
''')
        self.worker('capture/backend.py', '''
assert m.Image.new('RGB', (4, 4)).filter(m.ImageFilter.GaussianBlur(1)).size == (4, 4)
assert m.Image.Resampling.BOX == 4
''')

    @unittest.skipUnless(importlib.util.find_spec('gi'), 'needs the GLib bindings')
    def test_bus(self):
        self.worker('emoji/placement.py', 'assert m.caret(1) is None and m.Gio.DBusCallFlags.NONE == 0')
        self.worker('island-shelf/media_queue.py', '''
assert m.plain(m.GLib.Variant('(sa{sv})', ('a', {'b': m.GLib.Variant('i', 3)}))) == ['a', {'b': 3}]
try: m.MediaQueue().queue_call('org.mpris.MediaPlayer2.none', 'a.b', 'C')
except m.GLib.Error: pass
else: raise AssertionError('a call without a bus succeeds')
''')


if __name__ == '__main__':
    unittest.main()
