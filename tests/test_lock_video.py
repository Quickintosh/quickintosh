import importlib.util
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('poster',ROOT/'modules/quickintosh/lock-video/poster.py')
poster=importlib.util.module_from_spec(spec);spec.loader.exec_module(poster)

@unittest.skipUnless(shutil.which('ffmpeg'),'ffmpeg required')
class LockPosterTests(unittest.TestCase):
    def test_video_with_special_characters_has_atomic_sized_poster(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);video=root/'Video #1 $(literal).MP4';image=root/'cache/poster.png'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=160x90:r=5','-t','1','-threads','1','-c:v','libx264','-y',str(video)],check=True)
            original=video.read_bytes();stamp=poster.extract(video,image,320,200)
            self.assertEqual(struct.unpack('>II',image.read_bytes()[16:24]),(320,200))
            self.assertEqual(stamp,str(image.stat().st_mtime_ns))
            self.assertEqual(video.read_bytes(),original)
            self.assertFalse(list(image.parent.glob('.lock-video-*')))
    def test_corrupt_video_never_replaces_a_valid_poster(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);video=root/'broken.mp4';video.write_bytes(b'broken');target=root/'poster.png';target.write_bytes(b'preserve')
            with self.assertRaises(subprocess.CalledProcessError):poster.extract(video,target,320,180)
            self.assertEqual(target.read_bytes(),b'preserve')
            self.assertFalse(list(root.glob('.lock-video-*')))
    def test_invalid_dimensions_are_rejected(self):
        with self.assertRaises(ValueError):poster.extract('unused.mp4','unused.png',0,100)

