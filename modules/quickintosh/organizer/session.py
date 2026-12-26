"""Background delivery for the lifetime of the Quickintosh shell."""

import datetime as dt
import subprocess
import time
import threading
import logging
import html
import post


def notify(title, body):
    subprocess.run(
        ["notify-send", "--app-name=Quickintosh", "--", title, html.escape(body)],
        timeout=8,
        check=True,
    )


def alarms(store, now):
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
            if not dt.timedelta() <= now - at < dt.timedelta(minutes=30):
                continue
            key = e["id"], at.isoformat()
            if store.db.execute(
                "SELECT 1 FROM delivered WHERE item=? AND occurrence=?", key
            ).fetchone():
                continue
            notify("Lembretes" if e["kind"] == "task" else "Calendário", e["title"])
            store.db.execute("INSERT OR REPLACE INTO delivered VALUES(?,?)", key)


def poll():
    while True:
        with post.db() as db:
            for account in db.execute("SELECT * FROM accounts").fetchall():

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
                        notify("Mail", f"Novas mensagens: {len(new)}")
                except Exception as error:
                    logging.warning("Mail: %s", type(error).__name__)
        time.sleep(300)


def main(store):
    threading.Thread(target=poll, daemon=True).start()
    while True:
        try:
            alarms(store, dt.datetime.now())
        except Exception as error:
            logging.warning("Calendar: %s", type(error).__name__)
        time.sleep(30)
