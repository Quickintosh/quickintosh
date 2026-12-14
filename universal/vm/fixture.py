"""Create an offline transaction test with a throwaway key. Run from universal/."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import tempfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from portable import archive


def build(out, source=None, upgrade=None):
    out.mkdir()
    vm = Path(__file__).resolve().parent
    shutil.copyfile(vm/'accounts-guest.sh', out/'accounts-guest.sh')
    shutil.copyfile(vm.parents[1]/'modules/quickintosh/arch-pam.py', out/'host-pam.py')
    shutil.copyfile(vm/'metrics.py', out/'metrics.py')
    release = out/'release'
    release.mkdir()
    if upgrade and not source:
        raise ValueError('--upgrade requires a previous candidate')
    if upgrade:
        shutil.copyfile(vm/'settings-guest.py', out/'settings-guest.py')
        old = json.loads((source/'payload').read_text())
        new = json.loads((upgrade/'payload').read_text())
        if old['bundle'] == new['bundle']:
            raise ValueError('A desktop upgrade requires two distinct bundles')
        for index, candidate, data in [(1, source, old), (2, upgrade, new)]:
            version = f'2026.12.13.{index}'
            path = release/version
            path.mkdir()
            for pack in (candidate/'release').glob('runtime-*.pack'):
                os.link(pack, path/pack.name)
            data.update(version=version, sequence=index)
            (release/str(index)).write_text(json.dumps(data))
    else:
        base = dict(components=[])
        if source:
            base = json.loads((source/'payload').read_text())
            for path in (source/'release').glob('runtime-*.pack'):
                os.link(path, release/path.name)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for index in (() if upgrade else (1, 2)):
            name = str(index)*32 + '-vm-probe'
            probe = root/name
            probe.mkdir()
            (probe/'version').write_text(str(index))
            item = archive(probe, root)
            item.update(pack=f'runtime-{9900+index}.pack', offset=0)
            (root/(item['sha256']+'.tar.gz')).rename(release/item['pack'])
            data = dict(base, version=f'2026.12.13.{index}', sequence=index,
                        bundle=base.get('bundle', name), components=base['components'] + [item])
            (release/str(index)).write_text(json.dumps(data))
        go = ['go', 'build', '-trimpath']
        env = dict(os.environ, CGO_ENABLED='0')
        subprocess.run(go + ['-o', out/'feed', './vm/feed'], env=env, check=True)
        key = subprocess.check_output([out/'feed', 'sign', release/'1', release/'2'], text=True).strip()
        src = Path('manifest.go').resolve()
        original = src.read_text()
        url = 'https://github.com/Quickintosh/quickintosh/releases/'
        if original.count(url) != 2:
            raise ValueError('Review feed endpoints')
        (root/src.name).write_text(original.replace(url, 'http://127.0.0.1:18714/'))
        overlay = root/'overlay.json'
        overlay.write_text(json.dumps({'Replace': {str(src): str(root/src.name)}}))
        subprocess.run(go + ['-overlay', overlay, '-ldflags', '-X main.publicKey='+key,
                             '-o', out/'installer', '.'], env=env, check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('out', type=Path)
    p.add_argument('--candidate', type=Path)
    p.add_argument('--upgrade', type=Path)
    args = p.parse_args()
    build(args.out.resolve(), args.candidate, args.upgrade)
