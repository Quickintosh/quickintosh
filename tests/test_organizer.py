"""Offscreen tests with no access to the desktop, keyring, or mail servers."""

import datetime as dt
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

MODULES = Path(__file__).resolve().parents[1] / "modules/quickintosh"
sys.path[:0] = [str(MODULES / name) for name in ("organizer", "activity-monitor")]


class Organizer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        env = patch.dict(
            os.environ,
            HOME=cls.tmp.name,
            XDG_CONFIG_HOME=cls.tmp.name,
            VDIRSYNCER_CONFIG=cls.tmp.name + "/no-config",
            QT_QPA_PLATFORM="offscreen",
            DBUS_SESSION_BUS_ADDRESS="disabled:",
            XDG_RUNTIME_DIR=cls.tmp.name,
        )
        env.start()
        cls.addClassCleanup(env.stop)
        import app

        cls.module = app
        cls.application = app.application()

    def window(self, mode):
        w = self.module.App(mode)
        w.show()
        self.application.processEvents()
        self.addCleanup(w.close)
        return w

    def test_calendar_views_and_completion(self):
        cal = self.window("Calendar")
        today = dt.date.today().isoformat()
        cal.load(dict(operation="save", kind="task", title="Example", day=today))
        for i, columns in enumerate([1, 7, 7, 4]):
            cal.view.setCurrentIndex(i)
            self.assertEqual(cal.grid.columnCount(), columns)
        reminders = self.window("Reminders")
        item = next(
            reminders.tasks.item(i)
            for i in range(reminders.tasks.count())
            if reminders.tasks.item(i).data(256)
        )
        item.setCheckState(self.module.C.Qt.Checked)
        self.assertTrue(cal.store.handle({})["entries"][0]["completed"])

    def test_ics_and_alerts(self):
        import exchange, session

        with tempfile.TemporaryDirectory() as root:
            store = self.module.CalendarStore(root)
            rows = store.handle(
                dict(
                    operation="save",
                    title="Study",
                    details={"location": "Biblioteca", "url": "https://example.org"},
                    day="2026-12-14",
                    time="10:00",
                    endTime="11:00",
                )
            )["entries"]
            with patch.object(session, "notify") as notify:
                for _ in range(2):
                    session.alarms(store, dt.datetime(2026, 12, 14, 10, 2))
                notify.assert_called_once()
            self.assertEqual(exchange.import_events(store, exchange.export(rows)), 1)
            self.assertEqual(len(store.handle({})["entries"]), 2)
            self.assertTrue(
                all(
                    r["details"]["location"] == "Biblioteca"
                    for r in store.handle({})["entries"]
                )
            )
            store.close()

    def test_mail(self):
        import post

        self.window("Accounts")
        w = self.window("Mail")
        raw = b"From: test@example.com\r\nSubject: Invoice\r\n\r\nDetails"
        self.assertEqual(post.category(post.parse(raw)), 1)
        with post.db() as db:
            db.execute("INSERT INTO messages VALUES('test','INBOX','1','1',?)", (raw,))
        w.listmail()
        self.assertIn("Details", w.reader.toPlainText())
        self.assertFalse(
            w.reader.loadResource(2, self.module.C.QUrl("file:///etc/passwd"))
        )

    def test_local_series_is_atomic(self):
        with tempfile.TemporaryDirectory() as root:
            store = self.module.CalendarStore(root)
            event = dict(
                operation="save",
                kind="task",
                day="2026-12-25",
                title="Weekly",
                occurrences=3,
                intervalDays=7,
            )
            self.assertEqual(
                [r["day"] for r in store.handle(event)["entries"]],
                ["2026-12-25", "2027-01-01", "2027-01-08"],
            )
            with self.assertRaises(ValueError):
                store.handle(dict(event, day="9999-12-25"))
            self.assertEqual(len(store.handle({})["entries"]), 3)
            store.close()

    def test_thread_and_drafts(self):
        import post

        root = post.parse(b"Message-ID: <one@example.org>\r\n\r\n")
        reply = post.parse(b"References: <one@example.org>\r\n\r\n")
        self.assertEqual(
            post.thread_key("test", root, "1"), post.thread_key("test", reply, "2")
        )
        self.assertNotEqual(
            post.thread_key("a", root, "1"), post.thread_key("b", reply, "2")
        )
        post.draft("test", "dest", "one", "Body", "id")
        post.draft("test", "dest", "two", "Body", "id")
        with post.db() as db:
            self.assertEqual(
                db.execute("SELECT subject FROM drafts WHERE id='id'").fetchone()[0],
                "two",
            )

    def test_dav_keeps_password_out_of_config(self):
        import dav, calendar_store

        with patch.object(dav.subprocess, "run"):
            dav.add("Local", "https://example.org/test/", "test", "example-password")
            base = next(dav.root().glob("qi_*"))
            self.assertNotIn("example-password", (base / "config").read_text())
            self.assertIn(base.name, calendar_store.calendar_sync_pairs())
            dav.remove(base)
            self.assertNotIn(base.name, calendar_store.calendar_sync_pairs())

    def test_rosa_round_trip(self):
        import json, reminders, session

        with tempfile.TemporaryDirectory() as root:
            store = self.module.CalendarStore(root)
            now = dt.datetime(2026, 12, 26, 15, 30)
            original = Path(root) / "reminders.json"
            original.write_text(
                json.dumps(
                    {
                        "list": json.dumps(
                            [
                                dict(
                                    id=44,
                                    at=int(now.timestamp() * 1000),
                                    title="Ensaio",
                                    done=False,
                                    fired=False,
                                )
                            ]
                        )
                    }
                )
            )
            reminders.initialize(store, original)
            reminders.initialize(store, original)
            self.assertEqual(
                original.read_bytes(),
                (Path(root) / "rosa-before-import/reminders.json").read_bytes(),
            )
            self.assertTrue(
                (Path(root) / "rosa-before-import/calendar.sqlite").exists()
            )
            rows = reminders.snapshot(store.db)
            self.assertEqual([r["id"] for r in rows], [44])
            due = []
            for _ in range(2):
                session.alarms(store, now, due.append)
            self.assertEqual(len(due), 1)
            change = dict(rows[0], action="snooze", at=rows[0]["at"] + 300000)
            reminders.apply(store.db, change)
            self.assertFalse(reminders.snapshot(store.db)[0]["fired"])
            with self.assertRaises(ValueError):
                reminders.apply(store.db, change)
            reminders.apply(
                store.db,
                dict(reminders.snapshot(store.db)[0], action="done", done=True),
            )
            self.assertTrue(store.handle({})["entries"][0]["completed"])
            reminders.apply(
                store.db, dict(reminders.snapshot(store.db)[0], action="remove")
            )
            reminders.initialize(store, original)
            self.assertEqual(reminders.snapshot(store.db), [])
            store.close()

    def test_subtasks_and_moves(self):
        import agenda

        with tempfile.TemporaryDirectory() as root:
            store = self.module.CalendarStore(root)
            self.addCleanup(store.close)
            change = dict(
                operation="save",
                title="Revisão",
                kind="task",
                day="2026-12-25",
                details={
                    "subtasks": [{"title": "Conferir"}],
                    "section": "Entrega",
                    "flagged": True,
                },
            )
            row = store.handle(change)["entries"][0]
            task = dict(
                operation="subtask",
                id=row["id"],
                revision=row["revision"],
                index=0,
                done=True,
            )
            store.handle(task)
            with self.assertRaises(ValueError):
                store.handle(task)
            row = store.handle(dict(operation="order", ids=[row["id"]]))["entries"][0]
            self.assertEqual(row["position"], 0)
            moved = store.handle(agenda.move_request(row, dt.date(2026, 12, 27), 13))[
                "entries"
            ][0]
            self.assertEqual(moved["time"], "13:00")
            self.assertTrue(moved["details"]["subtasks"][0]["done"])
            self.assertEqual(moved["details"]["section"], "Entrega")
            resized = agenda.move_request(moved, dt.date(2026, 12, 27), 17, True)
            self.assertEqual(resized["endTime"], "18:00")

    def test_mail_folder_state(self):
        import post
        from unittest.mock import MagicMock

        account = dict(
            address="unit@example.org",
            incoming="imap.example.org",
            outgoing="smtp.example.org",
            oauth=0,
        )
        with (
            tempfile.TemporaryDirectory() as home,
            patch.dict(os.environ, HOME=home),
            patch.object(post, "inbox") as connection,
        ):
            with post.db() as db:
                db.execute(
                    "INSERT INTO accounts VALUES(?,?,?,?)", tuple(account.values())
                )
            client = MagicMock()
            connection.return_value.__enter__.return_value = (client, "55")
            client.list.return_value = ("OK", [b'(\\Sent) "/" "Sent Mail"'])
            self.assertEqual(post.special(client, r"\sent"), b'"Sent Mail"')
            client.uid.side_effect = [
                ("OK", [b"8"]),
                ("OK", [b"8"]),
                ("OK", [b""]),
                ("OK", [(b"8", b"Subject: Hi\r\n\r\nHello")]),
                ("OK", []),
            ]
            post.refresh(account, "INBOX")
            self.assertEqual(post.unread(), 1)
            with post.db() as db:
                row = db.execute("SELECT * FROM messages").fetchone()
                db.execute(
                    "INSERT INTO preferences VALUES(?,?,?)",
                    (account["address"], "Equipe", 1),
                )
            post.flag(account, row, r"\Seen")
            self.assertEqual(post.unread(), 0)
            self.assertFalse(post.accounts(active=True))
            self.assertEqual(post.preferences(account["address"]), ("Equipe", 1))

    def test_columns_and_timezone(self):
        app = self.module
        cal = self.window("Calendar")

        def accept(parent, title, fields):
            widgets = dict(fields)
            widgets["Título"].setText("Fuso de teste")
            widgets["Fuso de entrada"].setCurrentText("Asia/Tokyo")
            widgets["Local"].setText("Estúdio")
            return True

        with patch.object(app, "form", side_effect=accept):
            cal.edit()
        event = next(e for e in cal.data["entries"] if e["title"] == "Fuso de teste")
        from zoneinfo import ZoneInfo

        local = dt.datetime.combine(
            cal.date.toPython(), dt.time(9), ZoneInfo("Asia/Tokyo")
        ).astimezone()
        self.assertEqual(event["day"], local.date().isoformat())
        self.assertEqual(event["time"], local.strftime("%H:%M"))
        self.assertEqual(event["details"]["location"], "Estúdio")
        tasks = self.window("Reminders")
        for name in ("Pesquisa", "Revisão"):
            tasks.load(
                dict(
                    operation="save",
                    kind="task",
                    title=name,
                    day=dt.date.today().isoformat(),
                    details={"section": name},
                )
            )
        tasks.groupBySection.setChecked(True)
        columns = tasks.columns.widget().findChildren(app.W.QListWidget)
        self.assertGreaterEqual(len(columns), 2)
        tasks.toggleSidebar()
        self.assertTrue(tasks.sidePanel.isHidden())
        tasks.toggleSidebar()
        self.assertFalse(tasks.sidePanel.isHidden())

    def test_delivery(self):
        import post

        with (
            patch.object(post, "auth", return_value="mock"),
            patch.object(post.smtplib, "SMTP_SSL") as smtp,
        ):
            client = smtp.return_value.__enter__.return_value
            client.send_message.return_value = {}
            post.send(
                dict(
                    address="test@example.org", outgoing="mail.example.org", oauth=False
                ),
                "a@example.org",
                "Subject",
                "body",
                "<p>body</p>",
                [],
            )
            client.send_message.assert_called_once()


if __name__ == "__main__":
    unittest.main()
