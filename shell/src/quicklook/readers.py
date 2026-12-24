"""What Quick Look shows of each kind of file. Runs inside preview_job.py, never in the desktop.

A reader takes only what fits on the screen: the first part of a text, one page, a picture at the size of the
window, the names in an archive. Loops ask `job.check()` whether another file was chosen; everything that comes
from a file has a limit, because its own numbers cannot be trusted.
"""
import codecs
import html.parser
import io
import itertools
import mimetypes
import mmap
import os
import re
import shutil
import struct
import subprocess
import tarfile
import time
import zipfile
from pathlib import Path
from stat import S_ISREG
from xml.parsers import expat

from preview_job import Kept, Unavailable, recall, stored

LONG_LINE = 16 * 1024
MIXED_TEXT = 32 * 1024     # Changing font again and again within one endless line costs about fifty times more.
ENDLESS_LINE = 64 * 1024   # Every part added to a line lays out all of that line again,
ENDLESS_TEXT = 256 * 1024  # so of a file without line breaks less is shown.
EXTRACTED = 1024 * 1024    # characters taken out of an office document or a book
MEMBER = 64 * 1024 * 1024  # bytes read from one part of such a document
ENTRIES = 1000
TRUNCATED = '\n… Preview truncated.'

KINDS = {  # Python knows none of these, or not everywhere.
    '.avif': 'image/avif', '.heic': 'image/heic', '.heif': 'image/heif', '.jxl': 'image/jxl', '.webp': 'image/webp', '.svgz': 'image/svg+xml',
    '.mkv': 'video/x-matroska', '.flac': 'audio/flac', '.opus': 'audio/ogg', '.m4v': 'video/mp4', '.toml': 'application/toml',
    '.yaml': 'application/yaml', '.yml': 'application/yaml', '.epub': 'application/epub+zip', '.7z': 'application/x-7z-compressed',
    '.rar': 'application/vnd.rar', '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.otf': 'font/otf', '.md': 'text/markdown',
}
RAW = {'.cr2', '.cr3', '.nef', '.nrw', '.arw', '.srf', '.sr2', '.dng', '.orf', '.rw2', '.raf', '.pef', '.srw', '.raw', '.3fr', '.erf', '.kdc', '.mrw', '.x3f'}
FONTS = {'.ttf', '.otf', '.woff', '.woff2'}
TARS = ('.tar', '.tgz', '.tbz2', '.txz', '.tzst', '.gz', '.bz2', '.xz', '.zst')
LISTED = {'.7z', '.rar', '.iso', '.cab', '.deb', '.rpm', '.cpio', '.xar', '.lzh', '.lha', '.ar', '.a'}
OFFICE = {'.docx', '.xlsx', '.pptx', '.odt', '.ods', '.odp', '.epub'}


def mime_of(path):
    suffix = path.suffix.lower()
    if suffix in RAW:
        return 'image/x-' + suffix[1:]
    return KINDS.get(suffix) or mimetypes.guess_type(path.name)[0] or 'application/octet-stream'


def inspect(path, page, job):
    """Send what is known at once, then the preview. Returns work worth doing while nobody waits, or None."""
    stat = path.stat()
    result = dict(path=str(path), url=path.as_uri(), name=path.name, size=stat.st_size, mime=mime_of(path), kind='info',
                  page=page, pages=1, text='', preview='')
    if path.is_dir():
        result['mime'] = 'inode/directory'
    job.emit(**{key: result[key] for key in ('path', 'url', 'name', 'size', 'mime')})
    after = None
    try:
        after = read(path, stat, page, job, result)
    except Unavailable as reason:
        result.update(kind='info', preview='', message=str(reason))
    job.emit(**result, complete=True)
    return after


def read(path, stat, page, job, result):
    suffix, mime = path.suffix.lower(), result['mime']
    if path.is_dir():
        return directory(path, job, result)
    if not S_ISREG(stat.st_mode):
        return None  # Opening a pipe or a device can wait forever.
    with path.open('rb') as file:
        magic = file.read(8)
    if mime == 'image/svg+xml':
        return vector(path, stat, job, result)
    if mime.startswith('image/'):
        return picture(path, stat, job, result)
    if mime.startswith(('video/', 'audio/')):
        result['kind'] = mime.split('/')[0]
        return None
    if mime == 'application/pdf' or magic.startswith(b'%PDF-'):
        return document(path, stat, page, job, result)
    if suffix in FONTS:
        result['kind'] = 'font'
        return None
    if suffix in OFFICE and magic.startswith(b'PK') or suffix == '.rtf' and magic.startswith(b'{\\rtf'):
        def beginning(source):
            """Taking out all the words of a long document takes a second. The first of them need not wait for that."""
            shown = dict(result)
            text(source, job, shown)
            job.emit(**shown, provisional=True, complete=True)

        return text(extracted(path, stat, job, beginning), job, result)
    if magic.startswith((b'PK\3\4', b'PK\5\6')):
        return zip_names(path, job, result)
    if suffix in LISTED or magic.startswith((b"7z\xbc\xaf'\x1c", b'Rar!\x1a\x07')):
        return listed(path, job, result)
    if path.name.lower().endswith(TARS) and tar_names(path, job, result):
        return None
    return text(path, job, result)


# Text

def text(source, job, result):
    limit = job.limits['text']
    with source.open('rb') as file:
        data = file.read(limit + 4)
    whole = len(data) <= limit
    job.check()
    try:
        sample = data[:limit].decode('utf-8-sig') if whole else data[:boundary(data, limit)].decode('utf-8-sig')
        if '\0' in sample:
            raise UnicodeError
    except UnicodeError:
        rows = range(0, min(4096, len(data)), 16)
        result.update(kind='binary', text='\n'.join(f'{i:08x}  ' + data[i:i + 16].hex(' ') for i in rows), next=-1)
        return None
    longest = max(map(len, sample.split('\n')))
    if longest > LONG_LINE and re.search('[^\0-\u024f]', sample):
        limit = min(limit, MIXED_TEXT)
    elif longest > ENDLESS_LINE:
        limit = min(limit, ENDLESS_TEXT)
    # Looking for a place to break takes time that grows with the square of an unbroken run,
    # such as a picture embedded in Markdown or minified JSON.
    result.update(kind='text', unbroken=bool(re.search('[!-~\u00a1-\u024f]{1024}', sample)))
    result.update(part(data, 3 if data.startswith(b'\xef\xbb\xbf') else 0, 0, limit, whole, job))
    return None


def boundary(data, end):
    """The last place at or before `end` that is not inside a UTF-8 character."""
    while 0 < end < len(data) and data[end] & 0xc0 == 0x80:
        end -= 1
    return end


def part(data, start, offset, left, ends, job):
    """The next piece of a text: `data` begins `offset` bytes into the file, and `left` more may be shown in all."""
    end = start + min(job.limits['chunk'], left)
    if end >= len(data) and ends:
        return dict(text=data[start:].decode('utf-8', 'replace'), next=-1, left=0)
    end = min(end, len(data))
    line = data.rfind(b'\n', start + (end - start) // 2, end)
    end = line + 1 if line >= 0 else boundary(data, end)
    left -= end - start
    shown = data[start:end].decode('utf-8', 'replace')
    if left <= 0 or end <= start:
        return dict(text=shown + TRUNCATED, next=-1, left=0)
    return dict(text=shown, next=offset + end, left=left)


def more(path, offset, job, left=None):
    """What follows a text that was shown up to `offset`."""
    source, stat = path, path.stat()
    if path.suffix.lower() in OFFICE | {'.rtf'}:
        source = extracted(path, stat, job)
    left = job.limits['text'] if left is None else left
    with source.open('rb') as file:
        file.seek(offset)
        data = file.read(min(job.limits['chunk'], left) + 4)
        ends = not file.read(1)
    return part(data, 0, offset, left, ends, job)


# Office documents, books

def extracted(path, stat, job, beginning=None):
    """The words of a document as a text file. The pieces shown later are read from there.

    `beginning` is called with the unfinished file once it holds more than is shown at first.
    """
    target = stored(stat, path, 'words').with_suffix('.txt')
    if recall(target):
        return target
    with Kept(target) as new, new.open('w', encoding='utf-8', errors='replace') as out:
        length = 0
        try:
            for words in rich_text(path, job) if path.suffix.lower() == '.rtf' else office(path, job):
                job.check()
                out.write(words)
                length += len(words)
                if beginning and length > job.limits['chunk']:
                    out.flush()
                    beginning(new)
                    beginning = None
                if length > EXTRACTED:
                    out.write(TRUNCATED)
                    break
        except RuntimeError as error:  # zipfile's way to say it needs a password
            raise Unavailable('This document is protected by a password.') from error
        except (zipfile.BadZipFile, KeyError, EOFError, OSError) as error:
            if not length:
                raise Unavailable('This document is damaged.') from error
        if not length:
            out.write('No readable text in this document.')
    return target


def natural(name):
    return [int(piece) if piece.isdigit() else piece for piece in re.split(r'(\d+)', name)]


def office(path, job):
    suffix = path.suffix.lower()
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if suffix == '.docx':
            yield from xml_words(archive, 'word/document.xml', job, after={'p': '\n', 'br': '\n', 'cr': '\n', 'tab': '\t'}, without={'instrText', 'delText'})
        elif suffix == '.pptx':
            for name in sorted((n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)), key=natural):
                yield from xml_words(archive, name, job, after={'p': '\n', 'br': '\n'})
                yield '\n'
        elif suffix == '.xlsx':
            yield from spreadsheet(archive, names, job)
        elif suffix == '.epub':
            for name in chapters(archive, names, job):
                yield from page_words(archive, name, job)
                yield '\n'
        else:
            after = {'table-cell': '\t', 'table-row': '\n'} if suffix == '.ods' else {'p': '\n', 'h': '\n', 'tab': '\t', 's': ' ', 'line-break': '\n'}
            yield from xml_words(archive, 'content.xml', job, after=after, without={'annotation'})


def pieces(archive, name, job):
    """A part of a document, in small amounts and never more than MEMBER whatever its header says."""
    with archive.open(name) as file:
        for _ in range(MEMBER // 65536):
            job.check()
            data = file.read(65536)
            if not data:
                return
            yield data


def parse(archive, name, job, start=None, end=None, data=None):
    """Hand the elements of a part to functions as they are read, without keeping a tree. Yields between pieces."""
    parser = expat.ParserCreate(namespace_separator='}')
    parser.buffer_text = True
    if start:
        parser.StartElementHandler = lambda tag, attributes: start(tag.rpartition('}')[2], attributes)
    if end:
        parser.EndElementHandler = lambda tag: end(tag.rpartition('}')[2])
    if data:
        parser.CharacterDataHandler = data
    try:
        for piece in pieces(archive, name, job):
            parser.Parse(piece)
            yield
        parser.Parse(b'', True)
    except expat.ExpatError:
        pass  # What came before the mistake is worth showing.
    yield


def xml_words(archive, name, job, after, without=frozenset()):
    words, hidden = [], [0]

    def start(tag, _):
        hidden[0] += tag in without

    def end(tag):
        hidden[0] -= tag in without
        if not hidden[0] and tag in after:
            words.append(after[tag])

    def data(value):
        if not hidden[0] and (value.strip() or '\n' not in value):
            words.append(value)

    for _ in parse(archive, name, job, start, end, data):
        yield ''.join(words)
        words.clear()


def spreadsheet(archive, names, job):
    shared, value = [], []

    def end_shared(tag):
        if tag == 'si':
            shared.append(''.join(value))
            value.clear()

    if 'xl/sharedStrings.xml' in names:
        for _ in parse(archive, 'xl/sharedStrings.xml', job, end=end_shared, data=value.append):
            if len(shared) > 200_000:
                break
    value.clear()
    for name in sorted((n for n in names if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', n)), key=natural):
        rows, cells, kind, inside = [], [], [''], [False]

        def start(tag, attributes):
            if tag == 'c':
                kind[0] = attributes.get('t', '')
                column = 0
                for letter in re.match('[A-Z]*', attributes.get('r', ''))[0]:
                    column = column * 26 + ord(letter) - 64
                cells.extend([''] * min(50, column - 1 - len(cells)))
            elif tag in ('v', 't'):
                inside[0] = True

        def end(tag):
            if tag in ('v', 't'):
                inside[0] = False
            elif tag == 'c':
                shown = ''.join(value)
                value.clear()
                if kind[0] == 's':
                    shown = shared[int(shown)] if shown.isdigit() and int(shown) < len(shared) else ''
                cells.append(shown)
            elif tag == 'row':
                rows.append('\t'.join(cells) + '\n')
                cells.clear()

        for _ in parse(archive, name, job, start, end, lambda data: inside[0] and value.append(data)):
            yield ''.join(rows)
            rows.clear()
        yield '\n'


def chapters(archive, names, job):
    """The pages of a book in reading order; in order of their names when the book does not tell."""
    pages = {n for n in names if n.lower().endswith(('.html', '.xhtml', '.htm'))}
    packages = [n for n in names if n.lower().endswith('.opf')]
    order, files = [], {}
    if packages:
        folder = packages[0].rpartition('/')[0]

        def start(tag, attributes):
            if tag == 'item':
                files[attributes.get('id')] = os.path.normpath(os.path.join(folder, attributes.get('href', '')))
            elif tag == 'itemref':
                order.append(attributes.get('idref'))

        for _ in parse(archive, packages[0], job, start):
            pass
    found = [files[item] for item in order if files.get(item) in pages]
    return found or sorted(pages, key=natural)


class PageWords(html.parser.HTMLParser):
    BLOCKS = {'p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'br', 'tr', 'blockquote', 'pre', 'section'}
    HIDDEN = {'script', 'style', 'head', 'title'}

    def __init__(self):
        super().__init__()
        self.words, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        self.hidden += tag in self.HIDDEN
        if tag == 'br':
            self.words.append('\n')

    def handle_endtag(self, tag):
        self.hidden = max(0, self.hidden - (tag in self.HIDDEN))
        if tag in self.BLOCKS and self.words and not self.words[-1].endswith('\n'):
            self.words.append('\n')

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.words.append(re.sub(r'\s+', ' ', data))


def page_words(archive, name, job):
    parser = PageWords()
    decode = codecs.getincrementaldecoder('utf-8')('replace').decode
    for piece in pieces(archive, name, job):
        parser.feed(decode(piece))
        yield ''.join(parser.words)
        parser.words.clear()
    parser.close()
    yield ''.join(parser.words)


RTF = re.compile(rb"\\([a-z]+)(-?\d+)? ?|\\'([0-9a-fA-F]{2})|\\([^a-z'])|([{}])|[\r\n]+|([^\\{}\r\n]+)")
RTF_HIDDEN = {b'fonttbl', b'colortbl', b'stylesheet', b'info', b'pict', b'object', b'themedata', b'datastore', b'latentstyles', b'listtable',
              b'listoverridetable', b'rsidtbl', b'generator', b'xmlnstbl', b'header', b'footer', b'fldinst'}


def rich_text(path, job):
    with path.open('rb') as file:
        data = file.read(MEMBER)
    hidden, stack, codec, skip, words = False, [], 'cp1252', 0, []
    for count, token in enumerate(RTF.finditer(data)):
        if not count % 4096:
            job.check()
            yield ''.join(words)
            words.clear()
        word, number, byte, symbol, brace, plain = token.groups()
        if brace == b'{':
            stack.append(hidden)
        elif brace == b'}':
            hidden = stack.pop() if stack else False
        elif symbol == b'*' or word in RTF_HIDDEN:
            hidden = True
        elif word == b'ansicpg' and number:
            codec = 'cp' + number.decode()
            try:
                b''.decode(codec)
            except LookupError:
                codec = 'cp1252'
        elif hidden:
            continue
        elif word in (b'par', b'line', b'row', b'sect', b'page'):
            words.append('\n')
        elif word in (b'tab', b'cell'):
            words.append('\t')
        elif word == b'u' and number:
            code = int(number) % 65536
            words.append(chr(code) if not 0xd800 <= code < 0xe000 else '�')
            skip = 1  # A stand-in for older readers follows.
        elif symbol in (b'{', b'}', b'\\'):
            words.append(symbol.decode())
        elif symbol == b'~':
            words.append('\u00a0')
        elif byte or plain:
            shown = (bytes.fromhex(byte.decode()) if byte else plain).decode(codec, 'replace')
            words.append(shown[skip:])
            skip = 0
    yield ''.join(words)


# Archives and folders: names only, nothing is unpacked.

def directory(path, job, result):
    entries, total = [], 0
    with os.scandir(path) as found:
        for entry in found:
            if not total % 512:
                job.check()
            if entry.name.startswith('.'):
                continue
            total += 1
            if len(entries) < 20_000:
                entries.append((not entry.is_dir(), entry.name.casefold(), entry.name))
    entries.sort()
    result.update(kind='directory', total=total,
                  entries=[dict(name=name, directory=not plain, path=str(path / name)) for plain, _, name in entries[:500]])


def zip_names(path, job, result):
    """Read the table at the end of the file, up to the last name that is shown."""
    size = path.stat().st_size
    with path.open('rb') as file:
        file.seek(max(0, size - 65557))
        tail = file.read()
        at = tail.rfind(b'PK\5\6')
        if at < 0 or len(tail) < at + 22:
            raise Unavailable('This archive is damaged.')
        total, length, start = struct.unpack('<HII', tail[at + 10:at + 20])
        locator = tail[at - 20:at]
        if 0xffff in (total,) or 0xffffffff in (length, start):
            if locator[:4] == b'PK\6\7':
                file.seek(struct.unpack('<Q', locator[8:16])[0])
                record = file.read(56)
                if record[:4] == b'PK\6\6':
                    total, length, start = struct.unpack('<QQQ', record[32:56])
        elif at + max(0, size - 65557) >= length:
            start = at + max(0, size - 65557) - length  # Something may have been put before the archive, such as an installer.
        file.seek(start)
        entries = []
        while len(entries) < min(ENTRIES, total):
            header = file.read(46)
            if len(header) < 46 or header[:4] != b'PK\1\2':
                break
            flags, unpacked, name, extra, comment = struct.unpack('<H14xIHHH', header[8:34])
            label = file.read(name).decode('utf-8' if flags & 0x800 else 'cp437', 'replace')
            file.seek(extra + comment, 1)
            entries.append(dict(name=label, size=unpacked, directory=label.endswith('/')))
    result.update(kind='archive', entries=entries, total=max(total, len(entries)))


class Late(Exception):
    pass


class Timed(io.RawIOBase):
    """A file that ends the reading of it after some time, or for a newer request."""

    def __init__(self, file, job, seconds):
        self.file, self.job, self.end = file, job, time.monotonic() + seconds

    def readable(self):
        return True

    def read(self, size=-1):
        self.job.check()
        if time.monotonic() > self.end:
            raise Late
        return self.file.read(size)


def tar_names(path, job, result):
    entries, complete = [], False
    try:
        with path.open('rb') as file, tarfile.open(fileobj=Timed(file, job, 2), mode='r|*', bufsize=64 * 1024) as archive:
            # The names stand between the files, so everything in between is unpacked in passing. Not for longer than two seconds.
            for member in archive:
                entries.append(dict(name=member.name, size=member.size, directory=member.isdir()))
                if len(entries) >= ENTRIES:
                    break
            else:
                complete = True
    except Late:
        pass
    except (tarfile.TarError, EOFError, OSError, ValueError):
        if not entries:
            if path.suffix.lower() not in ('.gz', '.bz2', '.xz', '.zst'):
                return False
            entries, complete = [dict(name=path.stem, size=0, directory=False)], True
    result.update(kind='archive', entries=entries, total=len(entries) if complete else -1)
    return True


def listed(path, job, result):
    """7z, RAR, disk images and packages, by libarchive."""
    program = shutil.which('bsdtar')
    if not program:
        raise Unavailable('This archive cannot be listed.')
    try:
        output = job.run([program, '-tvf', path], 6, 512 * 1024)
    except subprocess.CalledProcessError as error:
        output = error.output
        if not output:
            raise Unavailable('This archive is damaged or protected by a password.') from error
    entries, lines = [], output.decode('utf-8', 'replace').split('\n')
    for line in itertools.islice(lines, ENTRIES):
        fields = line.split(None, 8)
        if len(fields) == 9:
            entries.append(dict(name=fields[8], size=int(fields[4]) if fields[4].isdigit() else 0, directory=fields[0].startswith('d')))
    result.update(kind='archive', entries=entries, total=len(entries) if len(lines) <= ENTRIES else -1)


# Pictures

def box(job):
    """Pixels a picture has to fill, in steps, so that a window being resized uses what is there."""
    width, height = (max(256, -(-side // 256) * 256) for side in job.view)
    shrink = min(1, (4e7 / (width * height)) ** .5)
    return int(width * shrink), int(height * shrink)


def pillow():
    from PIL import Image
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        pass  # Only HEIC is missing then, and ffmpeg may know it.
    return Image


def picture(path, stat, job, result):
    Image = pillow()
    Image.MAX_IMAGE_PIXELS = None  # Its own limit knows neither the reduced decoding below nor how much memory there is.
    result['kind'] = 'image'
    suffix = path.suffix.lower()
    try:
        image, turned = (embedded(path, job)) if suffix in RAW else (Image.open(path), None)
    except (OSError, ValueError, SyntaxError):
        return converted(path, stat, job, result)
    with image:
        width, height = image.size
        result.update(pixelWidth=width, pixelHeight=height)
        if image.format == 'GIF' and getattr(image, 'is_animated', False):
            result.update(preview=path.as_uri(), motion='item' if width * height <= job.limits['animation'] else 'player')
            return None
        pixels = width * height
        plain = image.mode in ('1', 'L', 'LA', 'P', 'RGB', 'RGBA')
        if suffix not in RAW and plain and (
                # Qt has the JPEG library reduce a picture while it is unpacked. A progressive one is kept in memory whole for that.
                image.format == 'JPEG' and pixels <= (16e6 if image.info.get('progressive') else 64e6)
                or image.format in ('PNG', 'WEBP', 'BMP', 'TIFF', 'AVIF', 'GIF', 'ICO') and pixels <= job.limits['direct']):
            result['preview'] = path.as_uri()
            return None
        target = stored(stat, path, 'picture', *box(job)).with_suffix('.png')
        if not recall(target):
            try:
                reduce(image, turned, target, job)
            except (OSError, ValueError, SyntaxError) as error:
                raise Unavailable('This picture is damaged or incomplete.') from error
    return finished(target, result)


def finished(target, result):
    from PIL import Image
    with Image.open(target) as image:
        result.update(preview=target.as_uri(), previewWidth=image.width, previewHeight=image.height)
    if result.get('pixelWidth') and (result['pixelWidth'] > result['pixelHeight']) != (image.width > image.height):
        result.update(pixelWidth=result['pixelHeight'], pixelHeight=result['pixelWidth'])
    result['reduced'] = True
    return None


def available_memory():
    try:
        with open('/proc/meminfo') as lines:
            return next(int(line.split()[1]) * 1024 for line in lines if line.startswith('MemAvailable:'))
    except (OSError, StopIteration):
        return 1 << 40


def reduce(image, turned, target, job):
    from PIL import Image
    width, height = box(job)
    # Pillow unpacks a whole PNG to look for this at its end, before anything below could refuse to.
    turned = turned or (image.getexif().get(274, 1) if image.format != 'PNG' or 'exif' in image.info else 1)
    if turned not in range(1, 9):
        turned = 1
    if turned in (5, 6, 7, 8):
        width, height = height, width
    image.draft('RGB', (width, height))
    depth = {'1': 1, 'L': 1, 'P': 1, 'LA': 2, 'I;16': 2, 'I;16B': 2, 'RGB': 4}.get(image.mode, 4)
    needed = image.width * image.height * depth
    if needed > min(job.limits['memory'], available_memory() // 2):
        raise Unavailable('This picture is too large to preview.')
    job.check()
    profile = image.info.get('icc_profile') if image.mode in ('RGB', 'RGBA', 'P') else None
    if image.mode in ('1', 'P') and image.width * image.height > 1.6e7:
        # Turning all of it into colours first would take four times the memory.
        scale = min(1, 2 * max(width / image.width, height / image.height))
        image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.Resampling.NEAREST)
    if image.mode.startswith('I') or image.mode == 'F':
        low, high = image.getextrema()
        scale = 1 / 256 if image.mode.startswith('I;16') else 255 / ((high - low) or 1)
        shift = 0 if image.mode.startswith('I;16') else -low * scale
        image = image.point(lambda value: value * scale + shift).convert('L')
    elif image.mode not in ('RGB', 'RGBA', 'L', 'LA'):
        image = image.convert('RGBA' if 'transparency' in image.info or image.mode in ('PA', 'La', 'RGBa') else 'RGB')
    image.thumbnail((width, height), Image.Resampling.LANCZOS, reducing_gap=2.0)
    if turned != 1:
        image = image.transpose((None, None, *(Image.Transpose[name] for name in (
            'FLIP_LEFT_RIGHT', 'ROTATE_180', 'FLIP_TOP_BOTTOM', 'TRANSPOSE', 'ROTATE_270', 'TRANSVERSE', 'ROTATE_90')))[turned])
    job.check()
    with Kept(target) as new:
        image.save(new, 'PNG', compress_level=1, icc_profile=profile, exif=b'')


class Inside(io.RawIOBase):
    """A file that begins in the middle of another one."""

    def __init__(self, file, start, size):
        self.file, self.start, self.size, self.at = file, start, size - start, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        self.at = max(0, offset + (0, self.at, self.size)[whence])
        return self.at

    def tell(self):
        return self.at

    def readinto(self, buffer):
        self.file.seek(self.start + self.at)
        data = self.file.read(min(len(buffer), max(0, self.size - self.at)))
        buffer[:len(data)] = data
        self.at += len(data)
        return len(data)


def embedded(path, job):
    """The largest finished picture a camera stored in its raw file, and how the camera was held."""
    from PIL import Image
    file = path.open('rb')
    best = None
    with mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
        at, tries = data.find(b'\xff\xd8\xff'), 0
        while at >= 0 and tries < 64:
            job.check()
            tries += 1
            try:
                image = Image.open(io.BufferedReader(Inside(file, at, len(data))), formats=['JPEG'])
                if best is None or image.width * image.height > best.width * best.height:
                    best = image
            except (OSError, ValueError, SyntaxError):
                pass
            at = data.find(b'\xff\xd8\xff', at + 3)
        turned = orientation(data)
    if best is None:
        file.close()
        raise OSError('No picture inside')
    return best, turned if best.getexif().get(274, 1) == 1 else None


def orientation(data):
    order = {b'II': '<', b'MM': '>'}.get(bytes(data[:2]))
    if not order or len(data) < 8:
        return None
    first = struct.unpack(order + 'I', data[4:8])[0]
    count = struct.unpack(order + 'H', data[first:first + 2])[0] if first + 2 <= len(data) else 0
    for entry in range(min(count, 200)):
        field = data[first + 2 + entry * 12:first + 14 + entry * 12]
        if len(field) == 12 and struct.unpack(order + 'H', field[:2])[0] == 274:
            turned = struct.unpack(order + 'H', field[8:10])[0]
            return turned if 1 <= turned <= 8 else None
    return None


def converted(path, stat, job, result):
    """Formats only ffmpeg knows."""
    width, height = box(job)
    target = stored(stat, path, 'picture', width, height).with_suffix('.png')
    if not recall(target):
        try:
            with Kept(target) as new:
                job.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-threads', '2', '-i', path, '-frames:v', '1',
                         '-vf', f"scale='min({width},iw)':'min({height},ih)':force_original_aspect_ratio=decrease", '-compression_level', '1', new], 10)
        except (subprocess.CalledProcessError, FileNotFoundError) as error:
            raise Unavailable('Preview is unavailable for this image format.') from error
    return finished(target, result)


HEAVY = re.compile(rb'<(?:\w+:)?(?:use|filter|pattern|mask|image|foreignObject|style)\b|<!ENTITY|<!\[CDATA', re.I)


def vector(path, stat, job, result):
    result['kind'] = 'image'
    if stat.st_size <= 1_000_000 and path.suffix.lower() == '.svg' and not HEAVY.search(path.read_bytes()):
        result['preview'] = path.as_uri()  # Simple enough for the shell to draw, sharp at every size.
        return None
    width, height = box(job)
    target = stored(stat, path, 'drawing', width, height).with_suffix('.png')
    if not recall(target):
        try:
            with Kept(target) as new:
                job.run(['rsvg-convert', '--width', width, '--height', height, '--keep-aspect-ratio', '--format', 'png', '--output', new, path], 12)
        except (subprocess.CalledProcessError, FileNotFoundError) as error:
            if stat.st_size > 2_000_000:
                raise Unavailable('This drawing cannot be previewed.') from error
            result['preview'] = path.as_uri()
            return None
    return finished(target, result)


# PDF

PAGES = {}


def document(path, stat, page, job, result):
    result.update(kind='pdf', mime='application/pdf')
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    if key not in PAGES:
        try:
            info = job.run(['pdfinfo', path], 10).decode('utf-8', 'replace')
        except subprocess.CalledProcessError as error:
            locked = b'password' in error.stderr.lower()
            raise Unavailable('This document is protected by a password.' if locked else 'This document is damaged.') from error
        found = re.search(r'^Pages:\s*(\d+)', info, re.M)
        PAGES.clear()
        PAGES[key] = max(1, int(found[1])) if found else 1
    pages = PAGES[key]
    page = max(1, min(page, pages))
    result.update(page=page, pages=pages)
    # At least as sharp as ever when it opens; zoomed in, as sharp as the zoom.
    side = next((s for s in range(job.limits['page'], job.limits['pageLimit'], 800) if s >= max(job.view)), job.limits['pageLimit'])
    target = stored(stat, path, 'page', page, side).with_suffix('.png')

    def rough():
        """The page takes long. Show it coarse until it is done, which costs little."""
        coarse = stored(stat, path, 'page', page, 480).with_suffix('.png')
        try:
            if not recall(coarse):
                draw(path, page, 480, coarse, job, 3)
        except (Unavailable, subprocess.CalledProcessError):
            return
        job.emit(**dict(result, preview=coarse.as_uri(), previewWidth=480, provisional=True, complete=True))

    if not recall(target):
        try:
            draw(path, page, side, target, job, 20, (.3, rough))
        except subprocess.CalledProcessError as error:
            raise Unavailable('This page cannot be shown.') from error
    result.update(preview=target.as_uri(), previewWidth=side, reduced=side < job.limits['pageLimit'])

    def neighbours():
        for other in (page + 1, page - 1)[:2 * job.limits['neighbours']]:
            if 1 <= other <= pages:
                ready = stored(stat, path, 'page', other, side).with_suffix('.png')
                if not ready.exists():
                    draw(path, other, side, ready, job, 20)

    return neighbours


def draw(path, page, side, target, job, seconds, late=None):
    from PIL import Image
    with Kept(target) as new:
        pixels = new.with_suffix('.ppm')
        try:
            # Its own PNG compression takes six times as long as drawing the page.
            job.run(['pdftoppm', '-f', page, '-l', page, '-singlefile', '-scale-to', side, path, new.with_suffix('')], seconds, late=late)
            with Image.open(pixels) as image:
                image.save(new, 'PNG', compress_level=1)
        except FileNotFoundError as error:
            raise Unavailable('This page cannot be shown.') from error
        finally:
            pixels.unlink(missing_ok=True)
