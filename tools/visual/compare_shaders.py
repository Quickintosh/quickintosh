"""Compare packaged Qt shaders from two builds with the same Qt toolchain."""
import argparse
import hashlib
import json
from pathlib import Path


def manifest(source):
    if not (source / 'shell.qml').is_file():
        raise ValueError(f'Expected an assembled shell in {source}')
    shaders = {str(path.relative_to(source)): hashlib.sha256(path.read_bytes()).hexdigest()
               for path in sorted(source.rglob('*.qsb'))}
    if not shaders:
        raise ValueError(f'No compiled shaders in {source}')
    return shaders


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    if args.reference.samefile(args.candidate):
        parser.error('Pass two separate builds')
    before, after = manifest(args.reference), manifest(args.candidate)
    changes = {name: {'before': before.get(name), 'after': after.get(name)}
               for name in sorted(before.keys() | after.keys()) if before.get(name) != after.get(name)}
    if changes:
        raise SystemExit(json.dumps(changes, indent=2))
    print(f'{len(after)} byte-identical shaders')


if __name__ == '__main__':
    main()
