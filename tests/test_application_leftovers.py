"""Exact desktop identities, review freshness and real reversible uninstall."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))
from backend import Shelf


class AppLeftovers(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='qi-app-leftovers-')
        self.addCleanup(self.temporary.cleanup)
        self.home=Path(self.temporary.name)
        self.env=patch.dict(os.environ,dict(HOME=str(self.home),XDG_CONFIG_HOME=str(self.home/'.config'),XDG_CACHE_HOME=str(self.home/'.cache'),XDG_DATA_HOME=str(self.home/'.local/share'),XDG_STATE_HOME=str(self.home/'.local/state'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',GIO_USE_VFS='local'))
        self.env.start();self.addCleanup(self.env.stop)
        self.launcher=self.home/'.local/share/applications/org.example.Editor.desktop'
        self.launcher.parent.mkdir(parents=True)
        self.launcher.write_text('[Desktop Entry]\nName=Editor\nExec=/bin/true\nType=Application\n')
        self.shelf=Shelf(self.home/'worker-state')
        self.row=dict(id=str(self.launcher),kind='shortcut',removable=True,name='Editor')
        self.shelf.applications=lambda event=None:dict(type='applications',items=[self.row] if self.launcher.exists() else [])

    def folder(self,base,key='org.example.Editor'):
        path=self.home/base/key;path.mkdir(parents=True);(path/'data').write_text('retain or trash');return path

    def test_exact_ids_only_and_no_symlink_ancestors(self):
        own=self.folder('.config');other=self.folder('.config','Editor');ambiguous=self.folder('.cache','org.example.Editor-other')
        self.assertEqual(self.shelf.app_data_candidates(self.row),[own])
        self.assertTrue(other.exists() and ambiguous.exists())
        self.row['id']=str(self.launcher.with_name('editor.desktop'))
        self.assertEqual(self.shelf.app_data_candidates(self.row),[])
        self.row['id']=str(self.launcher)
        own.rename(own.with_name('saved'));own.symlink_to(own.with_name('saved'))
        self.assertEqual(self.shelf.app_data_candidates(self.row),[])

    @unittest.skipUnless(shutil.which('gio'),'GIO required')
    def test_real_native_launcher_and_reviewed_data_go_to_trash(self):
        config=self.folder('.config');cache=self.folder('.cache');share=self.folder('.local/share');state=self.folder('.local/state')
        conf=self.home/'.config/org.example.Editor.conf';conf.write_text('config')
        review=self.shelf.application_data(dict(id=self.row['id']))
        self.assertEqual(len(review['items']),5)
        self.assertEqual(next(row['size'] for row in review['items'] if row['path']==str(conf)),6)
        self.shelf.uninstall(dict(id=self.row['id'],confirmed=True,removeData=True))
        for path in [self.launcher,config,cache,share,state,conf]:self.assertFalse(path.exists())
        trash=self.home/'.local/share/Trash'
        self.assertEqual(len(list((trash/'info').glob('*.trashinfo'))),6)
        self.assertEqual(len(list((trash/'files').rglob('data'))),4)

    def test_changed_data_rejected_before_uninstall(self):
        config=self.folder('.config');self.shelf.application_data(dict(id=self.row['id']))
        (config/'data').write_text('changed after review')
        with patch('app_ops.subprocess.run') as run:
            with self.assertRaisesRegex(ValueError,'changed'):
                self.shelf.uninstall(dict(id=self.row['id'],confirmed=True,removeData=True))
            run.assert_not_called()
        self.assertTrue(self.launcher.exists())

    @unittest.skipUnless(shutil.which('gio'),'GIO required')
    def test_new_data_after_review_is_preserved(self):
        self.shelf.application_data(dict(id=self.row['id']))
        new=self.folder('.config')
        self.shelf.uninstall(dict(id=self.row['id'],confirmed=True,removeData=True))
        self.assertTrue(new.exists())

    @unittest.skipUnless(shutil.which('gio'),'GIO required')
    def test_default_uninstall_keeps_personal_data(self):
        config=self.folder('.config')
        self.shelf.uninstall(dict(id=self.row['id'],confirmed=True))
        self.assertTrue(config.exists());self.assertFalse(self.launcher.exists())

    def test_removing_data_requires_review(self):
        self.folder('.config')
        with self.assertRaisesRegex(ValueError,'Review'):
            self.shelf.uninstall(dict(id=self.row['id'],confirmed=True,removeData=True))


if __name__=='__main__':unittest.main()
