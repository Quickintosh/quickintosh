"""Install the shell: copy its sources, fill in program paths, compile shaders.

Usage: build.py OUT VALUES.json, run from this directory.
A source names a program as @@name@@; VALUES maps each name to a path.
"""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).parent
TOKEN = re.compile(rb'@@(\w+)@@')


def fill(root, values):
    used = set()

    def value(match):
        name = match[1].decode()
        used.add(name)
        return values[name].encode()

    for path in root.rglob('*'):
        if path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        if b'\0' not in data and TOKEN.search(data):
            path.write_bytes(TOKEN.sub(value, data))
    if unused := values.keys() - used:
        raise SystemExit(f'Unused program paths: {sorted(unused)}')


def pairs(name):
    for line in (HERE / name).read_text().splitlines():
        if not line.startswith('#'):
            yield line.split()


def install_gaming(root, source, values):
    """QuickGaming keeps its own source folder and its own placeholders."""
    for target, name in pairs('gaming.txt'):
        text = (source / name).read_text()
        for key, value in values.items():
            text = text.replace(f'@{key}@', value)
        (root / target).write_text(text)


def install_notices(root):
    for target, name in pairs('notices.txt'):
        notice = root / 'THIRD_PARTY_LICENSES/quickintosh' / target
        notice.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(root / name, notice)


def compile_shaders(root):
    for shader in json.loads((HERE / 'shaders.json').read_text()):
        output = root / shader['output']
        output.parent.mkdir(parents=True, exist_ok=True)
        define = ['-D', shader['define']] if 'define' in shader else []
        subprocess.run(['qsb', '--glsl', shader['glsl'], '--hlsl', '50', '--msl', '12', *define,
                        '-o', output, HERE / shader['source']], check=True)


def index_dock_icons(root):
    icons = {}
    for theme in ('MacTahoe-light', 'MacTahoe-dark'):
        for section in ('places', 'apps', 'mimes'):
            for size in ('16', '22', '24', '32', '48', '64', '96', '128', '256', 'scalable'):
                folder = root / 'assets/icons_desktop' / theme / section / size
                for icon in sorted(folder.iterdir()) if folder.is_dir() else ():
                    if icon.suffix in ('.svg', '.png') and icon.is_file():
                        icons[f'{theme}:{icon.stem}'] = str(icon.relative_to(root))
    (root / 'tahoedock/icons.json').write_text(json.dumps(icons))
    for name, icon in (('file', 'mimes/scalable/text-x-generic.svg'), ('folder', 'places/24/folder.svg')):
        subprocess.run(['rsvg-convert', '-w', '128', '-h', '128', '-o', root / f'tahoedock/fallback-{name}.png',
                        root / 'assets/icons_desktop/MacTahoe' / icon], check=True)


def main():
    root = Path(sys.argv[1])
    values = json.loads(Path(sys.argv[2]).read_text())
    shutil.copytree(HERE / 'src', root, copy_function=shutil.copy, dirs_exist_ok=True)
    for folder in [root, *(p for p in root.rglob('*') if p.is_dir() and not p.is_symlink())]:
        folder.chmod(0o755)
    for path in root.rglob('*'):
        if path.is_file() and not path.is_symlink():
            path.chmod(path.stat().st_mode | 0o200)
    for link, target in values['links'].items():
        (root / link).parent.mkdir(parents=True, exist_ok=True)
        (root / link).symlink_to(target)
    fill(root, values['programs'])
    install_gaming(root, Path(values['gamingSource']), values['gaming'])
    install_notices(root)
    compile_shaders(root)
    index_dock_icons(root)


main()
