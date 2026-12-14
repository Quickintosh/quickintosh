"""Fetch a pinned disk image, verify before any use by QEMU."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess

IMAGES = json.loads(Path(__file__).with_name('images.json').read_text())


def image(name, cache):
    spec = IMAGES[name]
    algo = 'sha512' if 'sha512' in spec else 'sha256'
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / Path(spec['url']).name
    partial = path.with_suffix(path.suffix + '.part')
    with path.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not path.exists():
            throttle = ['--limit-rate', os.environ['QI_IMAGE_RATE']] if os.getenv('QI_IMAGE_RATE') else []
            subprocess.run(['curl', *throttle, '--proto', '=https', '--proto-redir', '=https',
                            '--retry', '3', '--max-time', '1800', '-fsSL', '-C', '-',
                            '-o', str(partial), spec['url']], check=True)
        source = path if path.exists() else partial
        with source.open('rb') as stream:
            if hashlib.file_digest(stream, algo).hexdigest() != spec[algo]:
                if source == partial:
                    source.unlink()
                raise ValueError(f'{source}: {algo} mismatch')
        if source == partial:
            partial.replace(path)
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('distro', choices=IMAGES)
    parser.add_argument('cache', type=Path)
    args = parser.parse_args()
    print(image(args.distro, args.cache))
