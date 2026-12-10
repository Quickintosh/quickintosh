"""YouTube artwork: bounded anonymous fetches, exact owner history and priority."""
from pathlib import Path
from contextlib import closing
from unittest.mock import patch, MagicMock
import importlib.util
import io
import json
import sqlite3
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'modules/quickintosh/island-shelf'))
import youtube_thumbnail as youtube


def png(width=640,height=360):
    data=io.BytesIO();Image.new('RGB',(width,height),'#458ac3').save(data,format='PNG');return data.getvalue()


from PIL import Image


class Thumbnail(unittest.TestCase):
    def test_url_allowlist_and_video_id(self):
        for url in ['https://www.youtube.com/watch?v=dQw4w9WgXcQ&token=private',
                    'https://youtu.be/dQw4w9WgXcQ?t=45','https://music.youtube.com/watch?v=dQw4w9WgXcQ',
                    'https://m.youtube.com/shorts/dQw4w9WgXcQ','https://youtube.com/live/dQw4w9WgXcQ']:
            self.assertEqual(youtube.video_id(url),'dQw4w9WgXcQ')
        for url in ['https://youtube.com.evil/watch?v=dQw4w9WgXcQ','https://youtube.com@evil/watch?v=dQw4w9WgXcQ',
                    'https://u:p@youtube.com/watch?v=dQw4w9WgXcQ','https://youtube.com:444/watch?v=dQw4w9WgXcQ',
                    'file:///etc/passwd','https://youtube.com/watch?v=x','https://youtube.com/watch?v=dQw4w9WgXcQ&v=abcdefghijk',
                    'https://youtu.be/abcdefghijk/more','https://youtube.com/results?search_query=music']:
            self.assertEqual(youtube.video_id(url),'')

    def test_unique_exact_title_across_profiles_readonly(self):
        with tempfile.TemporaryDirectory() as tmp:
            profiles=[]
            for i in range(2):
                profile=Path(tmp)/str(i);profile.mkdir();profiles.append(profile)
                with closing(sqlite3.connect(profile/'History')) as db,db:
                    db.execute('CREATE TABLE urls(url,title)')
                    db.execute('INSERT INTO urls VALUES(?,?)',('https://youtube.com/watch?v=dQw4w9WgXcQ','Test Song - YouTube'))
            before=[(p/'History').read_bytes() for p in profiles]
            self.assertEqual(youtube.unique_title_video(profiles,'Test Song'),'dQw4w9WgXcQ')
            self.assertEqual(youtube.unique_title_video(profiles,'Test'),'')
            self.assertEqual(before,[(p/'History').read_bytes() for p in profiles])
            with closing(sqlite3.connect(profiles[1]/'History')) as db,db:
                db.execute('INSERT INTO urls VALUES(?,?)',('https://youtube.com/watch?v=abcdefghijk','Test Song'))
            self.assertEqual(youtube.unique_title_video(profiles,'Test Song'),'')
            self.assertFalse(any(p.name.endswith(('-wal','-shm')) for p in Path(tmp).rglob('*')))

    def test_gecko_exact_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile=Path(tmp)
            with closing(sqlite3.connect(profile/'places.sqlite')) as db,db:
                db.execute('CREATE TABLE moz_places(url,title)')
                db.execute('INSERT INTO moz_places VALUES(?,?)',('https://youtu.be/dQw4w9WgXcQ','Song title'))
            self.assertEqual(youtube.unique_title_video([profile],'Song title'),'dQw4w9WgXcQ')

    def test_direct_url_skips_profiles_and_non_youtube_url_blocks_history(self):
        with patch.object(youtube,'owner_profiles',side_effect=AssertionError('must not read history')),patch.object(youtube,'cached_thumbnail',return_value='file:///thumb.png') as cached:
            self.assertEqual(youtube.resolve('bus','title','https://youtube.com/watch?v=dQw4w9WgXcQ'),'file:///thumb.png')
            self.assertEqual(youtube.resolve('bus','title','https://other.example/song'),'')
            self.assertEqual(cached.call_count,1)

    def test_public_fixed_endpoints_and_no_cookies_auth_or_proxy(self):
        opener=MagicMock();response=MagicMock();response.__enter__.return_value=response
        response.geturl.side_effect=['https://i.ytimg.com/vi/dQw4w9WgXcQ/maxresdefault.jpg','https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg']
        response.read.side_effect=[png(120,90),png()];opener.open.return_value=response
        with patch.object(youtube,'build_opener',return_value=opener):
            self.assertTrue(youtube.download('dQw4w9WgXcQ'))
        self.assertEqual(opener.open.call_count,2)
        for call in opener.open.call_args_list:
            request=call.args[0]
            self.assertTrue(request.full_url.startswith('https://i.ytimg.com/vi/dQw4w9WgXcQ/'))
            self.assertFalse({'cookie','authorization'} & {key.lower() for key in request.headers})
            self.assertLessEqual(call.kwargs['timeout'],1.8)
        self.assertIsNone(youtube.NoRedirect().redirect_request(None,None,302,'',{},'https://evil.example'))

    def test_png_cache_private_bounded_and_not_cropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache=Path(tmp)/'thumbs';data=png();calls=[]
            def fetch(ident):calls.append(ident);return data
            first=youtube.cached_thumbnail('dQw4w9WgXcQ',cache,fetch)
            self.assertEqual(youtube.cached_thumbnail('dQw4w9WgXcQ',cache,fetch),first)
            self.assertEqual(calls,['dQw4w9WgXcQ'])
            self.assertEqual(Path(first.removeprefix('file://')).stat().st_mode&0o777,0o600)
            with Image.open(first.removeprefix('file://')) as image:self.assertEqual(image.size,(640,360))
            self.assertEqual(youtube.cached_thumbnail('invalid',cache,fetch),'')
            self.assertEqual(youtube.cached_thumbnail('abcdefghijk',cache,lambda _:b'x'*(youtube.MAX_BYTES+1)),'')
            self.assertEqual(youtube.cached_thumbnail('abcdefghijk',cache,lambda _:png(120,90)),'')
            for i in range(50):youtube.cached_thumbnail(f'{i:011d}',cache,fetch)
            self.assertLessEqual(len(list(cache.glob('*.png'))),48)
            self.assertFalse(list(cache.glob('*.tmp')))


if __name__=='__main__':unittest.main()
