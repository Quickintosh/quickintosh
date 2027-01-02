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
        # The labels asserted below are the Brazilian Portuguese ones.
        config = Path(cls.tmp.name) / "quickintosh"
        config.mkdir()
        (config / "shell-config.json").write_text('{"general": {"language": "pt_BR"}}')
        import app

        cls.module = app
        cls.application = app.application()

    def window(self, mode):
        w = self.module.App(mode)
        w.show()
        self.application.processEvents()
        self.addCleanup(w.close)
        return w

    def test_sidebar_edge_preview(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import QPoint
        for mode in ("Mail", "Calendar", "Reminders", "Accounts"):
            with self.subTest(mode=mode):
                w = self.window(mode)
                for _ in range(20):
                    w.collapse.click()
                    self.assertTrue(w.sidePanel.isHidden())
                    w.collapse.click()
                    self.assertTrue(w.sidePanel.isVisible())
                w.toggleSidebar()
                QTest.mouseMove(w.surface, QPoint(400, 140))
                QTest.mouseMove(w.surface, QPoint(7, 140))
                QTest.qWait(250)
                self.assertTrue(w.sidebarPreview)
                self.assertTrue(w.sidePanel.isVisible())
                QTest.mouseMove(w.surface, QPoint(100, 140))
                QTest.qWait(350)
                self.assertTrue(w.sidebarPreview)
                QTest.mouseMove(w.surface, QPoint(400, 140))
                QTest.qWait(400)
                self.assertTrue(w.sidePanel.isHidden())
                w.toggleSidebar()
                QTest.mouseMove(w.surface, QPoint(410, 140))
                QTest.qWait(350)
                self.assertTrue(w.sidePanel.isVisible())
                w.close()

    def test_labels_follow_the_shell_language(self):
        import ast, json
        import i18n

        source = MODULES / "organizer"
        keys = {
            node.args[0].value
            for path in source.glob("*.py")
            for node in ast.walk(ast.parse(path.read_text()))
            if isinstance(node, ast.Call)
            and getattr(node.func, "id", "") == "tr"
            and isinstance(node.args[0], ast.Constant)
        }
        catalogs = MODULES.parents[1] / "shell/src/assets/i18n"
        for language in i18n.LANGUAGES:
            table = json.loads((catalogs / f"{language}.json").read_text())
            missing = {k for k in keys if k not in table and "organizer::" + k not in table}
            self.assertFalse(missing, language)
        self.addCleanup(i18n.catalog.cache_clear)
        for language, expected in [("en", "To"), ("pt_BR", "Para"), ("es", "Para")]:
            i18n.catalog.cache_clear()
            with patch.object(i18n, "language", return_value=language):
                self.assertEqual(i18n.tr("To"), expected)

    def test_notifications_identify_the_app(self):
        import session

        with patch.object(session.subprocess, "run") as send:
            for label, app_id in [
                ("Calendário", "Calendar"),
                ("Lembretes", "Reminders"),
                ("Mail", "Mail"),
            ]:
                session.notify(label, "A & B")
                args = send.call_args.args[0]
                self.assertIn(
                    "--hint=string:desktop-entry:org.quickintosh." + app_id, args
                )
                self.assertEqual(args[-1], "A &amp; B")

    def test_reminder_service_has_no_window_toolkit(self):
        """It runs from login to logout. The toolkit is 27 MB of its memory."""
        import subprocess, time

        with tempfile.TemporaryDirectory() as home:
            service = subprocess.Popen(
                [sys.executable, str(MODULES / "organizer/app.py"), "Calendar", "--background"],
                env=dict(
                    os.environ,
                    HOME=home,
                    XDG_CONFIG_HOME=home,
                    XDG_STATE_HOME=home,
                    XDG_DATA_HOME=home,
                    PYTHONPATH=str(MODULES / "activity-monitor"),
                    QT_QPA_PLATFORM="offscreen",
                    DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent",
                ),
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            try:
                time.sleep(3)
                self.assertIsNone(service.poll(), "the service stopped")
                maps = Path(f"/proc/{service.pid}/maps").read_text()
                self.assertIn("_sqlite3", maps, "the service did not start")
                self.assertNotIn("PySide6", maps)
            finally:
                service.kill()
                service.communicate()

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
        self.assertTrue(w.split.isHidden())
        self.assertFalse(w.split.handle(1).isEnabled())
        w.accountsById = {"test": {"address": "test"}}
        w.listmail()
        self.assertEqual(w.messages.currentRow(), -1)
        self.assertTrue(w.reader.toPlainText() == "")
        self.assertTrue(w.split.handle(1).isEnabled())
        w.messages.setCurrentRow(0)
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

    def test_calendar_mini_and_sidebar(self):
        w = self.window("Calendar")
        for date in (
            self.module.C.QDate(2026, 11, 4),
            self.module.C.QDate(2028, 2, 29),
        ):
            w.go(date)
            self.application.processEvents()
            self.assertEqual(len(w.mini.days), 42)
            self.assertEqual(w.grid.item(0, 0).data(256)[0], w.mini.first)
            for b in w.mini.days:
                self.assertTrue(w.mini.rect().contains(b.geometry()), b.geometry())
            self.assertIn(date.toString("d"), [b.text() for b in w.mini.days])
        self.assertTrue(w.collapse.icon().availableSizes())
        self.assertFalse(w.collapse.text())
        w.toggleSidebar()
        self.assertTrue(w.sidePanel.isHidden())
        w.toggleSidebar()
        self.assertFalse(w.sidePanel.isHidden())

    def test_expanded_forms_fit_short_windows(self):
        qt = self.module
        for mode in ("Calendar", "Reminders"):
            with self.subTest(mode=mode):
                w = self.window(mode)
                w.resize(854, 480)
                self.application.processEvents()
                measurements = []

                def inspect_dialog():
                    form = self.application.activeModalWidget()
                    try:
                        more = next(
                            b
                            for b in form.findChildren(qt.W.QPushButton)
                            if b.text() == "Mais detalhes"
                        )
                        more.click()
                        self.application.processEvents()
                        scroll = form.findChild(qt.W.QScrollArea)
                        measurements.append(
                            (
                                form.height(),
                                scroll.horizontalScrollBar().maximum(),
                                scroll.verticalScrollBar().maximum(),
                            )
                        )
                    finally:
                        form.reject()

                qt.C.QTimer.singleShot(40, inspect_dialog)
                w.edit()
                height, horizontal, vertical = measurements[0]
                self.assertLessEqual(height, 480)
                self.assertEqual(horizontal, 0)
                self.assertGreater(vertical, 0)

    def test_account_sheet_and_mail_empty_states(self):
        import post

        with (
            tempfile.TemporaryDirectory() as home,
            patch.dict(os.environ, HOME=home),
            patch.object(post, "secret") as secret,
            patch.object(post, "refresh"),
        ):
            w = self.window("Mail")
            self.assertTrue(w.welcome.isVisible())
            self.assertFalse(w.split.isVisible())
            w.account()
            self.application.processEvents()
            sheet = w.sheet
            self.assertEqual(sheet.window(), w)
            self.assertEqual(sheet.panel.width(), 420)
            self.assertFalse(sheet.fields.isVisible())
            sheet.select(False)
            self.assertTrue(sheet.servers.isHidden())
            sheet.submit()
            self.assertTrue(sheet.error.text())
            sheet.address.setText("test@example.org")
            sheet.password.setText("mock")
            sheet.advanced.setChecked(True)
            sheet.incoming.setText("imap.example.org:19")
            sheet.submit()
            self.assertIn("IMAP", sheet.error.text())
            secret.assert_not_called()
            sheet.incoming.clear()
            sheet.submit()
            w.job.wait(1500)
            for _ in range(5):
                self.application.processEvents()
            self.assertIsNone(w.sheet)
            self.assertTrue(w.split.isVisible())
            self.assertFalse(w.split.handle(1).isEnabled())
            self.assertEqual(w.pages.currentWidget(), w.blank)
            self.assertIn("test@example.org", w.accountsById)
            w.job.wait(1500)
            self.application.processEvents()
            w.close()

    def test_alert_and_protected_list(self):
        import session

        with tempfile.TemporaryDirectory() as home:
            store = self.module.CalendarStore(home)
            self.addCleanup(store.close)
            store.handle(dict(operation="saveList", name="Extra", id="extra"))
            event = dict(
                operation="save",
                title="Ensaio",
                time="10:00",
                day="2026-12-08",
                endTime="11:00",
                listId="extra",
                details={"alertMinutes": 15},
            )
            store.handle(event)
            for name in ("extra", "personal"):
                with self.assertRaises(ValueError):
                    store.handle(dict(operation="deleteList", id=name))
            with patch.object(session, "notify") as notify:
                session.alarms(store, dt.datetime(2026, 12, 8, 9, 44))
                notify.assert_not_called()
                session.alarms(store, dt.datetime(2026, 12, 8, 9, 45))
                session.alarms(store, dt.datetime(2026, 12, 8, 10, 0))
                notify.assert_called_once()
            store.handle(dict(operation="saveList", name="Vazia", id="empty"))
            result = store.handle(dict(operation="deleteList", id="empty"))
            self.assertNotIn("empty", [l["id"] for l in result["lists"]])

    def test_smart_list_single_selection(self):
        w = self.window("Reminders")
        for key in w.cards:
            w.cards[key].click()
            self.assertEqual(
                [k for k, card in w.cards.items() if card.isChecked()], [key]
            )
            self.assertTrue(w.cards[key].badge.pixmap())
        w.search.setText("No results for this phrase")
        self.application.processEvents()
        self.assertTrue(w.empty.isVisible())
        w.toggleSidebar()
        w.find()
        self.assertTrue(w.sidePanel.isVisible())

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
