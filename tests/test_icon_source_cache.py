"""Metadata caching must preserve artwork, render keys and invalidation."""
import importlib.util,os,sys,tempfile,unittest,shutil
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('cached_materials',Path(__file__).resolve().parents[1]/'shell/src/layered-icons/fast-renderer.py')
with patch.object(sys,'argv',['test',os.environ.get('RSVG_CONVERT','rsvg-convert')]):
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
ART=Path(__file__).resolve().parents[1]/'modules/quickintosh/layered-icons/artwork/discord-canary.png'
class SourceCache(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.source=self.root/'source.png';shutil.copyfile(ART,self.source)
  self.old_cache=m.CACHE;m.CACHE=self.root/'cache';m.CACHE.mkdir();m.prepared.clear();m.source_stamps.clear()
 def tearDown(self):m.CACHE=self.old_cache;self.temp.cleanup()
 def test_warm_fields_avoid_rereading_source_bytes(self):
  original=Path.read_bytes;reads=[]
  def read(path):reads.append(path);return original(path)
  with patch.object(Path,'read_bytes',read):
   first,stamp=m.prepare({'source':str(self.source)})
   for _ in range(50):
    fields,key=m.prepare({'source':str(self.source)});self.assertIs(fields,first);self.assertEqual(key,stamp)
  self.assertEqual(reads.count(self.source),1)
 def test_inplace_change_restored_mtime_and_atomic_replacement_invalidate(self):
  old=self.source.stat();stamp,_=m.source_material(self.source,False)
  data=self.source.read_bytes();self.source.write_bytes(data[:-1]+bytes([data[-1]^1]));os.utime(self.source,ns=(old.st_atime_ns,old.st_mtime_ns))
  changed,_=m.source_material(self.source,False);self.assertNotEqual(stamp,changed)
  replacement=self.root/'replacement';replacement.write_bytes(data);os.utime(replacement,ns=(old.st_atime_ns,old.st_mtime_ns));replacement.replace(self.source)
  restored,bytes_=m.source_material(self.source,False);self.assertEqual(stamp,restored);self.assertIsNotNone(bytes_)
 def test_deleted_source_is_not_served_from_cache(self):
  m.source_material(self.source,False);self.source.unlink()
  with self.assertRaises(FileNotFoundError):m.source_material(self.source,False)
 def test_render_is_pixel_identical_after_field_and_disk_cache_eviction(self):
  job={'source':str(self.source),'appearance':'tinted','dark':True,'palette':{'container':'#25252b','ink':'#ededf4'},'strength':.8}
  first=m.render(job);before=Path(first['path']).read_bytes();Path(first['path']).unlink()
  m.prepared.clear()
  for path in m.CACHE.glob('*.npz'):path.unlink()
  second=m.render(job);self.assertEqual(first['path'],second['path']);self.assertEqual(before,Path(second['path']).read_bytes())
 def test_cached_png_skips_material_planes(self):
  job={'source':str(self.source),'appearance':'tinted','palette':{},'strength':.8}
  first=m.render(job)
  m.prepared.clear()
  with patch.object(m,'prepare',side_effect=AssertionError('unnecessary image decode')):
   cached=m.render(job)
  self.assertTrue(cached['cached'])
  self.assertEqual(first['path'],cached['path'])
 def test_metadata_cache_is_bounded_and_matte_is_separate(self):
  one,_=m.source_material(self.source,False);two,_=m.source_material(self.source,True);self.assertNotEqual(one,two)
  for i in range(135):
   p=self.root/(str(i)+'.png');p.write_bytes(b'x');m.source_material(p,False)
  self.assertEqual(len(m.source_stamps),128)
if __name__=='__main__':unittest.main()
