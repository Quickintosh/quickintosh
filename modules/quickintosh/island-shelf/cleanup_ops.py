"""Reviewed, bounded cleanup of rebuildable user data. Never permanently delete."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import stat
import subprocess
import time


class CleanupOperations:
    def cleanup_roots(self):
        home = Path.home().resolve()
        result = {}
        for scope, value in (
            ('cache', os.environ.get('XDG_CACHE_HOME', str(home / '.cache'))),
            ('logs', str(Path(os.environ.get('XDG_STATE_HOME', str(home / '.local/state'))) / 'logs')),
        ):
            path = Path(value)
            # Do not follow redirected or symlinked roots, including ancestors.
            if not path.is_absolute() or not path.is_relative_to(home) or path == home:
                continue
            if any(part.is_symlink() for part in [path, *path.parents] if part.is_relative_to(home)):
                continue
            if path.is_dir():
                result[scope] = path
        return result

    def cleanup_snapshot(self, path, deadline):
        """A complete metadata inventory, or no eligible item at all."""
        digest = hashlib.sha256()
        size = 0
        count = 0
        newest = 0
        stack = [path]
        while stack:
            current = stack.pop()
            info = current.lstat()
            if stat.S_ISLNK(info.st_mode) or not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
                raise ValueError('Linked or special files are not eligible for cleanup')
            count += 1
            newest = max(newest, info.st_mtime)
            if count > 20000 or time.monotonic() > deadline:
                raise ValueError('Directory is too large to review in this pass')
            digest.update(json.dumps([str(current.relative_to(path)), info.st_dev, info.st_ino,
                                      info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns]).encode())
            if stat.S_ISDIR(info.st_mode):
                with os.scandir(current) as entries:
                    for entry in entries:
                        stack.append(Path(entry.path))
                        if len(stack) + count > 20000:
                            raise ValueError('Directory is too large to review in this pass')
                stack.sort(reverse=True)
            else:
                size += info.st_size
        return dict(size=size, revision=digest.hexdigest(), files=count, newest=newest)

    def cleanup_schedule(self, event):
        target = self.root / 'cleanup-schedule.json'
        if 'enabled' not in event:
            try:
                state = json.loads(target.read_text())
            except (OSError, ValueError):
                state = dict(enabled=False, paths=[], next=0)
            return dict(type='cleanupSchedule', **state)
        if event['enabled'] is not True:
            state = dict(enabled=False, paths=[], next=0)
        else:
            if event.get('confirmed') is not True:
                raise ValueError('Confirm scheduled cleanup of reviewed locations')
            review = json.loads((self.root / 'cleanup-review.json').read_text())
            if event.get('token') != review['token'] or not 0 <= time.time()-review['created'] <= 900:
                raise ValueError('Review locations again before scheduling')
            known = {row['path']: row for row in review['items']}
            paths = event.get('paths', [])
            if not isinstance(paths, list) or not paths or len(paths)>256:
                raise ValueError('Select reviewed locations')
            roots = self.cleanup_roots()
            approvals = []
            for value in dict.fromkeys(paths):
                row = known.get(value)
                path = Path(value)
                if not row or path.parent != roots.get(row['scope']) or path.is_symlink():
                    raise ValueError('Choose reviewed cache or log locations')
                info = path.lstat()
                approvals.append(dict(path=value, scope=row['scope'], device=info.st_dev, inode=info.st_ino))
            state = dict(enabled=True, paths=approvals, next=time.time()+7*86400)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        import tempfile
        fd, temporary = tempfile.mkstemp(dir=self.root, prefix='.cleanup-schedule-')
        try:
            with os.fdopen(fd, 'w') as stream:json.dump(state, stream)
            Path(temporary).replace(target)
        finally:Path(temporary).unlink(missing_ok=True)
        return dict(type='cleanupSchedule', **state)

    def cleanup_tick(self, now=None):
        now = time.time() if now is None else now
        state = self.cleanup_schedule({})
        if not state['enabled'] or now < state['next']:
            return state
        roots = self.cleanup_roots()
        moved, skipped, failed = [], [], []
        for row in state['paths']:
            path = Path(row['path'])
            try:
                if path.parent != roots.get(row['scope']):raise ValueError('Root changed')
                info = path.lstat()
                if (info.st_dev, info.st_ino) != (row['device'], row['inode']):raise ValueError('Location replaced')
                snapshot = self.cleanup_snapshot(path, time.monotonic()+2)
                if snapshot['newest'] > now-7*86400:raise ValueError('Recently used')
                subprocess.run(['gio','trash','--',str(path)],capture_output=True,check=True,timeout=20)
                moved.append(str(path))
            except (OSError, ValueError):skipped.append(str(path))
            except subprocess.SubprocessError:failed.append(str(path))
        # Keep only reviewed locations not yet moved; never include new folders.
        state['paths'] = [row for row in state['paths'] if row['path'] not in moved]
        state.update(next=now+7*86400, last=dict(at=now,moved=moved,skipped=skipped,failed=failed))
        state.pop('type', None)
        target = self.root/'cleanup-schedule.json'
        import tempfile
        fd, temporary = tempfile.mkstemp(dir=self.root, prefix='.cleanup-schedule-')
        try:
            with os.fdopen(fd,'w') as stream:json.dump(state,stream)
            Path(temporary).replace(target)
        finally:Path(temporary).unlink(missing_ok=True)
        return dict(type='cleanupSchedule', **state)

    def cleanup_review(self, event):
        scopes = event.get('scopes', ['cache', 'logs'])
        if not isinstance(scopes, list) or any(scope not in ('cache', 'logs') for scope in scopes):
            raise ValueError('Choose caches or logs')
        rows = []
        skipped = 0
        deadline = time.monotonic() + 4
        for scope, root in self.cleanup_roots().items():
            if scope not in scopes:
                continue
            with os.scandir(root) as entries:
                for entry in entries:
                    if len(rows) + skipped >= 256 or time.monotonic() > deadline:
                        skipped += 1
                        break
                    path = Path(entry.path)
                    try:
                        snapshot = self.cleanup_snapshot(path, deadline)
                    except (OSError, ValueError):
                        skipped += 1
                        continue
                    rows.append(dict(path=str(path), scope=scope, **snapshot))
        token = secrets.token_hex(24)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        record = dict(token=token, created=time.time(), items=rows)
        target = self.root / 'cleanup-review.json'
        # Shared across the review and apply worker processes, private and atomic.
        import tempfile
        fd, temporary = tempfile.mkstemp(dir=self.root, prefix='.cleanup-review-')
        try:
            with os.fdopen(fd, 'w') as stream:
                json.dump(record, stream)
            Path(temporary).replace(target)
        finally:
            Path(temporary).unlink(missing_ok=True)
        return dict(type='cleanupReview', token=token, items=rows, skipped=skipped)

    def cleanup_apply(self, event):
        if event.get('confirmed') is not True:
            raise ValueError('Review and confirm the selected items first')
        target = self.root / 'cleanup-review.json'
        record = json.loads(target.read_text())
        if not secrets.compare_digest(str(event.get('token', '')), str(record['token'])):
            raise ValueError('This cleanup review is no longer current')
        if not 0 <= time.time() - record['created'] <= 900:
            raise ValueError('Review these files again before cleaning')
        paths = event.get('paths', [])
        if not isinstance(paths, list) or not paths or len(paths) > 256 or any(not isinstance(p, str) for p in paths):
            raise ValueError('Choose reviewed items')
        known = {row['path']: row for row in record['items']}
        roots = self.cleanup_roots()
        deadline = time.monotonic() + 5
        selected = []
        # Validate the entire selection before moving the first item.
        for value in dict.fromkeys(paths):
            row = known.get(value)
            path = Path(value)
            if not row or path.parent != roots.get(row['scope']):
                raise ValueError('Choose files from the current cleanup review')
            if self.cleanup_snapshot(path, deadline)['revision'] != row['revision']:
                raise ValueError('Files changed since review; refresh before cleaning')
            selected.append(value)
        target.unlink()  # Consume approval even if a later filesystem operation fails.
        moved = []
        errors = []
        for value in selected:
            try:
                subprocess.run(['gio', 'trash', '--', value], capture_output=True,
                               check=True, timeout=20)
                moved.append(value)
            except (OSError, subprocess.SubprocessError):
                errors.append(value)
        return dict(type='cleanupDone', moved=moved, failed=errors)
