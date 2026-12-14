import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ENGINE = Path(__file__).resolve().parents[1]/'modules/quickintosh/engine'
sys.path.insert(0, str(ENGINE))
import catalog
import player


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.root = self.home/'.steam/steam/steamapps'
        self.root.mkdir(parents=True)
        self.second = self.home/'Other drive'
        (self.root/'libraryfolders.vdf').write_text('"path" "'+str(self.second)+'"')
        self.workshop = self.second/'steamapps/workshop/content/431960'

    def create(self,folder,**data):
        folder.mkdir(parents=True)
        (folder/'project.json').write_text(json.dumps(data))
        (folder/'preview.jpg').write_bytes(b'jpg')

    def test_installed_and_missing_presets(self):
        self.create(self.workshop/'101',dependency='102',preset={'color':'1 1 1'})
        self.assertEqual(catalog.scan(home=self.home)[0]['error'],'Missing dependency')
        self.create(self.workshop/'102',file='scene.json',type='Scene',
                    general={'properties':{'color':{'type':'color'}}})
        (self.workshop/'102/scene.pkg').touch()
        projects=catalog.scan(home=self.home)
        self.assertEqual(len(projects),2)
        self.assertEqual(projects[0]['renderer'],'scene')
        self.assertEqual(projects[0]['properties']['color']['type'],'color')
        self.assertFalse(projects[0]['error'])
        self.assertTrue(player.native_project(projects[0]))

    def test_incomplete_files_and_traversal(self):
        self.create(self.workshop/'103',type='web',file='index.html',preview='../private')
        (self.workshop/'private').write_text('private')
        (self.workshop/'103/index.html').touch()
        self.create(self.workshop/'104')
        (self.workshop/'104/project.json').write_bytes(b'{broken')
        projects=catalog.scan(home=self.home)
        self.assertEqual([p['error'] for p in projects],['Empty project file','Incomplete metadata'])
        self.assertNotIn('private',projects[0]['preview'])

    def test_default_and_custom_projects(self):
        folder=self.root/'common/wallpaper_engine/projects/defaultprojects/techno'
        self.create(folder,file='techno.json')
        (folder/'techno.json').write_text('{}')
        custom=self.home/'custom'
        self.create(custom,file='sample.mp4',type='Video')
        (custom/'sample.mp4').write_bytes(b'mp4')
        items=catalog.scan([str(custom)],self.home)
        self.assertEqual({p['section'] for p in items},{'default','custom'})
        self.assertEqual({p['kind'] for p in items},{'scene','video'})
        cmd=player.command(Path('/bin'),items[0],{},'DP-2',self.home)
        self.assertEqual(cmd[cmd.index('--volume')+1],'0')
        self.assertEqual(cmd[cmd.index('--screen-root')+1],'DP-2')
        self.assertIn('--no-audio-processing',cmd)

    @patch.dict(os.environ,{'XDG_RUNTIME_DIR':'/run/user/test','WAYLAND_DISPLAY':'wayland-test'})
    def test_web_network_and_metadata_overlay(self):
        project=self.workshop/'105'
        self.create(project,type='web',file='index.html',general={'properties':{'level':{'type':'slider','value':'2'}}})
        (project/'index.html').write_text('hello')
        item=catalog.scan(home=self.home)[0]
        for net in (False,True):
            cmd=player.command(Path('/bin'),item,{'internet':net},'DP-1',self.home)
            self.assertEqual(cmd[0],'/bin/bwrap')
            self.assertIn('--unshare-all',cmd)
            self.assertIn('--clearenv',cmd)
            self.assertEqual('--share-net' in cmd,net)
        self.assertEqual(catalog.metadata(project)['general']['properties']['level']['value'],'2')
        self.assertEqual(catalog.metadata(self.home)['general']['properties']['level']['value'],2)
        with self.assertRaises(ValueError):
            player.command(Path('/bin'),dict(item,renderer='scene'),{},'DP-1',self.home)

    def test_supervisor_clean_exit_without_project(self):
        env=dict(os.environ, XDG_RUNTIME_DIR=str(self.home), XDG_CACHE_HOME=str(self.home/'.cache'))
        proc=subprocess.run([sys.executable,str(ENGINE/'player.py'),'DP-1'],input=b'',env=env,timeout=4)
        self.assertEqual(proc.returncode,0)
        self.assertFalse(list(self.home.rglob('*/log')))

    def test_share_only_unmodified_local_videos(self):
        folder=self.workshop/'117'
        self.create(folder,type='video',file='movie.mp4')
        movie=folder/'movie.mp4'
        movie.write_bytes(b'media')
        project=catalog.scan(home=self.home)[0]
        self.assertEqual(player.shared_video(project,{}),str(movie))
        for options in [{'fps':24},{'volume':2},{'zoom':1.1},{'scaling':'center'}]:
            self.assertFalse(player.shared_video(project,options))
        self.assertFalse(player.shared_video(dict(project,dependency='42'),{}))
        (folder/'project.json').write_text('{"file":"../private.mp4"}')
        self.assertFalse(player.shared_video(project,{}))

    def test_live_frames_and_truncation(self):
        import struct
        path = self.home/'live.lwfm'
        header = struct.pack('<4s5IQ32x',b'LWFM',1,2,1,8,3,2)
        pixels = bytes([1,2,3,255,4,5,6,255])
        path.write_bytes(header+bytes(16)+pixels)
        self.assertEqual(player.live_frame(path,0,True),2)
        self.assertIsNone(player.live_frame(path,3))
        self.assertEqual(player.live_frame(path,2).getpixel((1,0)),(6,5,4))
        path.write_bytes(header+pixels)
        self.assertIsNone(player.live_frame(path,0))

    def test_control_line_boundaries(self):
        values=player.properties({'values':{'message':'a\npath=/other','on':True}})
        self.assertEqual(values,['message=a path=/other','on=true'])


if __name__=='__main__':
    unittest.main()
