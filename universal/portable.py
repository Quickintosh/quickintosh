"""Build-time only. Preserve ELF offsets, absolute links and Nix path identities."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import re
import subprocess
import tarfile
import tempfile

STORE = '/nix/store'
PREFIX = '/opt/qi-rt'
assert len(STORE) == len(PREFIX)


def relocate(path, target):
    if path.is_symlink():
        target.symlink_to(os.readlink(path).replace(STORE+'/', PREFIX+'/'))
    elif path.is_dir():
        target.mkdir()
        for child in sorted(path.iterdir()):
            relocate(child, target / child.name)
        target.chmod(0o755)
    elif path.is_file():
        with path.open('rb') as source, target.open('xb') as dest:
            rest = b''
            while block := source.read(2**20):
                data = (rest + block).replace(b'/nix/store/', b'/opt/qi-rt/')
                dest.write(data[:-10])
                rest = data[-10:]
            dest.write(rest)
        target.chmod(0o755 if path.stat().st_mode & 0o111 else 0o644)
    else:
        raise ValueError(path)


def closure(roots):
    # Query the builder's store. An immutable SQLite view can miss fresh
    # derivations still held in the daemon's WAL.
    cmd = ['nix-store', '-qR', *roots]
    return sorted(map(Path, subprocess.check_output(cmd, text=True).splitlines()))


def inventory(path):
    digest = hashlib.sha256()
    size = 0

    def visit(entry):
        nonlocal size
        info = entry.lstat()
        if entry.is_symlink():
            value = os.readlink(entry)
        elif entry.is_dir():
            value = 'dir'
        else:
            size += info.st_size
            with entry.open('rb') as stream:
                value = hashlib.file_digest(stream, 'sha256').hexdigest()
        rel = entry.relative_to(path)
        digest.update(os.fsencode(f'{rel}\0{stat.S_IMODE(info.st_mode):o}\0{value}\0'))
        if value == 'dir' and stat.S_ISDIR(info.st_mode):
            for child in sorted(entry.iterdir(), key=os.fsencode):
                visit(child)

    visit(path)
    return dict(expanded=size, tree=digest.hexdigest())


def archive(path, output):
    def normalize(info):
        info.uid = info.gid = info.mtime = 0
        info.uname = info.gname = ''
        return info
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        filename = Path(tmp) / 'component.tar.gz'
        with filename.open('wb') as stream:
            import gzip
            with gzip.GzipFile('', 'wb', 4, stream, mtime=0) as gz:
                with tarfile.open(fileobj=gz, mode='w|') as tar:
                    tar.add(path, path.name, filter=normalize)
        with filename.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        size = filename.stat().st_size
        filename.replace(output / (digest+'.tar.gz'))
        return dict(name=path.name, sha256=digest, size=size, **inventory(path))


def reuse(target, output, base, previous):
    # Reuse only an exact tree and a complete archive with the recorded digest.
    # Never use a cache entry to choose the source tree or install destination.
    item = previous.get(target.name)
    if not item or not re.fullmatch(r'[a-f0-9]{64}', item.get('sha256', '')):
        return None
    cached = base/(item['sha256']+'.tar.gz')
    if cached.is_symlink() or not cached.is_file() or cached.stat().st_size != item.get('size'):
        return None
    actual = inventory(target)
    if any(actual[k] != item.get(k) for k in actual):
        return None
    with cached.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != item['sha256']:
            return None
    dest = output/cached.name
    if dest != cached:
        try:
            os.link(cached, dest)
        except OSError:
            return None
    return dict(name=target.name, sha256=item['sha256'], size=cached.stat().st_size, **actual)


def checkpoint(directory, record):
    metadata = directory/(record['name'][:32]+'.json')
    with tempfile.NamedTemporaryFile('w', dir=directory, delete=False) as stream:
        json.dump(record, stream)
        stream.flush()
        os.fsync(stream.fileno())
    Path(stream.name).replace(metadata)


def resume_component(target, output, records):
    metadata = records/(target.name[:32]+'.json')
    try:
        item = json.loads(metadata.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    if item.get('name') != target.name or not os.path.lexists(target):
        return None
    return reuse(target, output, output, {target.name: item})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', type=Path)
    parser.add_argument('roots', nargs='+', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--reuse', type=Path, help='trusted previous components directory')
    parser.add_argument('--resume', action='store_true', help='resume a trusted local build of the same closure')
    args = parser.parse_args()
    if args.resume and not args.output:
        parser.error('--resume requires --output')
    previous = {}
    if args.reuse:
        if not args.output:
            parser.error('--reuse requires --output')
        previous = {item['name']: item for item in json.loads((args.reuse/'components.json').read_text())}
    paths = closure(args.roots)
    args.stage.mkdir(parents=True, exist_ok=args.resume)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
        records = args.output/'.progress'
        records.mkdir(exist_ok=args.resume)
        inputs = records/'closure'
        names = '\n'.join(p.name for p in paths)
        if inputs.exists() and inputs.read_text() != names:
            parser.error('the interrupted build used a different closure')
        if not inputs.exists():
            inputs.write_text(names)
        allowed = set(names.splitlines())
        if args.resume and any(p.name not in allowed for p in args.stage.iterdir()):
            parser.error('unexpected entries in stage')
    components = []
    for path in paths:
        target = args.stage / path.name
        if args.resume:
            existing = resume_component(target, args.output, records)
            if existing:
                components.append(existing)
                continue
            if os.path.lexists(target):
                # Quarantine interrupted trees. Do not destroy user files.
                recovery = Path(tempfile.mkdtemp(prefix='interrupted-', dir=args.stage.parent))
                target.rename(recovery/target.name)
        relocate(path, target)
        if args.output:
            existing = reuse(target, args.output, args.reuse, previous)
            components.append(existing or archive(target, args.output))
            checkpoint(records, components[-1])
            if len(components) % 100 == 0:
                print(f'{len(components)} components processed', flush=True)
    if args.output:
        pending = records/'complete'
        pending.write_text(json.dumps(components, indent=2))
        pending.replace(args.output/'components.json')


if __name__ == '__main__':
    main()
