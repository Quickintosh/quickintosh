"""Local break scheduler. Counts are acknowledgements, never inferred hydration.

Only active, unlocked seconds advance reminders. Calls hold reminders until two
minutes after capture ends. A suspended process cannot accrue missed breaks.
"""
from datetime import date, datetime, timedelta
import json
import math
import os
from pathlib import Path
import tempfile
import time

KINDS = ('eyes', 'stretch', 'water')
INTERVALS = dict(eyes=20, stretch=60, water=90)
GOALS = dict(eyes=6, stretch=3, water=6)


class Breather:
    def __init__(self, root):
        self.path = Path(root) / 'breaks.json'
        try:
            value = json.loads(self.path.read_text())
            self.saved = value if isinstance(value, dict) else {}
        except (OSError, ValueError):
            self.saved = {}
        self.history = {}
        history = self.saved.get('history', {})
        for day, row in (history.items() if isinstance(history, dict) else []):
            try:
                date.fromisoformat(day)
                counts = {key: max(0, min(100, int(row.get(key, 0)))) for key in KINDS}
            except (ValueError, TypeError, AttributeError, OverflowError):
                continue
            self.history[day] = counts
        self.remaining = {}
        self.last = None
        self.was_blocked = False
        self.call_until = 0
        self.idle_since = None
        self.idle_credited = set()
        self.pending = ''
        self.pending_since = 0
        self.day = ''
        self.preferences = {}

    def save(self):
        self.saved['history'] = dict(sorted(self.history.items())[-370:])
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, name = tempfile.mkstemp(dir=self.path.parent, prefix='.breaks-')
        try:
            with os.fdopen(fd, 'w') as stream:
                json.dump(self.saved, stream)
            Path(name).replace(self.path)
        finally:
            Path(name).unlink(missing_ok=True)

    def interval(self, key):
        return max(5, min(240, int(self.preferences.get(key + 'Minutes', INTERVALS[key])))) * 60

    def goals(self):
        return {key: max(1, min(20, int(self.preferences.get(key + 'Goal', GOALS[key])))) for key in KINDS}

    def credit(self, key, now):
        row = self.history.setdefault(self.day, dict.fromkeys(KINDS, 0))
        row[key] = min(100, row[key] + 1)
        self.remaining[key] = self.interval(key)
        if self.pending == key:
            self.pending = ''
        self.save()

    def handle(self, event, preferences, now=None):
        now = time.time() if now is None else now
        today = datetime.fromtimestamp(now).date()
        self.day = today.isoformat()
        self.preferences = preferences
        for key in KINDS:
            self.remaining[key] = min(self.remaining.get(key, self.interval(key)), self.interval(key))
        elapsed = 0 if self.last is None else max(0, now - self.last)
        # Resume after sleep with no elapsed countdown or accidental completion.
        if elapsed > 45:
            elapsed = 0
            self.idle_since = None
            self.idle_credited.clear()
            self.pending = ''
        self.last = now
        capturing = event.get('capturing') is True
        locked = event.get('locked') is True
        if capturing:
            self.call_until = now + 120
        blocked = locked or capturing or now < self.call_until or preferences.get('breaksEnabled') is not True
        paused_until = self.saved.get('pausedUntil', 0)
        if not isinstance(paused_until, (int, float)) or not math.isfinite(paused_until):
            paused_until = 0
        action = event.get('operation', 'tick')
        blocked = blocked or (now < paused_until and action != 'resume') or event.get('quiet') is True
        if action == 'pause':
            self.saved['pausedUntil'] = now + 3600
            blocked = True
            self.pending = ''
            self.save()
        elif action == 'resume':
            self.saved['pausedUntil'] = 0
            self.save()
        elif action == 'start' and event.get('kind') in KINDS and not blocked:
            self.pending = event['kind']
            self.pending_since = now
        elif action == 'done' and event.get('kind') in KINDS and not blocked:
            key = event['kind']
            # An eye reminder includes an actual twenty-second rest countdown.
            if key != 'eyes' or (self.pending == key and now - self.pending_since >= 20):
                self.credit(key, now)
        elif action == 'later' and self.pending:
            self.remaining[self.pending] = 300
            self.pending = ''
        idle = event.get('idle') is True
        if blocked:
            self.pending = ''
            self.idle_since = None
            self.idle_credited.clear()
        elif idle:
            if self.idle_since is None:
                self.idle_since = now
            for key, duration in [('eyes', 20), ('stretch', 180)]:
                if now - self.idle_since >= duration and key not in self.idle_credited:
                    self.credit(key, now)
                    self.idle_credited.add(key)
        else:
            self.idle_since = None
            self.idle_credited.clear()
            if not self.was_blocked:
                self.remaining = {key: max(0, value - elapsed) for key, value in self.remaining.items()}
            if not self.pending:
                self.pending = next((key for key in KINDS if self.remaining[key] <= 0), '')
                if self.pending:
                    self.pending_since = now
        self.was_blocked = blocked
        goals = self.goals()
        counts = self.history.get(self.day, dict.fromkeys(KINDS, 0))
        def reached(day):
            row = self.history.get(day.isoformat(), {})
            return all(row.get(key, 0) >= math.ceil(goals[key] / 2) for key in KINDS)
        streak, grace_weeks = 0, set()
        cursor = today if reached(today) else today - timedelta(days=1)
        for _ in range(370):
            if reached(cursor):
                streak += 1
            else:
                week = cursor.isocalendar()[:2]
                if week in grace_weeks or not reached(cursor - timedelta(days=1)):
                    break
                grace_weeks.add(week)
            cursor -= timedelta(days=1)
        monday = today - timedelta(days=today.weekday())
        previous = [(monday - timedelta(days=i)).isoformat() for i in range(1, 8)]
        week_counts = {key: sum(self.history.get(day, {}).get(key, 0) for day in previous) for key in KINDS}
        week = []
        for offset in range(6, -1, -1):
            day = today - timedelta(days=offset)
            row = self.history.get(day.isoformat(), {})
            week.append(dict(day=day.isoformat(), progress=sum(min(1, row.get(key, 0) / goals[key]) for key in KINDS) / 3))
        return dict(type='breather', day=self.day, counts=counts, goals=goals,
                    remaining=self.remaining, pending=self.pending, blocked=blocked,
                    eyeSeconds=max(0, math.ceil(20 - (now - self.pending_since))) if self.pending == 'eyes' else 0,
                    pausedUntil=self.saved.get('pausedUntil', 0), streak=streak, week=week,
                    lastWeek=week_counts if today.weekday() == 0 else {})
