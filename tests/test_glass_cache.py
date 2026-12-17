"""Glass reuses its blurred background until something behind it changes, and never shows an old one.

Never runs against the host session: it needs a private compositor, see tests/test_glass_background_order.py.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = os.environ.get('QUICKINTOSH_TEST_PRIVATE_RUNTIME','')
WAYLAND = os.environ.get('QUICKINTOSH_TEST_PRIVATE_WAYLAND','')
SIGNATURE = os.environ.get('QUICKINTOSH_TEST_PRIVATE_HYPRLAND','')
PLUGIN = os.environ.get('QUICKINTOSH_TEST_GLASS_PLUGIN','')
QS = os.environ.get('QUICKINTOSH_TEST_QS','')
CONFIG = ('hl.plugin.hyprglass.config({enabled=true,default_preset="pomme",layers={enabled=false},'
          'windows={background_cache=true,live_resample=true,live_resample_fps=0}})')


@unittest.skipUnless(all((RUNTIME,WAYLAND,SIGNATURE,PLUGIN,QS,Image)),'Private compositor, glass plugin and Pillow required')
class GlassCache(unittest.TestCase):
    def setUp(self):
        self.assertNotEqual(Path(RUNTIME).resolve(),Path(os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}').resolve())
        directory = tempfile.TemporaryDirectory(prefix='qi-glass-cache-')
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.env = dict(os.environ,HOME=directory.name,XDG_RUNTIME_DIR=RUNTIME,WAYLAND_DISPLAY=WAYLAND,
                        HYPRLAND_INSTANCE_SIGNATURE=SIGNATURE,DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
        self.env.pop('DISPLAY',None)
        self.assertEqual(self.ctl('plugin','load',PLUGIN),'ok')
        self.addCleanup(self.ctl,'plugin','unload',PLUGIN)
        self.lua(CONFIG)
        self.lua('hl.window_rule({name="qa-cache",match={title="^QI Glass .*"},float=true,opacity="1.0 1.0",tag="+hyprglass_enabled"})')

    def ctl(self, *arguments):
        result = subprocess.run(['hyprctl',*arguments],env=self.env,capture_output=True,text=True,timeout=8)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        return result.stdout.strip()

    def lua(self, code):
        self.assertNotIn('error',self.ctl('eval',code).lower())

    def part(self, name, **extra):
        path = self.root/name
        path.mkdir()
        (path/'shell.qml').write_text((ROOT/'tests/fixtures/glass-cache.qml').read_text())
        log = (self.root/(name+'.log')).open('w')
        self.addCleanup(log.close)
        process = subprocess.Popen([QS,'-p',str(path)],env=dict(self.env,QI_PART=name,**extra),stdout=log,stderr=log,start_new_session=True)
        def stop():
            if process.poll() is None:
                os.killpg(process.pid,signal.SIGTERM)
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid,signal.SIGKILL)
                    process.wait()
        self.addCleanup(stop)
        time.sleep(1.5)
        if name != 'background':
            self.place(name,300,200)

    def place(self, name, x, y):
        self.lua(f'hl.dispatch(hl.dsp.window.move({{window="title:^QI Glass {name}$",x={x},y={y}}}))')
        time.sleep(.5)

    def animate(self, name, value=True):
        subprocess.run([QS,'-p',str(self.root/name),'ipc','call','qa','animate','true' if value else 'false'],
                       env=self.env,capture_output=True,check=True,timeout=5)
        time.sleep(.5)

    def counts(self, seconds=2):
        self.ctl('hyprglass','stats','reset')
        time.sleep(seconds)
        stats = json.loads(self.ctl('-j','hyprglass','stats'))['monitors'][0]
        return stats['windowCacheHits'],stats['windowCacheMisses']

    def change(self, x, y):
        """How much the colour at a point varies over a second and a half."""
        seen = []
        for _ in range(10):
            subprocess.run(['grim',str(self.root/'frame.png')],env=self.env,capture_output=True,check=True,timeout=5)
            with Image.open(self.root/'frame.png') as image:
                pixel = image.convert('RGB').getpixel((x,y))
            seen.append(pixel[0]-pixel[2])
            time.sleep(.1)
        return max(seen)-min(seen)

    def moving_background(self, **extra):
        self.part('background',**extra)
        self.part('still')
        self.animate('background')
        self.assertGreater(self.change(650,350),50)

    def test_background_drawn_by_the_gpu_shows_through(self):
        self.moving_background()

    def test_background_drawn_in_memory_shows_through(self):
        self.moving_background(QT_QUICK_BACKEND='software')

    def test_still_background_is_blurred_once(self):
        self.part('background')
        self.part('busy')
        self.animate('busy')
        hits,misses = self.counts()
        self.assertGreater(hits,40)
        self.assertLess(misses,hits*.1)

    def test_window_above_does_not_refresh_the_glass_below(self):
        self.part('background')
        self.part('still')
        self.part('busy')
        self.animate('busy')
        hits,misses = self.counts()
        self.assertGreater(hits,80)
        self.assertLess(misses,hits*.1)

    def test_window_below_shows_through(self):
        self.part('background')
        self.part('busy')
        self.part('still')
        self.place('still',300,460)
        self.animate('busy')
        # The busy window's moving strip spans y 540 to 600, under the still one.
        self.assertGreater(self.change(650,570),50)

    def test_raising_a_window_swaps_the_order(self):
        self.part('background')
        self.part('busy')
        self.part('still')
        self.place('still',300,460)
        self.animate('busy')
        self.lua('hl.dispatch(hl.dsp.focus({window="title:^QI Glass busy$"}))')
        self.lua('hl.dispatch(hl.dsp.window.bring_to_top())')
        time.sleep(.5)
        hits,misses = self.counts()
        self.assertLess(misses,hits*.1)

    def test_moved_and_closed_windows_leave_no_trace(self):
        self.part('background')
        self.part('busy')
        self.part('still')
        self.place('still',300,460)
        def glass():
            subprocess.run(['grim',str(self.root/'now.png')],env=self.env,capture_output=True,check=True,timeout=5)
            with Image.open(self.root/'now.png') as image:
                return image.convert('RGB').getpixel((650,570))
        covered = glass()
        self.place('busy',1150,40)
        bare = glass()
        self.assertGreater(sum(abs(a-b) for a,b in zip(covered,bare)),20)
        self.place('busy',300,200)
        self.assertLess(sum(abs(a-b) for a,b in zip(covered,glass())),6)


if __name__ == '__main__':
    unittest.main()
