"""A laptop downloads the wallpaper engine; it never compiles it or waits for a newer one."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ENGINE = Path(__file__).resolve().parents[1]/'modules/quickintosh/engine'
CORE = '/nix/store/'+'a'*32+'-quickintosh-wallpaper-engine-core-1'
# Both commands log their arguments. "offline" makes the cache unreachable.
NIX = '''#!/bin/sh
echo "$(basename "$0") $*" >> "$STATE/log"
case "$(basename "$0")" in
 nix-store) test ! -e "$STATE/offline" ;;
 nix-build)
  while [ $# -gt 0 ]; do case "$1" in --out-link) link=$2;; engine) kind=core;; esac; shift; done
  test -n "$kind" || test ! -e "$STATE/broken" || exit 1
  out="$STATE/out-${kind:-readymade}-$(wc -l < "$STATE/log")"; mkdir -p "$out/bin"; touch "$out/bin/linux-wallpaperengine"
  ln -sfn "$out" "$link" ;;
esac
'''


class Prepare(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.tools, self.state, programs = (self.root/name for name in ('tools','state','bin'))
        for folder in (self.tools/'wallpaper-engine', self.state, programs):
            folder.mkdir(parents=True)
        for name in ('prepare.py','player.py','catalog.py'):
            shutil.copyfile(ENGINE/name, self.tools/name)
        (self.tools/'engine.nix').write_text('{}')
        (self.tools/'wallpaper-engine/pin.json').write_text('{}')
        self.release('1')
        for name in ('nix-store','nix-build'):
            (programs/name).write_text(NIX)
            (programs/name).chmod(0o700)
        self.env = dict(os.environ, HOME=str(self.root), XDG_CACHE_HOME=str(self.root/'cache'),
                        STATE=str(self.state), PATH=str(programs)+':'+os.environ['PATH'])
        self.package = self.root/'cache/quickintosh/engine/package'

    def release(self, version):
        (self.tools/'engine.json').write_text(json.dumps({'path':CORE[:-1]+version}))

    def run_prepare(self):
        return subprocess.run([sys.executable,str(self.tools/'prepare.py')],env=self.env,timeout=20).returncode

    def log(self):
        file = self.state/'log'
        return file.read_text().splitlines() if file.exists() else []

    def kind(self):
        return self.package.resolve().name.split('-')[1]

    def wait(self, condition):
        end = time.monotonic()+10
        while not condition():
            self.assertLess(time.monotonic(), end, self.log())
            time.sleep(.05)

    def test_first_use_downloads_the_compiled_engine_once(self):
        self.assertEqual(self.run_prepare(),0)
        self.assertEqual(self.kind(),'core')
        before = self.log()
        self.assertIn('nix-store --realise '+CORE,before)
        self.assertEqual(self.run_prepare(),0)
        time.sleep(.5)
        self.assertEqual(self.log(),before)

    def test_unreachable_cache_uses_the_ready_made_engine_then_catches_up(self):
        (self.state/'offline').touch()
        self.assertEqual(self.run_prepare(),0)
        self.assertEqual(self.kind(),'readymade')
        (self.state/'offline').unlink()
        self.assertEqual(self.run_prepare(),0)
        self.wait(lambda:self.kind()=='core')

    def test_a_new_release_never_delays_or_replaces_a_working_engine_with_less(self):
        self.assertEqual(self.run_prepare(),0)
        first = self.package.resolve()
        self.release('2')
        (self.state/'offline').touch()
        count = len(self.log())
        self.assertEqual(self.run_prepare(),0)
        self.wait(lambda:len(self.log())>count)
        time.sleep(.5)
        self.assertEqual(self.package.resolve(),first)
        (self.state/'offline').unlink()
        self.assertEqual(self.run_prepare(),0)
        self.wait(lambda:self.package.resolve()!=first)
        self.assertEqual(self.kind(),'core')

    def test_no_engine_at_all_is_reported(self):
        (self.state/'offline').touch()
        (self.state/'broken').touch()
        self.assertNotEqual(self.run_prepare(),0)


if __name__ == '__main__':
    unittest.main()
