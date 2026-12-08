"""Review/apply contract with real temporary files and the system GIO Trash."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'modules/quickintosh/island-shelf/cleanup_ops.py'
spec = importlib.util.spec_from_file_location('cleanup_ops', SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Cleaner(module.CleanupOperations):
    def __init__(self, home):
        self.root = home / '.local/state/quickintosh/island-shelf'


class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='qi-cleanup-')
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.cache = self.home / '.cache'
        self.logs = self.home / '.local/state/logs'
        self.cache.mkdir()
        self.logs.mkdir(parents=True)
        self.environment = patch.dict(os.environ, {
            'HOME': str(self.home), 'XDG_CACHE_HOME': str(self.cache),
            'XDG_STATE_HOME': str(self.home / '.local/state'),
            'XDG_DATA_HOME': str(self.home / '.local/share'),
            'DBUS_SESSION_BUS_ADDRESS': 'unix:path=/nonexistent',
            'GIO_USE_VFS': 'local',
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.cleaner = Cleaner(self.home)

    def item(self, name='app', content='rebuildable'):
        folder = self.cache / name
        folder.mkdir()
        (folder / 'data').write_text(content)
        return folder

    def request(self, review, paths):
        return dict(confirmed=True, token=review['token'], paths=[str(p) for p in paths])

    @unittest.skipUnless(shutil.which('gio'), 'GIO is required for the actual Trash test')
    def test_actual_trash_preserves_contents_and_original_documents(self):
        folder = self.item()
        document = self.home / 'original.txt'
        document.write_text('keep')
        review = self.cleaner.cleanup_review({})
        self.assertEqual(review['items'][0]['size'], 11)
        self.assertTrue(folder.exists())
        result = self.cleaner.cleanup_apply(self.request(review, [folder]))
        self.assertEqual(result['failed'], [])
        self.assertEqual(result['moved'], [str(folder)])
        self.assertFalse(folder.exists())
        trash = self.home / '.local/share/Trash'
        self.assertEqual((trash / 'files/app/data').read_text(), 'rebuildable')
        self.assertIn(str(folder), (trash / 'info/app.trashinfo').read_text())
        self.assertEqual(document.read_text(), 'keep')
        self.assertFalse((self.cleaner.root / 'cleanup-review.json').exists())

    def test_all_selection_validated_before_any_move(self):
        first = self.item('first')
        second = self.item('second')
        review = self.cleaner.cleanup_review({})
        (second / 'data').write_text('changed after review')
        with patch.object(module.subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'changed'):
                self.cleaner.cleanup_apply(self.request(review, [first, second]))
            run.assert_not_called()
        self.assertTrue(first.exists())

    def test_reject_unreviewed_stale_and_unconfirmed(self):
        folder = self.item()
        review = self.cleaner.cleanup_review({})
        for request in [dict(token=review['token'], paths=[str(folder)]),
                        self.request(review, [self.home / 'Documents']),
                        dict(confirmed=True, token='wrong', paths=[str(folder)])]:
            with self.assertRaises(ValueError):
                self.cleaner.cleanup_apply(request)
        target = self.cleaner.root / 'cleanup-review.json'
        record = json.loads(target.read_text())
        record['created'] = time.time() - 901
        target.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, 'again'):
            self.cleaner.cleanup_apply(self.request(review, [folder]))

    def test_symlinks_and_redirected_roots_are_excluded(self):
        folder = self.item()
        (folder / 'link').symlink_to(self.home)
        (self.cache / 'linked').symlink_to(self.logs, target_is_directory=True)
        review = self.cleaner.cleanup_review({})
        self.assertEqual(review['items'], [])
        self.assertEqual(review['skipped'], 2)
        with patch.dict(os.environ, {'XDG_CACHE_HOME': '/tmp'}):
            self.assertNotIn('cache', self.cleaner.cleanup_roots())
        with patch.dict(os.environ, {'XDG_CACHE_HOME': str(self.home)}):
            self.assertNotIn('cache', self.cleaner.cleanup_roots())

    def test_symlink_replacement_after_review_is_rejected(self):
        folder = self.item()
        review = self.cleaner.cleanup_review({})
        shutil.rmtree(folder)
        folder.symlink_to(self.logs, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.cleaner.cleanup_apply(self.request(review, [folder]))

    def test_scope_and_deadline_bound(self):
        self.item()
        (self.logs / 'app.log').write_text('log')
        review = self.cleaner.cleanup_review({'scopes': ['logs']})
        self.assertEqual([r['scope'] for r in review['items']], ['logs'])
        with self.assertRaises(ValueError):
            self.cleaner.cleanup_snapshot(self.cache, time.monotonic() - 1)
        with self.assertRaises(ValueError):
            self.cleaner.cleanup_review({'scopes': ['documents']})

    def test_reports_partial_trash_failure_without_claiming_success(self):
        folder = self.item()
        review = self.cleaner.cleanup_review({})
        with patch.object(module.subprocess, 'run', side_effect=OSError('unavailable')):
            result = self.cleaner.cleanup_apply(self.request(review, [folder]))
        self.assertEqual(result['moved'], [])
        self.assertEqual(result['failed'], [str(folder)])
        self.assertTrue(folder.exists())

    def test_schedule_disabled_by_default_and_requires_review(self):
        self.assertFalse(self.cleaner.cleanup_tick()['enabled'])
        self.assertFalse((self.cleaner.root/'cleanup-schedule.json').exists())
        with self.assertRaises(ValueError):
            self.cleaner.cleanup_schedule(dict(enabled=True))
        self.item()
        review=self.cleaner.cleanup_review({})
        result=self.cleaner.cleanup_schedule(dict(self.request(review,[self.cache/'app']),enabled=True))
        self.assertTrue(result['enabled'])
        self.assertGreater(result['next'],time.time()+6*86400)
        self.assertEqual(Cleaner(self.home).cleanup_schedule({})['paths'],result['paths'])
        self.assertFalse(self.cleaner.cleanup_schedule(dict(enabled=False))['enabled'])

    @unittest.skipUnless(shutil.which('gio'), 'GIO required')
    def test_schedule_only_approved_unchanged_old_locations(self):
        old=self.item('old');recent=self.item('recent');replaced=self.item('replaced')
        review=self.cleaner.cleanup_review({})
        schedule=self.cleaner.cleanup_schedule(dict(self.request(review,[old,recent,replaced]),enabled=True))
        future=schedule['next']+1
        # The recent tree remains in active use at the due date.
        os.utime(recent/'data',(future,future))
        saved=self.cache/'saved';replaced.rename(saved);replaced.mkdir();(replaced/'private').write_text('retain')
        newcomer=self.item('unreviewed')
        result=self.cleaner.cleanup_tick(now=future)
        self.assertEqual(result['last']['moved'],[str(old)])
        self.assertEqual(set(result['last']['skipped']),{str(recent),str(replaced)})
        self.assertTrue(newcomer.exists());self.assertTrue(recent.exists());self.assertTrue(replaced.exists())
        self.assertEqual((self.home/'.local/share/Trash/files/old/data').read_text(),'rebuildable')
        with patch.object(module.subprocess,'run') as run:
            self.cleaner.cleanup_tick(now=future+60)
            run.assert_not_called()


    def project(self, name='Project', marker='Cargo.toml', output='target'):
        project = self.home/name
        project.mkdir(parents=True)
        (project/marker).write_text('fixture project')
        generated = project/output
        generated.mkdir()
        (generated/'compiled').write_text('generated bytes')
        (project/'source.rs').write_text('original source')
        return project, generated

    @unittest.skipUnless(shutil.which('gio'), 'GIO required')
    def test_explicit_project_actual_trash_preserves_source_and_other_projects(self):
        project, generated = self.project()
        other, untouched = self.project('Other')
        self.assertEqual(self.cleaner.cleanup_review({})['items'], [])
        review = self.cleaner.cleanup_review({'projects':[project.as_uri()]})
        self.assertEqual([r['path'] for r in review['items']], [str(generated)])
        self.assertEqual(review['items'][0]['scope'], 'project')
        result = Cleaner(self.home).cleanup_apply(self.request(review,[generated]))
        self.assertEqual(result['moved'],[str(generated)])
        self.assertEqual((self.home/'.local/share/Trash/files/target/compiled').read_text(),'generated bytes')
        self.assertEqual((project/'source.rs').read_text(),'original source')
        self.assertTrue(untouched.exists())

    def test_projects_reject_parent_escape_private_remote_and_symlink_locations(self):
        project, generated = self.project()
        (self.home/'redirect').symlink_to(project,target_is_directory=True)
        values=[str(self.home),str(self.home/'redirect'),str(self.home/'Project/../../outside'),str(self.home/'.ssh'), 'file://remote/Project', project.as_uri()+'?query=1']
        for value in values:
            with self.subTest(value=value),self.assertRaises(ValueError):
                self.cleaner.cleanup_review({'projects':[value]})
        with self.assertRaises(ValueError):self.cleaner.cleanup_review({'projects':['x']*9})
        self.assertTrue(generated.exists())

    def test_project_output_allowlist_does_not_guess_dist_sources_or_node_modules(self):
        project, generated = self.project('Node','package.json','.next')
        for name in ['dist','src','build','node_modules']:(project/name).mkdir()
        review=self.cleaner.cleanup_review({'projects':[str(project)]})
        self.assertEqual([r['path'] for r in review['items']],[str(generated)])
        cmake, build=self.project('Cmake','CMakeLists.txt','build')
        self.assertFalse(self.cleaner.cleanup_review({'projects':[str(cmake)]})['items'])
        (build/'CMakeCache.txt').write_text('generated cache')
        self.assertEqual(self.cleaner.cleanup_review({'projects':[str(cmake)]})['items'][0]['path'],str(build))

    def test_project_changes_or_marker_removal_abort_entire_selected_batch(self):
        project, generated=self.project()
        cache=self.item()
        review=self.cleaner.cleanup_review({'projects':[str(project)]})
        (generated/'compiled').write_text('rebuilt since review')
        with self.assertRaises(ValueError):self.cleaner.cleanup_apply(self.request(review,[cache,generated]))
        self.assertTrue(cache.exists());self.assertTrue(generated.exists())
        review=self.cleaner.cleanup_review({'projects':[str(project)]})
        (project/'Cargo.toml').unlink()
        with self.assertRaises(ValueError):self.cleaner.cleanup_apply(self.request(review,[cache,generated]))
        self.assertTrue(cache.exists())

    def test_project_outputs_are_manual_only_and_uri_is_decoded(self):
        project, generated=self.project('Projeto com espaço')
        review=self.cleaner.cleanup_review({'projects':[project.as_uri(),str(project)]})
        self.assertEqual(len(review['items']),1)
        with self.assertRaises(ValueError):
            self.cleaner.cleanup_schedule(dict(self.request(review,[generated]),enabled=True))
        self.assertFalse(self.cleaner.cleanup_schedule({})['enabled'])
        self.assertTrue(generated.exists())

    def test_project_manifest_and_nested_output_links_are_rejected(self):
        project, generated=self.project()
        (project/'Cargo.toml').unlink();(project/'Cargo.toml').symlink_to(project/'source.rs')
        with self.assertRaises(ValueError):self.cleaner.cleanup_review({'projects':[str(project)]})
        (project/'Cargo.toml').unlink();(project/'Cargo.toml').write_text('valid')
        (generated/'linked').symlink_to(project/'source.rs')
        review=self.cleaner.cleanup_review({'projects':[str(project)]})
        self.assertEqual(review['items'],[]);self.assertEqual(review['skipped'],1)

if __name__ == '__main__':
    unittest.main()
