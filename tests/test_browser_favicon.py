"""Browser favicon compatibility, ownership, ambiguity and PNG conversion."""
from contextlib import closing
from unittest.mock import patch
import io,sqlite3,sys,tempfile,unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).parents[1]/'modules/quickintosh/island-shelf'))
from browser_favicon import lookup,profiles,save_png,origin,remote_icon,fetch_origin_icon

def png():
 out=io.BytesIO();Image.new('RGBA',(64,64),(40,100,180,255)).save(out,format='PNG');return out.getvalue()

def chromium(root):
 root.mkdir(parents=True);blob=png()
 with closing(sqlite3.connect(root/'History')) as c, c:
  c.execute('CREATE TABLE urls(url,title,last_visit_time)');c.execute('INSERT INTO urls VALUES(?,?,?)',('https://music.example/listen','A song',1))
 with closing(sqlite3.connect(root/'Favicons')) as c, c:
  c.executescript('CREATE TABLE icon_mapping(page_url,icon_id);CREATE TABLE favicon_bitmaps(icon_id,image_data,width,height)')
  c.execute('INSERT INTO icon_mapping VALUES(?,1)',('https://music.example/listen',));c.execute('INSERT INTO favicon_bitmaps VALUES(1,?,64,64)',(blob,))
 return blob

class Favicons(unittest.TestCase):
 def test_chromium_derivative_owner_title_and_url_with_exclusive_browser_lock(self):
  with tempfile.TemporaryDirectory() as tmp:
   home=Path(tmp);profile=home/'.config/ardia/Default';blob=chromium(profile)
   for browser in ['Ardia','Chromium','Brave','Chrome','Vivaldi','Edge','Opera','Any derivative']:
    self.assertEqual(profiles(home,['--user-data-dir='+str(profile.parent)],browser,'','',str(home/'.config')),[profile])
   lock=sqlite3.connect(profile/'Favicons');lock.execute('PRAGMA locking_mode=EXCLUSIVE');lock.execute('BEGIN EXCLUSIVE')
   try:self.assertEqual(lookup(profile,'A song',''),blob)
   finally:lock.rollback();lock.close()
   self.assertEqual(lookup(profile,'Unrelated','https://music.example/another'),blob)
   self.assertEqual(lookup(profile,'Unknown',''),b'')
   with closing(sqlite3.connect(profile/'History')) as c, c:c.execute('INSERT INTO urls VALUES(?,?,?)',('https://other.example/song','A song',2))
   self.assertEqual(lookup(profile,'A song',''),b'')
 def test_gecko_derivatives_and_profile_selection(self):
  with tempfile.TemporaryDirectory() as tmp:
   home=Path(tmp);p=home/'.mozilla/firefox/custom';p.mkdir(parents=True);blob=png()
   (p.parent/'profiles.ini').write_text('[Profile0]\nPath=custom\nIsRelative=1\n')
   with closing(sqlite3.connect(p/'places.sqlite')) as c, c:
    c.execute('CREATE TABLE moz_places(url,title,last_visit_date)');c.execute('INSERT INTO moz_places VALUES(?,?,?)',('https://music.example/watch','A song',1))
   with closing(sqlite3.connect(p/'favicons.sqlite')) as c, c:
    c.executescript('CREATE TABLE moz_pages_w_icons(id,page_url);CREATE TABLE moz_icons_to_pages(page_id,icon_id);CREATE TABLE moz_icons(id,data,width)')
    c.execute('INSERT INTO moz_pages_w_icons VALUES(1,?)',('https://music.example/watch',));c.execute('INSERT INTO moz_icons_to_pages VALUES(1,1)');c.execute('INSERT INTO moz_icons VALUES(1,?,64)',(blob,))
   self.assertIn(p,profiles(home,[],'Firefox','firefox','firefox',str(home/'.config')))
   for name in ['Firefox','Zen','Floorp','LibreWolf']:
    self.assertEqual(profiles(home,['-profile',str(p)],name,'',''),[p])
   self.assertEqual(lookup(p,'A song',''),blob);self.assertEqual(lookup(p,'','https://music.example/watch'),blob)
 def test_generic_browser_url_fallback_is_cached_without_page_path_or_query(self):
  with tempfile.TemporaryDirectory() as tmp,patch('browser_favicon.fetch_origin_icon',return_value=png()) as fetch:
   cache=Path(tmp);first=remote_icon('https://music.example/watch?private=token',cache)
   self.assertTrue(first);self.assertEqual(remote_icon('https://music.example/other',cache),first);self.assertEqual(fetch.call_count,1)
   self.assertNotIn('private',next(cache.glob('*.json')).read_text())
 def test_remote_prefers_large_manifest_icon_without_cross_origin_requests(self):
  from unittest.mock import MagicMock
  large=io.BytesIO();Image.new('RGBA',(192,192),(7,8,9,255)).save(large,format='PNG')
  payload={'https://music.example/':b'<link rel="manifest" href="/site.webmanifest"><link rel="icon" sizes="16x16" href="/favicon.ico"><link rel="apple-touch-icon" href="https://foreign.example/icon.png">','https://music.example/site.webmanifest':b'{"icons":[{"src":"/icon-192.png","sizes":"192x192"}]}','https://music.example/icon-192.png':large.getvalue(),'https://music.example/favicon.ico':png()}
  requests=[]
  class Response:
   def __init__(self,data):self.data=data
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def read(self,n):return self.data[:n]
  opener=MagicMock()
  def read(request,timeout):
   requests.append(request.full_url);return Response(payload.get(request.full_url,b''))
  opener.open.side_effect=read
  with patch('urllib.request.build_opener',return_value=opener):data=fetch_origin_icon('https://music.example/watch?private=secret')
  self.assertEqual(data,large.getvalue());self.assertFalse(any('foreign' in u or 'secret' in u for u in requests))
 def test_larger_site_asset_wins_over_small_exact_page_icon(self):
  with tempfile.TemporaryDirectory() as tmp:
   profile=Path(tmp)/'Default';chromium(profile)
   out=io.BytesIO();Image.new('RGBA',(180,180),(1,2,3,255)).save(out,format='PNG');large=out.getvalue()
   with closing(sqlite3.connect(profile/'Favicons')) as c,c:
    c.execute('INSERT INTO icon_mapping VALUES(?,2)',('https://music.example/another',));c.execute('INSERT INTO favicon_bitmaps VALUES(2,?,180,180)',(large,))
   self.assertEqual(lookup(profile,'','https://music.example/listen'),large)
 def test_nonsquare_icon_is_contained_with_antialiased_scaling(self):
  with tempfile.TemporaryDirectory() as tmp:
   out=io.BytesIO();Image.new('RGBA',(64,32),(255,255,255,255)).save(out,format='PNG')
   url=save_png(out.getvalue(),Path(tmp));image=Image.open(Path(url.removeprefix('file://')))
   self.assertEqual(image.size,(256,256));self.assertEqual(image.getbbox(),(16,72,240,184));image.close()
 def test_png_cache_is_private_and_never_draws_substitute_icons(self):
  with tempfile.TemporaryDirectory() as tmp:
   cache=Path(tmp)/'icons';blob=png();url=save_png(blob,cache)
   self.assertTrue(url.endswith('.png'));self.assertEqual(save_png(blob,cache),url)
   self.assertEqual(next(cache.glob('*.png')).stat().st_mode&0o777,0o600)
   self.assertEqual(save_png(b'not an image',cache),'')
   self.assertEqual(origin('https://user:password@example.com/private'),'')
   self.assertEqual(origin('file:///etc/passwd'),'');self.assertEqual(origin('https://example.com/watch?token=private'),'https://example.com')
if __name__=='__main__':unittest.main()
