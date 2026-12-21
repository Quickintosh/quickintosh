#!/usr/bin/env python3
"""Refresh the public Quickintosh gallery. Run with Python 3.10+ and Pillow."""
import io
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
REPO = 'Quickintosh/quickintosh'
AVATARS = Path('docs/presentation/avatars')
START = '<!-- CONTRIBUTORS:START -->'
END = '<!-- CONTRIBUTORS:END -->'
PAGES = {'README.md': 'en', **{f'docs/presentation/{lang}.md': lang for lang in ('en', 'pt', 'es')}}
COPY = {
    'en': (
        'Contributors', 'participant', 'participants',
        'Thank you to everyone who helps build Quickintosh. Join us by testing a fix, translating a menu or sharing an idea.',
        'Contribution guide', 'Report a bug', 'Suggest a feature',
        'Code & documentation', 'Ideas & feedback',
    ),
    'pt': (
        'Contribuidores', 'participante', 'participantes',
        'Agradecemos a quem ajuda a construir o Quickintosh. Participe testando uma correção, traduzindo um menu ou compartilhando uma ideia.',
        'Guia de contribuição', 'Reportar bug', 'Sugerir recurso',
        'Código e documentação', 'Ideias e relatos',
    ),
    'es': (
        'Colaboradores', 'participante', 'participantes',
        'Gracias a quienes ayudan a crear Quickintosh. Participa probando una corrección, traduciendo un menú o compartiendo una idea.',
        'Guía de contribución', 'Reportar error', 'Sugerir función',
        'Código y documentación', 'Ideas y comentarios',
    ),
}


def fetch(endpoint, params):
    url = f'https://api.github.com/repos/{REPO}/{endpoint}?{urlencode(params)}'
    request = Request(url, headers={'Accept': 'application/vnd.github+json'})
    if token := os.environ.get('GITHUB_TOKEN'):
        request.add_unredirected_header('Authorization', f'Bearer {token}')
    try:
        with urlopen(request, timeout=30) as response:
            if response.status != 200:
                raise ValueError(f'Incomplete response from {endpoint}')
            return json.load(response), response.headers.get('Link', '')
    except HTTPError as error:
        if error.code in (403, 429):
            raise RuntimeError(f'GitHub denied access or rate limited {endpoint}. Retry later.') from error
        raise


def pages(endpoint, **filters):
    page = 1
    seen = set()
    expected = False
    while True:
        rows, links = fetch(endpoint, dict(filters, per_page=100, page=page))
        if not isinstance(rows, list) or len(rows) > 100:
            raise ValueError(f'Invalid page from {endpoint}')
        if not rows and expected:
            raise ValueError(f'Missing promised page from {endpoint}')
        for row in rows:
            key = row['id']
            if key in seen:
                raise ValueError(f'Overlapping pages from {endpoint}')
            seen.add(key)
            yield row
        expected = 'rel="next"' in links
        if not expected and len(rows) < 100:
            return
        if not rows:
            raise ValueError(f'Empty intermediate page from {endpoint}')
        page += 1


def collect():
    code, feedback, excluded = {}, {}, set()

    def add(user, group):
        if user is None:  # Deleted account
            return
        uid, login = user['id'], user['login']
        if type(uid) is not int or uid <= 0:
            raise ValueError('Invalid account ID')
        if (user['type'] != 'User' or login.casefold() in {'ghost', 'web-flow'}
                or re.search(r'(\[bot\]|[-_]bot)$', login, re.I)):
            excluded.add(uid)
            return
        if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,38}', login):
            raise ValueError('Invalid GitHub login')
        group[uid] = login

    for user in pages('contributors'):
        add(user, code)
    if not code:
        raise ValueError('No commit authors returned')
    for pr in pages('pulls', state='closed', base='main'):
        if pr['merged_at'] and pr['base']['ref'] == 'main':
            add(pr['user'], code)
    for issue in pages('issues', state='all'):
        if 'pull_request' in issue:
            continue
        if any(label['name'].strip().casefold() in {'spam', 'invalid'} for label in issue['labels']):
            if issue['user']:
                excluded.add(issue['user']['id'])
            continue
        add(issue['user'], feedback)
    for uid in code:
        feedback.pop(uid, None)
    return code, feedback, excluded


def avatar(uid):
    # Derive the public URL from the numeric ID. Never send API credentials to the CDN.
    from PIL import Image, ImageChops, ImageDraw, ImageOps
    url = f'https://avatars.githubusercontent.com/u/{uid}?v=4&s=128'
    with urlopen(url, timeout=30) as response:
        if response.status != 200:
            raise ValueError(f'Incomplete avatar for {uid}')
        data = response.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError(f'Oversized avatar for {uid}')
    with Image.open(io.BytesIO(data), formats=['PNG', 'JPEG', 'GIF', 'WEBP']) as source:
        if max(source.size) > 2048:
            raise ValueError(f'Unexpected avatar dimensions for {uid}')
        photo = ImageOps.fit(source.convert('RGBA'), (128, 128), Image.Resampling.LANCZOS)
    # Crop the original photo at high resolution, retaining any existing transparency.
    mask = Image.new('L', (512, 512))
    ImageDraw.Draw(mask).ellipse((0, 0, 511, 511), fill=255)
    photo.putalpha(ImageChops.multiply(photo.getchannel('A'), mask.resize(photo.size, Image.Resampling.LANCZOS)))
    photo.info.clear()
    result = io.BytesIO()
    photo.save(result, format='PNG')
    return result.getvalue()


def render(lang, main, code, feedback):
    title, single, plural, thanks, guide, bug, feature, authors, ideas = COPY[lang]
    base = '' if main else '../../'
    media = 'docs/presentation/' if main else ''
    icon = base + 'modules/quickintosh/settings-icons/assets/users.png'
    count = len(code) + len(feedback)
    guide_path = 'CONTRIBUTING.md' if lang == 'en' else f'docs/contributing/{lang}.md'
    new = f'https://github.com/{REPO}/issues/new?title='
    actions = [(base + guide_path, guide), (new + '%5BBug%5D%20', bug),
               (new + '%5BFeature%5D%20', feature)]
    buttons = '\n'.join(
        f'  <a href="{href}"><kbd>&ensp;<strong>{label.replace(" ", "&nbsp;")}</strong>&ensp;</kbd></a>'
        for href, label in actions)
    parts = [f'## <img id="{title.lower()}" src="{icon}" width="36" align="absmiddle" alt=""> {title}',
             f'**{count} {single if count == 1 else plural}** · {thanks}', f'<p>\n{buttons}\n</p>']
    for heading, group in [(authors, code), (ideas, feedback)]:
        if not group:
            continue
        profiles = []
        for uid, login in sorted(group.items(), key=lambda pair: pair[1].casefold()):
            # GitHub strips custom CSS. Float only very long handles so the text
            # can wrap beside the photo even in a narrow mobile README.
            align = 'left' if len(login) > 27 else 'absmiddle'
            profiles.append(f'  <a href="https://github.com/{login}"><kbd>'
                            f'<img src="{media}avatars/{uid}.png" width="48" height="48" '
                            f'align="{align}" alt="Avatar">&nbsp;<strong>@{login}</strong>&ensp;</kbd></a>')
        parts.extend([f'### {heading}', '<p>\n' + '\n'.join(profiles) + '\n</p>'])
    return '\n\n'.join(parts)


def split_gallery(text):
    if text.count(START) != 1 or text.count(END) != 1 or text.index(END) < text.index(START):
        raise ValueError('Expected exactly one ordered pair of contributor markers')
    before, rest = text.split(START)
    gallery, after = rest.split(END)
    return before, gallery, after


def unchanged(path, data):
    if not path.exists():
        return False
    previous = path.read_bytes()
    if previous == data:
        return True
    if path.suffix != '.png':
        return False
    # Different zlib builds can encode the same RGBA pixels differently.
    from PIL import Image
    try:
        with Image.open(io.BytesIO(previous)) as old, Image.open(io.BytesIO(data)) as new:
            return old.size == new.size and old.convert('RGBA').tobytes() == new.convert('RGBA').tobytes()
    except OSError:
        return False


def update(root=ROOT):
    code, feedback, excluded = collect()
    ids = sorted(code.keys() | feedback.keys())
    outputs = {}
    for name, lang in PAGES.items():
        path = root / name
        before, old, after = split_gallery(path.read_bytes().decode())
        # An author disappearing from /contributors must not silently become feedback-only.
        groups = old.split('\n### ')
        previous_code = set(map(int, re.findall(r'avatars/(\d+)\.png', groups[1]))) if len(groups) > 1 else set()
        previous = set(map(int, re.findall(r'avatars/(\d+)\.png', old)))
        if previous_code.difference(code) or previous.difference(ids, excluded):
            raise ValueError('Previously recognized accounts missing from API results')
        gallery = render(lang, name == 'README.md', code, feedback)
        outputs[path] = f'{before}{START}\n\n{gallery}\n\n{END}{after}'.encode()

    # Finish every request and validate all four documents before writing anything.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for uid, image in zip(ids, pool.map(avatar, ids)):
            outputs[root / AVATARS / f'{uid}.png'] = image
    for path, data in outputs.items():
        if not unchanged(path, data):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    for path in (root / AVATARS).glob('*.png'):
        if path.stem.isdecimal() and path not in outputs:
            path.unlink()
    print(f'{len(code)} code and documentation, {len(feedback)} ideas and feedback')


if __name__ == '__main__':
    try:
        update()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as error:
        sys.exit(f'Contributor update failed: {error}')
