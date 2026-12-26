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
