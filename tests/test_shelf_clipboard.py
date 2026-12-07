"""Clipboard metadata with an isolated synthetic history; never reads live clipboard."""
from pathlib import Path
import json,os,sys,tempfile,unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))
from backend import Shelf


class ClipboardTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.home=Path(self.temp.name);self.folder=self.home/'.cache/quickshell/spotlight_clip';self.folder.mkdir(parents=True)
  self.patch=patch('pathlib.Path.home',return_value=self.home);self.patch.start();self.addCleanup(self.patch.stop)
  self.shelf=Shelf(self.home/'state')
 def item(self,name='sample.txt',text='Private synthetic text',stamp=1):
  path=self.folder/name;path.write_text(text);os.utime(path,(stamp,stamp));return str(path)
 def action(self,action,path,**values):return self.shelf.handle(dict(action=action,path=path,**values))
 def test_old_pins_and_favorites_survive_recent_limit(self):
  paths=[self.item(str(i)+'.txt',str(i),i+1) for i in range(90)]
  self.action('pinClip',paths[0]);self.action('favoriteClip',paths[1])
  rows=Shelf(self.home/'state').clipboard()
  self.assertEqual(len(rows),80);self.assertEqual([r['path'] for r in rows[:2]],paths[:2])
  self.assertTrue(rows[0]['pinned']);self.assertTrue(rows[1]['favorite'])
 def test_tags_deduplicate_and_persist_without_copying_content(self):
  path=self.item();result=self.action('tagClip',path,tags=[' Work ','Personal','Work',''])
  self.assertEqual(result['items'][0]['tags'],['Work','Personal'])
  self.assertEqual(Shelf(self.home/'state').clipboard()[0]['tags'],['Work','Personal'])
  self.assertNotIn('Private synthetic text',(self.shelf.root/'clipboard-meta.json').read_text())
 def test_invalid_tags_do_not_change_existing_metadata(self):
  path=self.item();self.action('tagClip',path,tags=['keep'])
  for tags in ['wrong',['x'*33],list(map(str,range(9))),['line\nbreak'],[False]]:
   with self.subTest(tags=tags),self.assertRaises(ValueError):self.action('tagClip',path,tags=tags)
  self.assertEqual(self.shelf.clipboard()[0]['tags'],['keep'])
 def test_pin_and_favorite_toggle_independently(self):
  path=self.item();self.action('favoriteClip',path);self.action('pinClip',path)
  result=self.action('pinClip',path)['items'][0]
  self.assertTrue(result['favorite']);self.assertFalse(result['pinned'])
  self.assertFalse(self.action('favoriteClip',path)['items'][0]['favorite'])
 def test_remove_deletes_entry_and_its_metadata_only(self):
  path=self.item();other=self.item('other.txt');self.action('tagClip',path,tags=['delete'])
  result=self.action('removeClip',path)
  self.assertFalse(Path(path).exists());self.assertTrue(Path(other).exists())
  self.assertEqual(len(result['items']),1);self.assertNotIn(path,json.loads((self.shelf.root/'clipboard-meta.json').read_text()))
 def test_outside_and_symlink_entries_rejected(self):
  outside=self.home/'outside.txt';outside.write_text('untouched')
  link=self.folder/'link.txt';link.symlink_to(outside)
  for path in [str(outside),str(link)]:
   with self.assertRaises(ValueError):self.action('tagClip',path,tags=['bad'])
  self.assertEqual(self.shelf.clipboard(),[]);self.assertEqual(outside.read_text(),'untouched')
 def test_metadata_cannot_replace_clip_path_or_body(self):
  path=self.item();(self.shelf.root/'clipboard-meta.json').write_text(json.dumps({path:{'text':'wrong','path':'/wrong','sourceApp':'Example app','tags':['work']}}))
  row=self.shelf.clipboard()[0]
  self.assertEqual(row['path'],path);self.assertEqual(row['text'],'Private synthetic text');self.assertEqual(row['sourceApp'],'Example app')
 def test_preview_is_bounded_and_classifies_links_and_colors(self):
  self.item('large.txt','z'*100000)
  self.item('link.txt','https://example.test')
  self.item('color.txt','#aabbcc')
  rows=self.shelf.clipboard();self.assertEqual(len(next(r['text'] for r in rows if r['path'].endswith('large.txt'))),4096)
  self.assertEqual({r['kind'] for r in rows},{'text','link','color'})


if __name__=='__main__':unittest.main()
