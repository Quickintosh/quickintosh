"""Build bounded release assets containing individually hashed gzip members."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

LIMIT = 1800 * 1024 * 1024


def pack(source, destination):
    components = json.loads((source / 'components.json').read_text())
    destination.mkdir(parents=True, exist_ok=True)
    stream = None
    index = 0
    try:
        for item in components:
            size = item['size']
            if not 0 < size <= LIMIT:
                raise ValueError(f"Split oversized component {item['name']} before release")
            if stream is None or stream.tell() + size > LIMIT:
                if stream:
                    stream.close()
                index += 1
                if index > 950:
                    raise ValueError('Too many release assets')
                stream = (destination / f'runtime-{index:04d}.pack').open('xb')
            item.update(pack=Path(stream.name).name, offset=stream.tell())
            with (source / (item['sha256'] + '.tar.gz')).open('rb') as archive:
                if hashlib.file_digest(archive, 'sha256').hexdigest() != item['sha256']:
                    raise ValueError(item['name'])
                archive.seek(0)
                shutil.copyfileobj(archive, stream)
            if stream.tell() != item['offset'] + size:
                raise ValueError(item['name'])
    finally:
        if stream:
            stream.close()
    return components


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('version')
    parser.add_argument('sequence', type=int)
    parser.add_argument('commit')
    parser.add_argument('notes', type=Path)
    args = parser.parse_args()
    print(json.dumps(dict(bundle=args.bundle.name, version=args.version, sequence=args.sequence,
                          commit=args.commit, notes=args.notes.read_text(),
                          components=pack(args.source, args.destination))))
