import asyncio,tempfile,unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shell/src/rosa'))
from avatar_cache import AvatarCache,normalize_image
import base64
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
URL='https://cdn.discordapp.com/avatars/10/hash.png?size=256'
class CacheTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):self.directory=tempfile.TemporaryDirectory();self.caches=[]
 async def asyncTearDown(self):
  tasks=[task for c in self.caches for task in c.tasks.values()]
  for task in tasks:task.cancel()
  await asyncio.gather(*tasks,return_exceptions=True)
  self.directory.cleanup()
 def cache(self,fetch):
  c=AvatarCache(lambda:None,self.directory.name,fetch);self.caches.append(c);return c
 async def loaded(self,c):await asyncio.gather(*list(c.tasks.values()))
 async def test_persisted_image_needs_no_network_after_restart(self):
  c=self.cache(lambda url:PNG);self.assertEqual(c.image(URL),'');await self.loaded(c)
  def offline(url):self.fail('Cached image attempted a download')
  restarted=self.cache(offline);self.assertTrue(restarted.image(URL).startswith('file:'));self.assertFalse(restarted.tasks)
 async def test_new_hash_retains_previous_photo_while_offline(self):
  c=self.cache(lambda url:PNG);c.image(URL);await self.loaded(c)
  def offline(url):raise ConnectionError('offline')
  c.fetch=offline
  photo=c.image(URL.replace('/hash.png','/newhash.png'))
  self.assertTrue(photo.endswith('.last.png'));self.assertTrue(c.paths(URL)[1].exists())
 async def test_only_discord_images_are_downloaded(self):
  c=self.cache(lambda url:self.fail('Invalid URL reached downloader'))
  self.assertEqual(c.image('http://127.0.0.1/private'),'');self.assertEqual(c.image('https://evil.invalid/a.png'),'');self.assertFalse(c.tasks)
 async def test_truncated_photo_recovered_at_startup(self):
  c=self.cache(lambda url:PNG)
  path,last=c.paths(URL)
  path.write_bytes(PNG[:-7]);last.write_bytes(PNG)
  self.assertEqual(c.image(URL),last.as_uri())
  await self.loaded(c)
  self.assertEqual(c.image(URL),path.as_uri())
  self.assertEqual(path.read_bytes(),PNG)
 async def test_default_avatars_do_not_share_fallback(self):
  c=self.cache(lambda url:PNG)
  url='https://cdn.discordapp.com/embed/avatars/1.png'
  c.image(url);await self.loaded(c)
  self.assertEqual(c.image(url.replace('1.png','2.png')),'')
 async def test_active_photo_survives_full_cache(self):
  c=self.cache(lambda url:PNG)
  path,_=c.paths(URL);path.write_bytes(PNG);c.image(URL)
  for i in range(260):(c.root/f'{i}.png').write_bytes(PNG)
  c.prune()
  self.assertTrue(path.exists())
  self.assertEqual(len(list(c.root.glob('*.png'))),256)
class NormalizationTests(unittest.TestCase):
 def test_all_discord_renditions_share_canonical_cache_key(self):
  for ext in ['webp','gif','png','jpeg']:
   self.assertEqual(normalize_image('https://cdn.discordapp.com/avatars/10/hash.'+ext+'?size=256'),URL)
 def test_existing_clients_request_full_resolution_without_a_client_restart(self):
  self.assertEqual(normalize_image('https://cdn.discordapp.com/avatars/10/hash.png?size=128'),URL)
 def test_guild_avatar(self):
  url='https://cdn.discordapp.com/guilds/123/users/456/avatars/a_photo'
  self.assertEqual(normalize_image(url+'.webp?size=64'),url+'.png?size=256')
  self.assertEqual(normalize_image(url.replace('456','..')+'.png'),'')
 def test_default_avatar_is_supported(self):
  self.assertEqual(normalize_image('https://cdn.discordapp.com/embed/avatars/2.png'),'https://cdn.discordapp.com/embed/avatars/2.png?size=256')
 def test_credentials_ports_and_redirect_hosts_rejected(self):
  for url in ['https://cdn.discordapp.com.evil/avatars/10/hash.png','https://x@cdn.discordapp.com/avatars/10/hash.png','https://cdn.discordapp.com:443/avatars/10/hash.png']:
   self.assertEqual(normalize_image(url),'')
if __name__=='__main__':unittest.main()
