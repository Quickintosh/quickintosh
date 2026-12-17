"""The wallpaper engine follows its releases without anyone editing a checksum."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('update_engine', ROOT/'scripts/update-wallpaper-engine.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def release(tag, **changes):
    return dict(dict(tag_name=tag,draft=False,prerelease=False,assets=[{'name':tool.ASSET}]),**changes)


class Update(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.pin = Path(directory.name)/'pin.json'
        self.before = {'version':'0.9.13','rev':'a'*40,'readyMade':'sha256-old'}
        self.pin.write_text(json.dumps(self.before))

    def run_update(self, *releases):
        return tool.update(self.pin,lambda:list(releases),lambda version:('b'*40,'sha256-'+version))

    def test_newest_release_is_compared_as_numbers(self):
        self.assertEqual(self.run_update(release('v0.9.9'),release('v0.10.0'),release('v0.9.14')),'0.10.0')
        self.assertEqual(json.loads(self.pin.read_text()),{'version':'0.10.0','rev':'b'*40,'readyMade':'sha256-0.10.0'})

    def test_four_part_versions(self):
        self.assertEqual(self.run_update(release('v0.9.13.2'),release('v0.9.13.1')),'0.9.13.2')

    def test_unfinished_releases_and_older_ones_change_nothing(self):
        self.assertIsNone(self.run_update(release('v0.9.13'),release('v0.9.12'),release('v1.0.0',prerelease=True),
                                          release('v1.0.0',draft=True),release('v1.0.0',assets=[]),release('nightly')))
        self.assertIsNone(self.run_update())
        self.assertEqual(json.loads(self.pin.read_text()),self.before)

    def test_daily_job_tests_before_it_delivers(self):
        job = (ROOT/'.github/workflows/wallpaper-engine-update.yml').read_text()
        order = [job.index(step) for step in ('schedule:','scripts/update-wallpaper-engine.py','.#wallpaper-engine-core',
                 'tests/test_wallpaper_engine_demand.py','git push','gh workflow run arch-cache.yml','if: failure()')]
        self.assertEqual(order,sorted(order))


if __name__ == '__main__':
    unittest.main()
