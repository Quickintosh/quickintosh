"""Quick Look opens any file in a separate process: bounded, one at a time, gone when it hangs.

The formats are written here by hand or with Pillow, so that the hostile ones are small.
"""
from pathlib import Path
import heapq
import io
import itertools
import json
import os
import queue
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
import zipfile
import zlib
from unittest.mock import patch

QUICKLOOK = Path(__file__).resolve().parents[1] / 'shell/src/quicklook'
sys.path.insert(0, str(QUICKLOOK))
import preview_job
import preview_lane
import readers
from preview_job import Job, Superseded, Unavailable


def alive(marker):
    """Processes whose command line contains `marker`."""
    found = []
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit() and int(entry.name) != os.getpid():
            try:
                if marker.encode() in (entry / 'cmdline').read_bytes() and 'Z' not in (entry / 'stat').read_text().rsplit(')')[1].split()[0]:
                    found.append(int(entry.name))
            except OSError:
                pass
    return found


class Loop:
    """As much of a main loop as the lane needs."""

    def __init__(self):
        self.calls, self.timers, self.count = queue.Queue(), [], itertools.count()

    def soon(self, function, *arguments):
        self.calls.put((function, arguments))

    def later(self, milliseconds, function):
        timer = [time.monotonic() + milliseconds / 1000, next(self.count), function]
        heapq.heappush(self.timers, timer)
        return timer

    def forget(self, timer):
        timer[2] = None

    def until(self, done, seconds=15):
        end = time.monotonic() + seconds
        while not done():
            if time.monotonic() > end:
                raise AssertionError('Nothing happened')
            while self.timers and (self.timers[0][2] is None or self.timers[0][0] <= time.monotonic()):
                function = heapq.heappop(self.timers)[2]
                if function:
                    function()
            try:
                function, arguments = self.calls.get(timeout=.01)
                function(*arguments)
            except queue.Empty:
                pass


class LaneTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.loop, self.answers = Loop(), []
        self.home = patch.dict(os.environ, HOME=folder.name)
        self.home.start()
        self.addCleanup(self.home.stop)
        self.lane = self.make()

    def make(self, script=None):
        command = [sys.executable, '-c', script, str(self.root)] if script else None
        lane = preview_lane.Lane(lambda request, kind, value: self.answers.append((request['id'], kind, value)),
                                 self.loop.later, self.loop.forget, self.loop.soon, command)
        self.addCleanup(lane.stop)
        return lane

    def ended(self, number):
        return lambda: any(i == number and kind in ('done', 'failed') for i, kind, _ in self.answers)

    def text(self, name, content):
        path = self.root / name
        path.write_text(content)
        return str(path)

    def program(self, name, body):
        folder = self.root / 'bin'
        folder.mkdir(exist_ok=True)
        (folder / name).write_text('#!/bin/sh\n' + body)
        (folder / name).chmod(0o755)
        change = patch.dict(os.environ, PATH=f"{folder}:{os.environ['PATH']}")
        change.start()
        self.addCleanup(change.stop)

    def test_name_and_size_come_before_the_content(self):
        self.lane.submit(dict(id=1, action='inspect', path=self.text('a.txt', 'hello')))
        self.loop.until(self.ended(1))
        data = [value for _, kind, value in self.answers if kind == 'data']
        self.assertEqual((data[0]['name'], data[0]['size'], 'kind' in data[0]), ('a.txt', 5, False))
        self.assertEqual((data[-1]['kind'], data[-1]['text'], data[-1]['complete']), ('text', 'hello', True))

    def test_a_newer_file_ends_the_program_of_the_older_one(self):
        self.program('pdfinfo', f'echo run >> {self.root}/runs\nexec sleep 987\n')
        (self.root / 'slow.pdf').write_bytes(b'%PDF-1.4\n')
        self.lane.submit(dict(id=1, action='inspect', path=str(self.root / 'slow.pdf')))
        self.loop.until((self.root / 'runs').exists)
        process, began = self.lane.process, time.monotonic()
        self.lane.submit(dict(id=2, action='inspect', path=self.text('a.txt', 'hello')))
        self.loop.until(self.ended(2))
        self.assertLess(time.monotonic() - began, 1)
        self.assertIs(self.lane.process, process)  # It stopped by itself and stays for the next file.
        self.assertFalse(any(i == 1 and kind != 'data' for i, kind, _ in self.answers))
        self.assertEqual(alive('sleep\x00987'), [])

    def test_only_the_last_of_a_row_is_opened(self):
        paths = [self.text(f'{i}.txt', str(i)) for i in range(60)]
        for i, path in enumerate(paths):
            self.lane.submit(dict(id=i, action='inspect', path=path))
        self.loop.until(self.ended(59))
        self.assertEqual({i for i, *_ in self.answers}, {59})

    def test_one_that_hangs_is_replaced(self):
        hang = '''import json,sys
from pathlib import Path
print(json.dumps(dict(type='ready')),flush=True)
for line in sys.stdin:
 r=json.loads(line);print(json.dumps(dict(type='started',serial=r['serial'])),flush=True)
 while r['id']==1:pass
 print(json.dumps(dict(type='data',serial=r['serial'],data=1)),flush=True);print(json.dumps(dict(type='done',serial=r['serial'])),flush=True)
'''
        lane = self.make(hang)
        lane.submit(dict(id=1))
        self.loop.until(lambda: lane.busy)
        first, began = lane.process, time.monotonic()
        lane.submit(dict(id=2))
        self.loop.until(self.ended(2))
        self.assertLess(time.monotonic() - began, 3)
        self.assertEqual(first.wait(2), -9)
        self.assertEqual([(i, kind) for i, kind, _ in self.answers], [(2, 'data'), (2, 'done')])

    def test_one_that_never_ends_or_dies_is_reported(self):
        never = "import json,sys,time\nprint(json.dumps(dict(type='ready')),flush=True)\nr=json.loads(sys.stdin.readline());print(json.dumps(dict(type='started',serial=r['serial'])),flush=True);%s"
        with patch.object(preview_lane, 'LONGEST', 300):
            for number, (end, message) in enumerate({'time.sleep(99)': 'This file takes too long to preview.', '1/0': 'This file cannot be previewed.'}.items()):
                lane = self.make(never % end)
                lane.submit(dict(id=number))
                self.loop.until(self.ended(number))
                self.assertEqual(self.answers[-1], (number, 'failed', message))
                self.assertIsNone(lane.process)

    def test_no_process_to_be_had_is_reported(self):
        self.lane.command = [str(self.root / 'missing')]
        self.lane.submit(dict(id=0))
        self.assertEqual(self.answers, [(0, 'failed', 'This file cannot be previewed: No such file or directory.')])
        self.assertIsNone(self.lane.process)

    def test_nothing_is_left_behind(self):
        with patch.object(preview_lane, 'IDLE', 200):
            self.lane.submit(dict(id=1, action='inspect', path=self.text('a.txt', 'hello')))
            self.loop.until(self.ended(1))
            process = self.lane.process
            self.lane.rest()
            self.loop.until(lambda: self.lane.process is None)
            self.assertEqual(process.wait(5), -9)
        # A program that is still running ends together with the process, even when that was killed.
        self.program('pdfinfo', f'echo run >> {self.root}/runs\nexec sleep 986\n')
        (self.root / 'slow.pdf').write_bytes(b'%PDF-1.4\n')
        self.lane.submit(dict(id=2, action='inspect', path=str(self.root / 'slow.pdf')))
        self.loop.until((self.root / 'runs').exists)
        self.lane.process.kill()
        self.loop.until(self.ended(2))
        end = time.monotonic() + 5
        while alive('sleep\x00986') and time.monotonic() < end:
            time.sleep(.02)
        self.assertEqual(alive('sleep\x00986'), [])

    def test_many_files_keep_no_descriptors_or_threads(self):
        import threading
        paths = [self.text(f'{i}.txt', str(i)) for i in range(3)]

        def show(number):
            self.lane.submit(dict(id=number, action='inspect', path=paths[number % 3]))
            self.loop.until(self.ended(number))

        show(0)
        process = self.lane.process.pid
        before = len(os.listdir('/proc/self/fd')), len(os.listdir(f'/proc/{process}/fd')), threading.active_count()
        for number in range(1, 150):
            show(number)
        after = len(os.listdir('/proc/self/fd')), len(os.listdir(f'/proc/{process}/fd')), threading.active_count()
        self.assertTrue(all(now <= then for now, then in zip(after, before)), (before, after))


class CacheTests(unittest.TestCase):
    def test_least_used_goes_first_and_an_unfinished_file_never_appears(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for i in range(10):
                (root / f'{i}.png').write_bytes(bytes(1000))
                os.utime(root / f'{i}.png', (1000 + i, 1000 + i))
            os.utime(root / '0.png')  # shown again just now
            self.assertEqual(preview_job.trim_cache(root, 5000), 4000)
            self.assertEqual(sorted(p.name for p in root.iterdir()), ['0.png', '7.png', '8.png', '9.png'])
            with self.assertRaises(Superseded), preview_job.Kept(root / 'new.png') as path:
                path.write_bytes(b'half')
                raise Superseded
            self.assertEqual(len(list(root.iterdir())), 4)


class ReaderTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        change = patch.object(preview_job, 'CACHE', self.root / 'cache')
        change.start()
        self.addCleanup(change.stop)

    def show(self, name, content=None, page=1, view=(1000, 700), **limits):
        path = self.root / name
        if content is not None:
            path.write_bytes(content if isinstance(content, bytes) else content.encode())
        self.sent = []
        self.after = readers.inspect(path, page, Job(lambda **data: self.sent.append(data), limits, view))
        return self.sent[-1]

    def packed(self, name, files):
        with zipfile.ZipFile(self.root / name, 'w', zipfile.ZIP_DEFLATED) as archive:
            for member, content in files.items():
                archive.writestr(member, content)
        return self.show(name)

    # Text

    def test_text_arrives_in_pieces_that_make_up_the_file(self):
        for name, content in {'lines.log': 'Zeile mit Ümläuten\n' * 9000, 'none.txt': 'é' * 90000, 'short.md': '# x\n', 'empty.txt': ''}.items():
            with self.subTest(name):
                shown = self.show(name, content)
                text, pieces = shown['text'], 1
                while shown['next'] >= 0:
                    self.assertLessEqual(len(shown['text']), 65536)
                    shown = readers.more(self.root / name, shown['next'], Job(), shown['left'])
                    text, pieces = text + shown['text'], pieces + 1
                self.assertEqual(text, content)
        self.show('lines.log')
        self.assertTrue(self.sent[-1]['text'].endswith('\n'))

    def test_a_text_without_end_ends(self):
        with (self.root / 'big.txt').open('wb') as file:
            file.write(b'line\n' * 100_000)
            file.truncate(1 << 40)
        began = time.monotonic()
        self.assertEqual(self.show('big.txt', text=300_000)['kind'], 'text')
        shown = self.sent[-1]
        while shown['next'] >= 0:
            shown = readers.more(self.root / 'big.txt', shown['next'], Job(limits=dict(text=300_000)), shown['left'])
        self.assertTrue(shown['text'].endswith('truncated.'))
        self.assertLess(time.monotonic() - began, 2)

    def test_binary_shows_bytes(self):
        shown = self.show('x.bin', b'\x7fELF' + bytes(range(256)) * 99)
        self.assertEqual((shown['kind'], shown['text'][:22]), ('binary', '00000000  7f 45 4c 46 0'[:22]))

    # Documents

    def test_office_documents(self):
        w = 'xmlns:w="http://x"'
        shown = self.packed('a.docx', {'word/document.xml': f'<w:document {w}><w:body><w:p><w:r><w:t>One</w:t></w:r><w:r><w:t> line</w:t></w:r></w:p>'
                                       '<w:p><w:r><w:tab/><w:t>Two</w:t><w:instrText>PAGE</w:instrText></w:r></w:p></w:body></w:document>'})
        self.assertEqual((shown['kind'], shown['text']), ('text', 'One line\n\tTwo\n'))
        shown = self.packed('a.pptx', {f'ppt/slides/slide{i}.xml': f'<a><p><t>Slide {i}</t></p></a>' for i in (1, 2, 10)})
        self.assertEqual(shown['text'].split('\n\n')[:3], ['Slide 1', 'Slide 2', 'Slide 10'])
        shown = self.packed('a.xlsx', {'xl/sharedStrings.xml': '<sst><si><t>Name</t></si><si><r><t>To</t></r><r><t>tal</t></r></si></sst>',
                                       'xl/worksheets/sheet1.xml': '<w><sheetData><row><c r="A1" t="s"><v>0</v></c><c r="C1"><f>SUM(1)</f><v>7.5</v></c></row>'
                                       '<row><c r="A2" t="s"><v>1</v></c><c r="B2" t="inlineStr"><is><t>in</t></is></c></row></sheetData></w>'})
        self.assertEqual(shown['text'].strip('\n'), 'Name\t\t7.5\nTotal\tin')
        rows = ''.join(f'<row><c r="A{i}"><v>{i}</v></c></row>' for i in range(60000))
        shown = self.packed('long.xlsx', {'xl/worksheets/sheet1.xml': f'<w><sheetData>{rows}</sheetData></w>'})
        self.assertEqual([part.get('provisional', False) for part in self.sent], [False, True, False])  # name, beginning, all
        self.assertEqual(self.sent[1]['text'], shown['text'])
        self.assertGreater(shown['next'], 0)
        shown = self.packed('a.odt', {'content.xml': '<d xmlns:t="t"><t:h>Title</t:h><t:p>Text<t:s/>more</t:p></d>'})
        self.assertEqual(shown['text'], 'Title\nText more\n')
        shown = self.packed('a.epub', {'c/b.opf': '<package><manifest><item id="z" href="z.xhtml"/><item id="a" href="a.xhtml"/></manifest>'
                                       '<spine><itemref idref="z"/><itemref idref="a"/></spine></package>',
                                       'c/a.xhtml': '<html><body><p>Second</p></body></html>',
                                       'c/z.xhtml': '<html><head><title>no</title><style>p{}</style></head><body><h1>First</h1><p>and   more</p></body></html>'})
        self.assertEqual(shown['text'].split(), ['First', 'and', 'more', 'Second'])
        shown = self.show('a.rtf', rb"{\rtf1\ansi\ansicpg1252{\fonttbl{\f0 Arial;}}{\*\generator x;}Caf\'e9 \b bold\b0\par\u8364?5\line end}")
        self.assertEqual(shown['text'], 'Café bold\n€5\nend')

    def test_hostile_documents(self):
        entities = '<!DOCTYPE d [<!ENTITY a "' + 'x' * 1000 + '">' + ''.join(f'<!ENTITY {b} "{f"&{a};" * 50}">' for a, b in zip('abcdef', 'bcdefg')) + ']>'
        began = time.monotonic()
        with zipfile.ZipFile(self.root / 'bomb.docx', 'w', zipfile.ZIP_DEFLATED) as archive, archive.open('word/document.xml', 'w', force_zip64=True) as out:
            out.write(b'<d><p><t>start ')
            for _ in range(300):
                out.write(b'y' * (1 << 20))
        shown = self.show('bomb.docx')
        self.assertTrue(shown['text'].startswith('start y'))
        self.assertLess(sum(p.stat().st_size for p in (self.root / 'cache').iterdir()), 3 << 20)
        self.packed('entities.docx', {'word/document.xml': entities + '<d><p>&g;</p></d>'})
        self.assertLess(time.monotonic() - began, 6)
        self.assertEqual(self.show('broken.docx', b'PK\3\4 nothing')['message'], 'This document is damaged.')

    @unittest.skipUnless(shutil.which('pdftoppm'), 'poppler is not installed')
    def test_pdf_page(self):
        pages = 3
        parts = [b'<</Type/Catalog/Pages 2 0 R>>', b'<</Type/Pages/Count %d/Kids[%s]>>' % (pages, b' '.join(b'%d 0 R' % (3 + i) for i in range(pages)))]
        parts += [b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 300]>>'] * pages
        data, offsets = b'%PDF-1.4\n', []
        for number, part in enumerate(parts, 1):
            offsets.append(len(data))
            data += b'%d 0 obj%s endobj\n' % (number, part)
        table = len(data)
        data += b'xref\n0 %d\n0000000000 65535 f \n' % (len(parts) + 1) + b''.join(b'%010d 00000 n \n' % o for o in offsets)
        data += b'trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF' % (len(parts) + 1, table)
        shown = self.show('a.pdf', data, page=2)
        self.assertEqual((shown['kind'], shown['page'], shown['pages'], shown['previewWidth']), ('pdf', 2, 3, 1600))
        self.assertEqual(len(list((self.root / 'cache').iterdir())), 1)  # The others only once nobody waits.
        self.after()
        self.assertEqual(len(list((self.root / 'cache').iterdir())), 3)
        self.assertEqual(self.show('a.pdf', page=9, view=(2200, 2200))['page'], 3)
        self.assertEqual(self.sent[-1]['previewWidth'], 2400)
        self.assertEqual(self.show('bad.pdf', b'%PDF-1.4 nothing')['message'], 'This document is damaged.')

    # Archives

    def test_archives_are_listed_without_unpacking(self):
        with zipfile.ZipFile(self.root / 'a.zip', 'w') as archive:
            for i in range(1500):
                archive.writestr(f'ordner/ä{i}.txt', 'x')
        shown = self.show('a.zip')
        self.assertEqual((shown['kind'], shown['total'], len(shown['entries']), shown['entries'][1]['name']), ('archive', 1500, 1000, 'ordner/ä1.txt'))
        # A program can stand in front of the archive.
        self.assertEqual(self.show('self.zip.exe', b'MZ' * 5000 + (self.root / 'a.zip').read_bytes())['kind'], 'binary')
        self.assertEqual(self.show('cut.zip', (self.root / 'a.zip').read_bytes()[:-30])['message'], 'This archive is damaged.')
        for suffix, mode in (('tar', 'w'), ('tar.gz', 'w:gz'), ('tar.xz', 'w:xz')):
            with tarfile.open(self.root / f'a.{suffix}', mode) as archive:
                for name in ('one', 'two'):
                    member = tarfile.TarInfo(name)
                    member.size = 3
                    archive.addfile(member, io.BytesIO(b'abc'))
            shown = self.show(f'a.{suffix}')
            self.assertEqual((shown['total'], [e['name'] for e in shown['entries']]), (2, ['one', 'two']))
        import gzip
        self.assertEqual(self.show('notes.txt.gz', gzip.compress(b'hello'))['entries'][0]['name'], 'notes.txt')

    @unittest.skipUnless(shutil.which('bsdtar'), 'libarchive is not installed')
    def test_other_archives(self):
        (self.root / 'with space.txt').write_text('abc')
        subprocess.run(['bsdtar', '-a', '-cf', self.root / 'a.7z', '-C', self.root, 'with space.txt'], check=True)
        shown = self.show('a.7z')
        self.assertEqual((shown['total'], shown['entries'][0]['name'], shown['entries'][0]['size']), (1, 'with space.txt', 3))
        self.assertIn('message', self.show('b.rar', b'Rar!\x1a\x07\x00 nothing'))

    def test_folder(self):
        for name in ('b.txt', '.hidden'):
            (self.root / name).write_text('x')
        (self.root / 'z').mkdir()
        shown = self.show('.')
        self.assertEqual((shown['total'], [e['name'] for e in shown['entries']]), (2, ['z', 'b.txt']))

    # Pictures

    def picture(self, name, size=(300, 200), mode='RGB', **options):
        from PIL import Image
        image = Image.new(mode, size)
        image.paste(Image.new(mode, (size[0] // 2, size[1] // 2), 255 if mode in ('L', '1') else (255, 0, 0, 255)[:len(mode)]), (0, 0))
        image.save(self.root / name, **options)
        return self.show(name, direct=options.get('direct', 100_000))

    def test_large_pictures_are_reduced_to_the_window(self):
        from PIL import Image
        for name in ('small.png', 'small.webp', 'small.jpg'):
            shown = self.picture(name)
            self.assertEqual((shown['preview'], 'reduced' in shown), ((self.root / name).as_uri(), False))
        for name in ('big.png', 'big.webp', 'big.tiff', 'big.bmp', 'big.avif'):
            with self.subTest(name):
                shown = self.picture(name, (3000, 2000))
                self.assertEqual((shown['previewWidth'], shown['pixelWidth'], shown['reduced']), (1024, 3000, True))
                with Image.open(shown['preview'][7:]) as image:
                    self.assertGreater(image.convert('RGB').getpixel((10, 10))[0], 200)
                    self.assertLess(image.convert('RGB').getpixel((1000, 600))[0], 50)
        self.assertEqual(self.picture('grey.png', (3000, 2000), 'L')['previewWidth'], 1024)
        self.assertEqual(self.picture('bits.png', (9000, 9000), '1')['previewWidth'], 768)

    def test_orientation(self):
        from PIL import Image
        for turned, corner in ((3, (1, 1)), (6, (1, 0)), (8, (0, 1))):
            exif = Image.Exif()
            exif[274] = turned
            shown = self.picture(f'turned{turned}.webp', (3000, 2000), exif=exif)
            with Image.open(shown['preview'][7:]) as image:
                x, y = (10 if not side else length - 10 for side, length in zip(corner, image.size))
                self.assertGreater(image.convert('RGB').getpixel((x, y))[0], 200, turned)
            self.assertEqual(shown['pixelWidth'], 2000 if turned in (6, 8) else 3000)

    def test_camera_files_show_the_picture_inside(self):
        from PIL import Image
        large, small = io.BytesIO(), io.BytesIO()
        Image.new('RGB', (1500, 1000), (0, 200, 0)).save(large, 'JPEG')
        Image.new('RGB', (160, 100), (200, 0, 0)).save(small, 'JPEG')
        header = b'II*\0' + struct.pack('<I', 8) + struct.pack('<H', 1) + struct.pack('<HHIHH', 274, 3, 1, 6, 0) + bytes(4)
        shown = self.show('photo.cr2', header + small.getvalue() + bytes(999) + large.getvalue() + os.urandom(9999))
        with Image.open(shown['preview'][7:]) as image:
            self.assertGreater(image.height, image.width)
            self.assertGreater(image.convert('RGB').getpixel((50, 50))[1], 150)

    def test_heic(self):
        try:
            import pillow_heif
        except ImportError:
            self.skipTest('pillow-heif is not installed')
        pillow_heif.register_heif_opener()
        shown = self.picture('phone.heic')
        self.assertEqual((shown['kind'], shown['previewWidth']), ('image', 300))

    def test_moving_pictures(self):
        from PIL import Image
        for size, motion in (((100, 100), 'item'), ((1200, 900), 'player')):
            frames = [Image.new('RGB', size, (i * 80, 0, 0)) for i in range(1, 4)]
            frames[0].save(self.root / 'a.gif', save_all=True, append_images=frames[1:])
            self.assertEqual(self.show('a.gif')['motion'], motion)

    def test_pictures_that_cannot_fit(self):
        def chunk(kind, data):
            return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
        bomb = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 60000, 60000, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(bytes(99)))
        self.assertEqual(self.show('bomb.png', bomb)['message'], 'This picture is too large to preview.')
        self.picture('whole.bmp', (3000, 2000))
        self.assertEqual(self.show('half.bmp', (self.root / 'whole.bmp').read_bytes()[:9_000_000], direct=1000)['message'], 'This picture is damaged or incomplete.')

    @unittest.skipUnless(shutil.which('rsvg-convert'), 'librsvg is not installed')
    def test_drawings(self):
        simple = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><rect width="40" height="20" fill="red"/></svg>'
        self.assertEqual(self.show('a.svg', simple)['preview'], (self.root / 'a.svg').as_uri())
        heavy = simple.replace('<rect', '<filter id="f"><feGaussianBlur stdDeviation="9"/></filter><rect filter="url(#f)"')
        shown = self.show('b.svg', heavy)
        self.assertTrue(shown['reduced'] and shown['preview'].endswith('.png'))

    def test_nothing_after_a_newer_request(self):
        (self.root / 'a.docx').write_bytes(b'')
        job = Job(waiting=lambda: True)
        with self.assertRaises(Superseded):
            job.run(['sleep', '99'], 100)
        self.picture('big.webp', (3000, 2000))
        shutil.rmtree(self.root / 'cache')
        with self.assertRaises(Superseded):
            readers.inspect(self.root / 'big.webp', 1, Job(limits=dict(direct=1000), waiting=lambda: True))
        self.assertFalse((self.root / 'cache').exists() and list((self.root / 'cache').iterdir()))


if __name__ == '__main__':
    unittest.main()
