"""Fetch the same pinned build as spicetify.nix after explicit opt-in."""
import fcntl
import hashlib
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

VERSION = '2.46.7'
URL = f'https://github.com/spicetify/cli/releases/download/v{VERSION}/spicetify-{VERSION}-linux-amd64.tar.gz'
SHA256 = 'be73b8c82c445f0d5425ef6044d5d46330fb7a3413d81031225c71bba55bb3e2'


def ensure(home):
    root = Path(home)/'.local/share/quickintosh/integrations/spicetify'
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    destination = root/VERSION
    with (root/'install.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if (destination/'spicetify').is_file() and (destination/'jsHelper').is_dir():
            return destination/'spicetify'
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            archive = Path(tmp)/'release.tar.gz'
            subprocess.run(['curl', '--proto', '=https', '--proto-redir', '=https',
                            '-fsSL', '--retry', '2', '--max-time', '120', '-o', archive, URL],
                           check=True, timeout=380)
            with archive.open('rb') as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != SHA256:
                    raise ValueError('Spicetify archive integrity check failed')
            stage = Path(tmp)/'app'
            with tarfile.open(archive) as package:
                package.extractall(stage, filter='data')
            (stage/'spicetify').chmod(0o700)
            if destination.exists():
                shutil.rmtree(destination)
            stage.rename(destination)
    return destination/'spicetify'
