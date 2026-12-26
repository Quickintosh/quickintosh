"""Rosa's numeric IDs map to stable calendar IDs. No second mutable task list."""

import datetime as dt
import json
from pathlib import Path
import sqlite3
import uuid
from calendar_store import text


def initialize(store, source=None):
    source = source or Path.home() / ".config/quickintosh/rosa/reminders.json"
    db = store.db
    db.executescript("""
        CREATE TABLE IF NOT EXISTS rosa_ids(id INTEGER PRIMARY KEY AUTOINCREMENT,entry TEXT UNIQUE NOT NULL REFERENCES entries(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS delivered(item TEXT PRIMARY KEY,occurrence TEXT);
        CREATE TABLE IF NOT EXISTS imports(source TEXT PRIMARY KEY);
    """)
    if (
        not source.exists()
        or db.execute("SELECT 1 FROM imports WHERE source='rosa'").fetchone()
    ):
        return
    raw = source.read_bytes()
    rows = json.loads(json.loads(raw)["list"])
    if not isinstance(rows, list):
        raise ValueError("Invalid reminders")
    backup = store.root / "rosa-before-import"
    backup.mkdir(mode=0o700, exist_ok=True)
    for name in ["reminders.json", "calendar.sqlite"]:
        if (backup / name).exists():
            continue
        candidate = backup / str(uuid.uuid4())
        if name.endswith("json"):
            candidate.write_bytes(raw)
        else:
            copy = sqlite3.connect(candidate)
            try:
                db.backup(copy)
            finally:
                copy.close()
        candidate.replace(backup / name)
    with db:
        if not db.execute("INSERT OR IGNORE INTO imports VALUES('rosa')").rowcount:
            return
        for r in rows:
            numeric = r["id"]
            if type(numeric) != int or numeric <= 0:
                raise ValueError("Invalid ID")
            add(db, r, numeric)


def add(db, r, numeric=None):
    identifier = str(uuid.uuid4())
    when = dt.datetime.fromtimestamp(r["at"] / 1000).replace(second=0, microsecond=0)
    date = when.date().isoformat()
    clock = when.strftime("%H:%M")
    db.execute(
        """INSERT INTO entries(id,list_id,kind,title,day,time,end_day,end_time,all_day,completed)
        VALUES(?,'personal','task',?,?,?,?,?,0,?)""",
        (
            identifier,
            text(r["title"], 500, True),
            date,
            clock,
            date,
            clock,
            int(bool(r.get("done"))),
        ),
    )
    db.execute("INSERT INTO rosa_ids(id,entry) VALUES(?,?)", (numeric, identifier))
    if r.get("fired"):
        db.execute("INSERT INTO delivered VALUES(?,?)", (identifier, when.isoformat()))


def snapshot(db):
    with db:
        db.execute(
            "INSERT OR IGNORE INTO rosa_ids(entry) SELECT id FROM entries WHERE kind='task' AND id NOT IN (SELECT entry FROM rosa_ids)"
        )
    rows = []
    for r in db.execute("""SELECT e.*,m.id AS numeric,d.occurrence FROM entries e JOIN rosa_ids m ON e.id=m.entry
        LEFT JOIN delivered d ON d.item=e.id WHERE e.kind='task' ORDER BY day,time"""):
        when = dt.datetime.fromisoformat(
            r["day"] + "T" + ("09:00" if r["all_day"] else r["time"])
        )
        rows.append(
            dict(
                id=r["numeric"],
                title=r["title"],
                at=int(when.timestamp() * 1000),
                revision=r["revision"],
                done=bool(r["completed"]),
                fired=when.isoformat() == r["occurrence"],
            )
        )
    return rows


def apply(db, request):
    with db:
        op = request["action"]
        if op == "add":
            return add(db, request)
        params = (request["id"], request["revision"])
        condition = " WHERE id=(SELECT entry FROM rosa_ids WHERE id=?) AND revision=? AND kind='task'"
        if op == "remove":
            cursor = db.execute("DELETE FROM entries" + condition, params)
        elif op == "done":
            cursor = db.execute(
                "UPDATE entries SET completed=?,revision=revision+1" + condition,
                (int(request["done"]), *params),
            )
        elif op == "snooze":
            when = dt.datetime.fromtimestamp(request["at"] / 1000)
            date = when.date().isoformat()
            cursor = db.execute(
                "UPDATE entries SET day=?,end_day=?,time=?,all_day=0,completed=0,revision=revision+1"
                + condition,
                (date, date, when.strftime("%H:%M"), *params),
            )
        else:
            raise ValueError("Unknown action")
        if not cursor.rowcount:
            raise ValueError("Task was changed elsewhere")
