"""The GPU wrapper uses the host's NVIDIA libraries; no driver is downloaded or rebuilt."""
from pathlib import Path
from unittest.mock import patch
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT/'nix/gpu/host-nvidia.sh'
VERSION = '620.85.02'
OPEN = 'NVRM version: NVIDIA UNIX Open Kernel Module for x86_64  {}  Release Build  (builder@)\nGCC version:  gcc version 16.2.1 (GCC)\n'
PROPRIETARY = 'NVRM version: NVIDIA UNIX x86_64 Kernel Module  {}  Wed Dec  2 00:00:00 UTC 2026\nGCC version:  gcc version 16.2.1 (GCC)\n'
PRINT_ENV = ['sh', '-c', 'printf "%s\\n" "$GBM_BACKENDS_PATH" "$__EGL_VENDOR_LIBRARY_FILENAMES" "$LD_LIBRARY_PATH"; exit 7']


class Wrapper(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.lib = self.base/'usr/lib'
        self.runtime = self.base/'run'
        self.egl = self.base/'nix-egl'
        for path in (self.lib, self.runtime, self.egl):
            path.mkdir(parents=True)
        (self.egl/'libnvidia-egl-gbm.so.1').write_text('nix')
        source = SCRIPT.read_text()
        for old, new in {'@bash@': shutil.which('bash'), '@coreutils@': str(Path(shutil.which('mktemp')).parent.parent),
                         '@egl@': str(self.egl), '/proc/driver/nvidia/version': str(self.base/'version'),
                         '/usr/lib': str(self.lib)}.items():
            source = source.replace(old, new)
        self.script = self.base/'wrapper/bin/host-nvidia'
        self.script.parent.mkdir(parents=True)
        self.script.write_text(source)
        self.script.chmod(0o755)

    def driver(self, kernel=VERSION, libraries=VERSION, template=OPEN):
        (self.base/'version').write_text(template.format(kernel))
        for name in ('libEGL_nvidia.so', 'libnvidia-allocator.so', 'libnvidia-eglcore.so'):
            for link in self.lib.glob(name + '*'):
                link.unlink()
            (self.lib/f'{name}.{libraries}').write_text(libraries)
        (self.lib/'libEGL_nvidia.so.0').symlink_to(f'libEGL_nvidia.so.{libraries}')
        (self.lib/'libnvidia-allocator.so.1').symlink_to(f'libnvidia-allocator.so.{libraries}')
        (self.lib/'libnvidia-egl-gbm.so.1').write_text('host')
        (self.lib/'libc.so.6').touch()

    def run_wrapper(self, **extra):
        env = dict(PATH=os.environ['PATH'], XDG_RUNTIME_DIR=str(self.runtime), GBM_BACKENDS_PATH='/mesa/gbm',
                   __EGL_VENDOR_LIBRARY_FILENAMES='/mesa/50_mesa.json', LD_LIBRARY_PATH='/mesa/lib')
        env.update(extra)
        result = subprocess.run([self.script, *PRINT_ENV], env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 7, result.stderr)
        return result.stdout.splitlines(), result.stderr

    def assert_mesa_only(self, values):
        self.assertEqual(values, ['/mesa/gbm', '/mesa/50_mesa.json', '/mesa/lib'])
        self.assertEqual(list(self.runtime.iterdir()), [])

    def test_mesa_environment_is_untouched_without_nvidia(self):
        values, error = self.run_wrapper()
        self.assert_mesa_only(values)
        self.assertEqual(error, '')

    def test_host_driver_is_added_beside_mesa(self):
        for template in (OPEN, PROPRIETARY):
            with self.subTest(template=template[:40]):
                self.driver(template=template)
                (gbm, vendor, libraries), error = self.run_wrapper()
                self.assertEqual(error, '')
                gbm, mesa = gbm.split(':')
                self.assertEqual(mesa, '/mesa/gbm')
                self.assertEqual((Path(gbm)/'nvidia-drm_gbm.so').resolve().name, 'libnvidia-allocator.so.'+VERSION)
                vendor, mesa = vendor.split(':')
                self.assertEqual(mesa, '/mesa/50_mesa.json')
                # A bare soname also works for host and 32-bit programs.
                self.assertEqual(json.loads(Path(vendor).read_text())['ICD']['library_path'], 'libEGL_nvidia.so.0')
                mesa, farm = libraries.split(':')
                self.assertEqual(mesa, '/mesa/lib')
                self.assertTrue((Path(farm)/'libEGL_nvidia.so.0').exists())
                self.assertTrue((Path(farm)/('libnvidia-eglcore.so.'+VERSION)).exists())

    def test_only_driver_libraries_cross_into_nix(self):
        self.driver()
        (_, _, libraries), _ = self.run_wrapper()
        farm = Path(libraries.split(':')[-1])
        self.assertFalse((farm/'libc.so.6').exists())
        # Platform plugins link against the C library, so they come from Nix.
        self.assertEqual((farm/'libnvidia-egl-gbm.so.1').read_text(), 'nix')

    def test_driver_update_needs_no_rebuild(self):
        self.driver()
        (_, _, before), _ = self.run_wrapper()
        self.assertEqual(self.run_wrapper()[0][2], before)
        self.driver('630.10', '630.10')
        (_, _, after), error = self.run_wrapper()
        self.assertEqual(error, '')
        self.assertNotEqual(before, after)
        self.assertEqual((Path(after.split(':')[-1])/'libEGL_nvidia.so.0').read_text(), '630.10')

    def test_pending_reboot_is_explained(self):
        self.driver(kernel=VERSION, libraries='630.10')
        values, error = self.run_wrapper()
        self.assert_mesa_only(values)
        self.assertIn('Restart the computer', error)

    def test_similar_version_is_not_a_match(self):
        self.driver(kernel='620.85.02', libraries='620.85')
        self.assertIn('Restart the computer', self.run_wrapper()[1])

    def test_missing_host_libraries_are_explained(self):
        (self.base/'version').write_text(OPEN.format(VERSION))
        values, error = self.run_wrapper()
        self.assert_mesa_only(values)
        self.assertIn('nvidia-utils', error)

    def test_missing_runtime_directory_is_explained(self):
        self.driver()
        values, error = self.run_wrapper(XDG_RUNTIME_DIR='')
        self.assert_mesa_only(values)
        self.assertIn('XDG_RUNTIME_DIR', error)

    def test_concurrent_launches_share_one_directory(self):
        self.driver()
        env = dict(PATH=os.environ['PATH'], XDG_RUNTIME_DIR=str(self.runtime))
        jobs = [subprocess.Popen([self.script, *PRINT_ENV], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                for _ in range(12)]
        results = [job.communicate(timeout=20) for job in jobs]
        self.assertEqual({error for _, error in results}, {''})
        self.assertEqual(len({output for output, _ in results}), 1)
        self.assertEqual(len(list((self.runtime/'quickintosh-gpu').iterdir())), 1)


class Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('gpu_check', ROOT/'arch/gpu_check.py')
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def verdict(self, *cards):
        return self.mod.problems([dict(node=f'renderD{128+i}', driver=d, vendor=v) for i, (d, v) in enumerate(cards)])

    def test_matching_drivers_pass(self):
        self.assertEqual(self.verdict(('nvidia', 'NVIDIA'), ('i915', 'Mesa Project')), [])
        self.assertEqual(self.verdict(), [])

    def test_nvidia_card_on_mesa_is_a_failure(self):
        for vendor in ('Mesa Project', None):
            with self.subTest(vendor=vendor):
                problem, = self.verdict(('nvidia', vendor), ('i915', 'Mesa Project'))
                self.assertIn('renderD128', problem)
                self.assertIn('NVIDIA', problem)

    def test_other_cards_never_block_an_installation(self):
        self.assertEqual(self.verdict(('i915', None), ('nouveau', 'Mesa Project'), ('virtio_gpu', None)), [])

    def test_exit_status_reports_the_problem(self):
        bad = [dict(node='renderD128', driver='nvidia', vendor='Mesa Project')]
        with patch.object(self.mod, 'cards', return_value=bad), patch('builtins.print') as output:
            self.assertEqual(self.mod.main(['libgbm.so.1']), 1)
        self.assertIn('renderD128', str(output.call_args_list))
        with patch.object(self.mod, 'cards', return_value=[]):
            self.assertEqual(self.mod.main(['libgbm.so.1']), 0)


class Validation(unittest.TestCase):
    """Installer and updater share standalone.check_graphics."""
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT/'arch'))
        cls.addClassCleanup(sys.path.remove, str(ROOT/'arch'))
        spec = importlib.util.spec_from_file_location('gpu_standalone', ROOT/'arch/standalone.py')
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.graphics = self.base/'graphics'
        (self.graphics/'bin').mkdir(parents=True)
        (self.graphics/'bin/nixGL').touch()
        self.driver = self.base/'version'
        self.enterContext(patch.object(self.mod, 'NVIDIA_DRIVER', self.driver))

    def check(self, status=0):
        done = subprocess.CompletedProcess([], status, stdout=b'report')
        with patch.object(self.mod.subprocess, 'run', return_value=done) as run, patch('builtins.print'):
            self.mod.check_graphics(self.base/'bundle', str(self.graphics), {})
        return run

    def test_old_wrapper_is_rejected_on_nvidia_only(self):
        self.check().assert_not_called()
        self.driver.touch()
        with self.assertRaisesRegex(ValueError, 'installer again'):
            self.check()

    def test_cards_are_checked_through_the_wrapper(self):
        (self.graphics/'lib').mkdir()
        (self.graphics/'lib/libgbm.so.1').touch()
        command = [str(arg) for arg in self.check().call_args.args[0]]
        self.assertEqual(command[0], str(self.graphics/'bin/nixGL'))
        self.assertEqual(command[1], str(self.base/'bundle/runtime/bin/python3'))
        self.assertEqual(Path(command[-2]).name, 'gpu_check.py')
        self.assertEqual(command[-1], str(self.graphics/'lib/libgbm.so.1'))
        with self.assertRaisesRegex(ValueError, 'NVIDIA'):
            self.check(status=1)

    def test_hosts_without_a_wrapper_are_skipped(self):
        self.driver.touch()
        with patch.object(self.mod.subprocess, 'run') as run:
            self.mod.check_graphics(self.base/'bundle', None, {})
        run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
