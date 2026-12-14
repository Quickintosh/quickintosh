import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))
from media_ops import MediaOperations


class Fixture(MediaOperations):
    def output(self, source, suffix, where):
        return source.with_name('trimmed'+suffix)

    def add(self, outputs):
        self.saved = outputs


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'Requires ffmpeg')
class TrimTests(unittest.TestCase):
    def test_trim_preserves_original(self):
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder)/'source.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=64x48:rate=30:duration=3',str(video)],check=True)
            original = video.read_bytes()
            worker = Fixture()
            for start,end in [(2,1),(-1,0),(4,0),(1,5),(0,float('nan'))]:
                with self.assertRaises(ValueError):
                    worker.video_transform([video],dict(trimStart=start,trimEnd=end))
            self.assertEqual(list(video.parent.iterdir()),[video])
            worker.video_transform([video],dict(trimStart=0.5,trimEnd=1.5))
            result = subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',worker.saved[0]])
            self.assertAlmostEqual(float(result),1,places=2)
            self.assertEqual(original,video.read_bytes())


if __name__ == '__main__':
    unittest.main()
