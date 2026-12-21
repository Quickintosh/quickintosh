"""Journal of every system change, written before the change, so uninstall can revert exactly what we did.

Entries are replayed in reverse. A file someone edited after us is never overwritten: it is reported instead.
"""
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path

BEGIN = '# BEGIN Quickintosh'
END = '# END Quickintosh'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic_write(path, data, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep the owner: a file in someone's home stays theirs, a new one takes its folder's owner.
    owner = (path if path.exists() else path.parent).stat()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
        os.fchmod(tmp.fileno(), mode)
        if os.geteuid() == 0:
            os.fchown(tmp.fileno(), owner.st_uid, owner.st_gid)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)


def strip_block(text):
    """Remove our marked block (and the newline we added before it, if any)."""
    if BEGIN not in text:
        return text
    start = text.index(BEGIN)
    stop = text.find(END, start)
    stop = len(text) if stop < 0 else text.find('\n', stop) + 1 or len(text)
    head = text[:start]
    return head + text[stop:]


class Receipt:
    def __init__(self, root=Path('/'), state='var/lib/quickintosh', run=subprocess.run):
        self.root = Path(root)
        self.dir = self.root/state
        self.path = self.dir/'receipt.json'
        self.backups = self.dir/'backup'
        self.run = run
        self.data = json.loads(self.path.read_text()) if self.path.is_file() else {'schema': 1, 'entries': []}

    def at(self, path):
        return self.root/str(path).lstrip('/')

    def save(self):
        atomic_write(self.path, json.dumps(self.data, indent=1).encode(), 0o600)

    def record(self, **entry):
        entry['time'] = int(time.time())
        self.data['entries'].append(entry)
        self.save()
        return entry

    def update(self, entry, **fields):
        """Complete an entry once its action is done (record first: a crash in between stays undoable)."""
        entry.update(fields)
        self.save()

    def drop(self, entry):
        """Forget an entry whose action turned out to change nothing."""
        self.data['entries'].remove(entry)
        self.save()

    def has(self, kind, **match):
        return any(e['kind'] == kind and all(e.get(k) == v for k, v in match.items()) for e in self.data['entries'])

    # Files ---------------------------------------------------------------
    def write_file(self, path, data, mode=0o644):
        """Create or replace a whole file. The original is kept for the revert."""
        target = self.at(path)
        if isinstance(data, str):
            data = data.encode()
        if target.is_file() and not target.is_symlink() and target.read_bytes() == data:
            if self.has('file', path=str(path)):
                return False
        original = None
        if not self.has('file', path=str(path)):
            if target.is_symlink():
                original = {'link': os.readlink(target)}
            elif target.exists():
                self.backups.mkdir(parents=True, exist_ok=True)
                saved = self.backups/(digest(str(path).encode())[:16]+'-'+target.name)
                shutil.copy2(target, saved)
                original = {'backup': '/'+str(saved.relative_to(self.root)), 'mode': target.stat().st_mode & 0o7777}
            created, parent = [], target.parent
            while not parent.exists():
                created.append('/'+str(parent.relative_to(self.root)))
                parent = parent.parent
            self.record(kind='file', path=str(path), original=original, sha256=digest(data), created_dirs=created)
        else:
            for entry in self.data['entries']:
                if entry['kind'] == 'file' and entry['path'] == str(path):
                    entry['sha256'] = digest(data)
            self.save()
        if target.is_symlink():
            target.unlink()
        atomic_write(target, data, mode)
        return True

    def append_block(self, path, text, mode=0o644):
        """Add a marked block to a shared file (nix.conf, sudoers style). Revert removes only the block."""
        target = self.at(path)
        current = target.read_text() if target.is_file() else ''
        block = f'{BEGIN}\n{text.rstrip()}\n{END}\n'
        base = strip_block(current)
        if base and not base.endswith('\n'):
            base += '\n'
        new = base + block
        if new == current:
            return False
        if not self.has('block', path=str(path)):
            self.record(kind='block', path=str(path), created=not target.exists())
        atomic_write(target, new.encode(), target.stat().st_mode & 0o7777 if target.exists() else mode)
        return True

    def remove_file(self, path):
        """Delete a file that belongs to something we remove, keeping a copy for the revert."""
        target = self.at(path)
        if not (target.exists() or target.is_symlink()):
            return False
        self.backups.mkdir(parents=True, exist_ok=True)
        if target.is_symlink():
            original = {'link': os.readlink(target)}
        else:
            saved = self.backups/(digest(str(path).encode())[:16]+'-'+target.name)
            shutil.copy2(target, saved)
            original = {'backup': '/'+str(saved.relative_to(self.root)), 'mode': target.stat().st_mode & 0o7777}
        self.record(kind='removed-file', path=str(path), original=original)
        target.unlink()
        return True

    def backup_trees(self, paths, name):
        """Archive files and folders (owners and modes kept), then delete them. Revert extracts the archive."""
        self.backups.mkdir(parents=True, exist_ok=True)
        archive = self.backups/f'{name}-{int(time.time())}.tar.gz'
        with tarfile.open(archive, 'w:gz') as tar:
            for path in paths:
                tar.add(path, arcname=str(Path(path).relative_to(self.root)))
        os.chmod(archive, 0o600)
        self.record(kind='removed-trees', archive='/'+str(archive.relative_to(self.root)),
                    paths=['/'+str(Path(p).relative_to(self.root)) for p in paths])
        for path in paths:
            path = Path(path)
            shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()

    # Everything else is recorded by the caller with record(); undo() knows how to revert each kind.
    def undo(self, handlers=None):
        """Revert in reverse order. Returns a list of human notes about what was kept and why."""
        handlers = handlers or {}
        notes = []
        remaining = []
        for entry in reversed(self.data['entries']):
            kind = entry['kind']
            try:
                if kind == 'file':
                    self._undo_file(entry, notes)
                elif kind == 'removed-file':
                    self._restore(entry['path'], entry['original'])
                elif kind == 'removed-trees':
                    with tarfile.open(self.at(entry['archive'])) as tar:
                        tar.extractall(self.root, filter='tar', numeric_owner=True)
                elif kind == 'block':
                    target = self.at(entry['path'])
                    if target.is_file():
                        text = strip_block(target.read_text())
                        if entry.get('created') and not text.strip():
                            target.unlink()
                        else:
                            atomic_write(target, text.encode(), target.stat().st_mode & 0o7777)
                elif kind in handlers:
                    handlers[kind](entry, notes)
                else:
                    raise ValueError('no handler for '+kind)
            except Exception as error:  # keep going: the rest must still be reverted
                notes.append(f'{kind} {entry.get("path") or entry.get("name") or ""}: {error}')
                remaining.append(entry)
        self.data['entries'] = list(reversed(remaining))
        if remaining:
            self.save()
        else:
            self.path.unlink(missing_ok=True)
            shutil.rmtree(self.backups, ignore_errors=True)
            (self.dir/'uninstalling').unlink(missing_ok=True)
            try:
                self.dir.rmdir()
            except OSError:
                pass
        return notes

    def _undo_file(self, entry, notes):
        target = self.at(entry['path'])
        if target.is_file() and not target.is_symlink() and digest(target.read_bytes()) != entry['sha256']:
            notes.append(f'kept {entry["path"]}: changed after install')
            return
        target.unlink(missing_ok=True)
        self._restore(entry['path'], entry['original'])
        for directory in entry.get('created_dirs', []):  # innermost first
            try:
                self.at(directory).rmdir()
            except OSError:
                break

    def _restore(self, path, original):
        if not original:
            return
        target = self.at(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        if 'link' in original:
            if target.is_symlink() or target.exists():
                target.unlink()
            target.symlink_to(original['link'])
        else:
            shutil.copy2(self.at(original['backup']), target)
            os.chmod(target, original.get('mode', 0o644))
