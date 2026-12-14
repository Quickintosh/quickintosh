"""Assemble two local VM builds sharing trusted packs from the same Nix store.

Only for isolated validation. Compact the common ranges once, then attach
version-specific components without including unrelated base data.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pack import pack
from portable import archive, closure, relocate


def pair(base, bundles, output):
    if bundles[0] == bundles[1]:
        raise ValueError('Distinct desktop builds required')
    original = json.loads((base/'payload').read_text())
    shared = {item['name']: item for item in original['components']}
    output.mkdir()
    inputs = [closure([bundle]) for bundle in bundles]
    common = {p.name for p in inputs[0]} & {p.name for p in inputs[1]}
    compact = output/'shared'
    compact.mkdir()
    reused = []
    for item in shared.values():
        if item['name'] not in common:
            continue
        path = item['pack']
        if not path.startswith('runtime-') or Path(path).name != path:
            raise ValueError('Invalid base pack')
        with (base/'release'/path).open('rb') as stream, (compact/path).open('ab') as dest:
            stream.seek(item['offset'])
            digest = hashlib.sha256()
            left = item['size']
            offset = dest.tell()
            while left:
                chunk = stream.read(min(left, 1024*1024))
                if not chunk:
                    raise ValueError('Truncated base pack')
                left -= len(chunk)
                digest.update(chunk)
                dest.write(chunk)
            if digest.hexdigest() != item['sha256']:
                raise ValueError('Base digest mismatch: '+item['name'])
            reused.append(dict(item, offset=offset))
    for number, (bundle, sources) in enumerate(zip(bundles, inputs), 1):
        root = output/str(number)
        changes = root/'components'
        changes.mkdir(parents=True)
        fresh = []
        for path in sources:
            if path.name not in common or path.name not in shared:
                target = root/path.name
                relocate(path, target)
                fresh.append(archive(target, changes))
        (changes/'components.json').write_text(json.dumps(fresh))
        release = root/'release'
        changed = pack(changes, release)
        # Reserve an independent pack range in each version directory.
        for name in sorted({item['pack'] for item in changed}):
            new = f'runtime-{8000+int(name[8:12]):04d}.pack'
            (release/name).rename(release/new)
            for item in changed:
                if item['pack'] == name:
                    item['pack'] = new
        for name in sorted({item['pack'] for item in reused}):
            os.link(compact/name, release/name)
        data = dict(bundle=bundle.name, components=reused+changed,
                    notes='Quickintosh desktop validation build',
                    sequence=number, version=f'2026.12.13.{number}')
        (root/'payload').write_text(json.dumps(data))
        print(bundle.name, len(reused), 'reused,', len(changed), 'new', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('base', type=Path)
    parser.add_argument('bundles', type=Path, nargs=2)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    pair(args.base, [p.resolve(strict=True) for p in args.bundles], args.output)
