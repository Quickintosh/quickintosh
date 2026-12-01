"""Check the built Arch bundle cannot launch an undecorated Nautilus process."""
from pathlib import Path
import os, unittest

BUNDLE = os.environ.get('QUICKINTOSH_TEST_BUNDLE')

@unittest.skipUnless(BUNDLE, 'Compiled Arch bundle required')
class FinderEntrypoints(unittest.TestCase):
    def test_direct_command_uses_finder_integration(self):
        runtime = Path(BUNDLE) / 'runtime'
        self.assertEqual((runtime / 'bin/nautilus').resolve(),
                         (runtime / 'bin/quickintosh-finder').resolve())
        wrapper = (runtime / 'bin/nautilus').read_text()
        for setting in ['LD_PRELOAD=', 'QUICKINTOSH_FINDER_CONTROL=', 'G_RESOURCE_OVERLAYS=']:
            self.assertIn(setting, wrapper)
        self.assertIn('/bin:', wrapper)  # private Nautilus dependency precedes public alias

    def test_dbus_activation_uses_same_wrapper(self):
        runtime = Path(BUNDLE) / 'runtime'
        service = (runtime / 'share/dbus-1/services/org.gnome.Nautilus.service').read_text()
        executable = next(line[5:].split()[0] for line in service.splitlines() if line.startswith('Exec='))
        self.assertEqual(Path(executable).resolve(), (runtime / 'bin/quickintosh-finder').resolve())
        self.assertIn('--gapplication-service', service)

if __name__ == '__main__':
    unittest.main()
