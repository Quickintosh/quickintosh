"""The real wallpaper engine copies frames for the shell only while glass asks.

Runs on a private headless compositor with software rendering. Needs
QUICKINTOSH_TEST_ENGINE (a folder with bin/linux-wallpaperengine), sway, grim and
ffmpeg: nix develop .#wallpaper-engine-test
"""
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'modules/quickintosh/engine'))
import player

ENGINE = os.environ.get('QUICKINTOSH_TEST_ENGINE','')
SWAY = os.environ.get('QUICKINTOSH_TEST_SWAY') or shutil.which('sway')
WIDTH, HEIGHT = 640, 360


@unittest.skipUnless(ENGINE and SWAY and shutil.which('ffmpeg') and shutil.which('grim'),
                     'Requires QUICKINTOSH_TEST_ENGINE, sway, ffmpeg and grim')
class Demand(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        runtime = self.root/'runtime'
        runtime.mkdir(mode=0o700)
        for name in ('home','work','project','assets'):
            (self.root/name).mkdir()
        self.env = {key:value for key,value in os.environ.items()
                    if key not in ('DISPLAY','WAYLAND_DISPLAY','SWAYSOCK','HYPRLAND_INSTANCE_SIGNATURE')}
        self.env.update(HOME=str(self.root/'home'),XDG_RUNTIME_DIR=str(runtime),XDG_SESSION_TYPE='wayland',
                        DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',SDL_AUDIODRIVER='dummy',
                        LIBGL_ALWAYS_SOFTWARE='1')
        config = self.root/'sway.conf'
        config.write_text(f'output HEADLESS-1 mode {WIDTH}x{HEIGHT}@60Hz\n')
        self.start([SWAY,'-c',str(config)],'sway',WLR_BACKENDS='headless',WLR_RENDERER='pixman',
                   WLR_LIBINPUT_NO_DEVICES='1',WLR_HEADLESS_OUTPUTS='1')
        self.wait(lambda:self.socket(runtime),10,'sway')
        self.env['WAYLAND_DISPLAY'] = self.socket(runtime)
        # Every frame differs clearly from the ones a second away.
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'testsrc2=size={WIDTH}x{HEIGHT}:rate=30','-t','8',
                        '-pix_fmt','yuv420p',str(self.root/'project/movie.mp4')],check=True)
        (self.root/'project/project.json').write_text(json.dumps({'title':'test','type':'video','file':'movie.mp4'}))

    @staticmethod
    def socket(runtime):
        return next((p.name for p in runtime.glob('wayland-*') if not p.name.endswith('.lock')),'')

    def start(self, command, name, **extra):
        log = (self.root/(name+'.log')).open('w')
        self.addCleanup(log.close)
        process = subprocess.Popen(command,env=dict(self.env,**extra),stdout=log,stderr=log,stdin=subprocess.DEVNULL,
                                   cwd=self.root/'work',start_new_session=True)
        def stop():
            try:
                os.killpg(process.pid,signal.SIGTERM)
                process.wait(5)
            except (ProcessLookupError,subprocess.TimeoutExpired):
                process.kill()
                process.wait()
        self.addCleanup(stop)
        return process

    def wait(self, condition, seconds, name='engine'):
        end = time.monotonic()+seconds
        while not condition():
            if time.monotonic() > end:
                self.fail((self.root/(name+'.log')).read_text(errors='replace')[-3000:])
            time.sleep(.002)

    def count(self):
        return player.live_frame(self.mailbox,0,True) or 0

    def rate(self, seconds):
        before, start = self.count(), time.monotonic()
        time.sleep(seconds)
        return (self.count()-before)/(time.monotonic()-start)

    def test_frames_follow_demand(self):
        work = self.root/'work'
        self.mailbox = work/'glass.lwfm'
        (work/'pause').write_text('off')
        (work/'demand').touch()
        project = {'path':str(self.root/'project'),'renderer':'video','assets':str(self.root/'assets')}
        command = player.command(Path(ENGINE)/'bin',project,{'fps':30},'HEADLESS-1',work,self.mailbox)
        if '--screenshot-demand' not in command:
            command += ['--screenshot-demand',str(work/'demand')]
        engine = self.start(command,'engine')
        self.wait(lambda:self.count() or engine.poll() is not None,40)
        self.wait(lambda:engine.poll() is None,0)
        time.sleep(3)

        with self.subTest('idle: one picture a second'):
            self.assertLessEqual(self.rate(5),1.3)
            self.assertGreaterEqual(self.rate(5),.6)
        with (work/'demand').open('r') as glass:
            fcntl.flock(glass,fcntl.LOCK_SH)
            before, start = self.count(), time.monotonic()
            self.wait(lambda:self.count()>before,2)
            print(f'first picture after {1000*(time.monotonic()-start):.0f} ms')
            with self.subTest('glass: every frame'):
                self.assertGreaterEqual(self.rate(4),15)
        time.sleep(.2)
        with self.subTest('glass closed: idle again'):
            self.assertLessEqual(self.rate(5),1.3)

        # A paused wallpaper stays on screen, so its picture must be that very frame.
        time.sleep(.5)
        (work/'pause').write_text('on')
        engine.send_signal(signal.SIGUSR2)
        time.sleep(1)
        with self.subTest('paused: no copies'):
            self.assertEqual(self.rate(2),0)
        from PIL import Image, ImageChops, ImageStat
        subprocess.run(['grim','-o','HEADLESS-1',str(self.root/'screen.png')],env=self.env,check=True)
        screen = Image.open(self.root/'screen.png').convert('RGB')
        self.assertGreater(max(ImageStat.Stat(screen).stddev),20)
        difference = ImageChops.difference(screen,player.live_frame(self.mailbox,0))
        with self.subTest('paused: the picture is the one on screen'):
            self.assertLess(max(ImageStat.Stat(difference).mean),1)


if __name__ == '__main__':
    unittest.main()
