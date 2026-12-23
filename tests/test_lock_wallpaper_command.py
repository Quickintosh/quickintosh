"""The lock screen's wallpaper command treats every file name as plain text."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).parents[1] / 'shell/src/ui/lockscreen/LockContext.qml'
NAMES = ('plain.png', '$(touch PWNED).png', '`touch PWNED`.png', 'a"b\'c d.png', '$HOME.png')


def command(source, target):
    text = SOURCE.read_text()
    start = text.index('command: [', text.index('id: wallpaperConvertProc')) + len('command: ')
    expression = text[start:text.index('stdout:', start)]
    script = ('const root={wallpaperRawPath:process.argv[1],wallpaperCachePath:process.argv[2],'
              'wallpaperTargetWidth:64,wallpaperTargetHeight:36};'
              f'console.log(JSON.stringify({expression.strip()}))')
    return json.loads(subprocess.check_output(['node', '-e', script, source, target], text=True))


@unittest.skipUnless(shutil.which('node') and shutil.which('magick'), 'needs node and ImageMagick')
class LockWallpaperCommand(unittest.TestCase):
    def test_file_names_are_never_run(self):
        for name in NAMES:
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                source, target = Path(folder) / name, Path(folder) / 'out.png'
                drawn = Path(folder) / 'drawn.png'
                subprocess.run(['magick', '-size', '80x80', 'xc:red', drawn], check=True)
                drawn.rename(source)
                result = subprocess.run(command(source, target), cwd=folder, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(target.exists())
                self.assertFalse((Path(folder) / 'PWNED').exists())


if __name__ == '__main__':
    unittest.main()
