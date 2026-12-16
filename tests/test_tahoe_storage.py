"""Exercise real allocated blocks and Trash with an isolated XDG home."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/settings'))
import storage


class Storage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root/'home'
        self.home.mkdir()
        for ctx in [patch.object(storage,'HOME',self.home),patch.object(storage,'CACHE',self.root/'private'),
                    patch.dict(os.environ,dict(HOME=str(self.home),XDG_DATA_HOME=str(self.home/'.local/share'),
                              XDG_CACHE_HOME=str(self.home/'.cache'),GIO_USE_VFS='local'))]:
            ctx.start()
            self.addCleanup(ctx.stop)
        os.chmod(self.home,0o700)

    def test_allocations_cache_boundaries_and_change(self):
        db = storage.database(self.home)
        file = self.home/'data'
        file.write_bytes(b'x'*10000)
        (self.home/'alias').hardlink_to(file)
        (self.home/'redirect').symlink_to(file)
        sparse = self.home/'sparse'
        with sparse.open('wb') as stream:
            stream.truncate(1024**3)
        mount = self.home/'other'
        mount.mkdir()
        (mount/'external').write_bytes(b'x'*80000)
        cloud = self.home/'Cloud'
        cloud.mkdir()
        (cloud/'remote').write_bytes(b'x'*80000)
        def scan():
            return storage.scan(self.home,db,{str(mount)},lambda **_:None)
        result = scan()
        self.assertEqual(result['allocated'],sum(p.stat().st_blocks*512 for p in (self.home,file,sparse)))
        self.assertEqual(result['skipped'],1)
        self.assertEqual(len(storage.files(db,{})),2)
        self.assertTrue(storage.files(db,{'search':'sparse'})[0]['path'].endswith('sparse'))
        sparse.write_bytes(b'x'*8192)
        self.assertGreater(scan()['allocated'],result['allocated'])
        sparse.unlink()
        scan()
        self.assertEqual(len(storage.files(db,{})),1)
        with self.assertRaises(InterruptedError):
            storage.scan(self.home,db,{},lambda **_:(_ for _ in ()).throw(InterruptedError()))
        self.assertEqual(len(storage.files(db,{})),1)
        db.close()

    def test_capacity(self):
        info=storage.capacity('/')
        self.assertEqual(info['total'],info['used']+info['reserved']+info['free'])
        self.assertEqual(info['total'],shutil.disk_usage('/').total)

    def test_review_revalidation_and_trash(self):
        file=self.home/'note.txt'
        file.write_text('original')
        review=storage.Review()
        old=storage.review_file(review,file)
        file.write_text('changed')
        with self.assertRaises(ValueError):
            storage.review_file(review,file,old['token'])
        self.assertTrue(file.exists())
        ticket=storage.review_file(review,file)
        storage.review_file(review,file,ticket['token'])
        self.assertFalse(file.exists())
        self.assertEqual((self.home/'.local/share/Trash/files/note.txt').read_text(),'changed')

    def test_clean_and_protection(self):
        cache=self.home/'.cache'
        cache.mkdir()
        (cache/'generated').write_text('test')
        (cache/'quickintosh').mkdir()
        keep=cache/'quickintosh/pending'
        keep.write_text('test')
        with self.assertRaises(ValueError):
            storage.safe_file(keep)
        result=storage.management('cleanup',{})
        row,=result['items']
        self.assertEqual(row['path'],str(cache/'generated'))
        with self.assertRaises(ValueError):
            storage.management('clean',dict(token=result['token'],path=row['path']))
        storage.management('clean',dict(token=result['token'],path=row['path'],confirmed=True))
        self.assertFalse((cache/'generated').exists())
        self.assertTrue(keep.exists())


if __name__=='__main__':
    unittest.main()
