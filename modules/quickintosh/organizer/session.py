"""Background delivery for the lifetime of the Quickintosh shell."""

from i18n import tr
import datetime as dt
import subprocess
import time
import threading
import logging
import html
import post
import reminders
import json
import sys
import queue


def notify(title, body):
    app_id = {tr("Reminders"): "Reminders", tr("Calendar"): "Calendar", "Mail": "Mail"}[title]
    subprocess.run(
        [
            "notify-send",
            "--app-name=Quickintosh",
            "--hint=string:desktop-entry:org.quickintosh." + app_id,
            "--",
            title,
            html.escape(body),
        ],
        timeout=8,
        check=True,
    )


def alarms(store, now, ring=None):
    with store.db:
        store.db.execute(
            "CREATE TABLE IF NOT EXISTS delivered(item TEXT PRIMARY KEY,occurrence TEXT)"
        )
        entries = store.handle({})["entries"]
        for e in entries:
            if e["completed"]:
                continue
            at = dt.datetime.fromisoformat(
                e["day"]
                + "T"
                + ("09:00" if e.get("all_day") else e.get("time") or "09:00")
            )
            minutes = e.get("details", {}).get("alertMinutes", 0)
            if minutes < 0:
                continue
            at -= dt.timedelta(minutes=minutes)
            if not dt.timedelta() <= now - at < dt.timedelta(minutes=30):
                continue
            key = e["id"], at.isoformat()
            if store.db.execute(
                "SELECT 1 FROM delivered WHERE item=? AND occurrence=?", key
            ).fetchone():
                continue
            if ring and e["kind"] == "task" and not e.get("external"):
                ring(e["id"])
            else:
                notify(tr("Reminders") if e["kind"] == "task" else tr("Calendar"), e["title"])
            store.db.execute("INSERT OR REPLACE INTO delivered VALUES(?,?)", key)


def poll():
    while True:
        with post.db() as db:
            for account in post.accounts(active=True):

                def keys():
                    return set(
                        map(
                            tuple,
                            db.execute(
                                "SELECT validity,uid FROM messages WHERE folder='INBOX' AND address=?",
                                (account["address"],),
                            ),
                        )
                    )

                try:
                    before = keys()
                    post.refresh(account, "INBOX")
                    new = keys() - before
                    if before and new:
                        notify("Mail", tr("New messages: %1").replace("%1", str(len(new))))
                except Exception as error:
                    logging.warning("Mail: %s", type(error).__name__)
        time.sleep(300)


def main(store):
    requests = queue.Queue()

    def input_loop():
        for line in sys.stdin:
            requests.put(line)
        requests.put(None)

    def emit(**message):
        print(json.dumps(message, ensure_ascii=False), flush=True)

    try:
        reminders.initialize(store)
    except Exception as error:
        logging.warning("Legacy reminders retained: %s", type(error).__name__)
    threading.Thread(target=poll, daemon=True).start()
    threading.Thread(target=input_loop, daemon=True).start()
    version = None
    island = False
    next_check = 0
    unread = None
    while True:
        try:
            line = requests.get(timeout=2)
            if line is None:
                return
            request = json.loads(line)
            if "island" in request:
                island = request["island"]
            else:
                reminders.apply(store.db, request)
            version = None
        except queue.Empty:
            pass
        except Exception as error:
            emit(error=type(error).__name__)
            version = None
        try:
            count = post.unread()
            if count != unread:
                emit(unread=count)
                unread = count
        except Exception as error:
            logging.warning("Unread count: %s", type(error).__name__)
        try:
            current = store.db.execute("PRAGMA data_version").fetchone()[0]
            due = []
            if time.monotonic() >= next_check:
                alarms(store, dt.datetime.now(), due.append if island else None)
                next_check = time.monotonic() + 15
                version = None
            if current != version:
                rows = reminders.snapshot(store.db)
                ids = [
                    store.db.execute(
                        "SELECT id FROM rosa_ids WHERE entry=?", (identifier,)
                    ).fetchone()
                    for identifier in due
                ]
                emit(items=rows, due=[r[0] for r in ids if r])
                version = current
        except Exception as error:
            logging.warning("Calendar: %s", type(error).__name__)
