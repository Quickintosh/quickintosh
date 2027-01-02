"""Native Mail sheet and message previews. No credentials leave the worker."""

from i18n import tr
import os
from email.utils import parseaddr, parsedate_to_datetime
from pathlib import Path

import post
from PySide6 import QtCore as C
from PySide6 import QtGui as G
from PySide6 import QtWidgets as W
from widgets import fade, png, subtitle


class AccountSheet(W.QFrame):
    """A modal layer inside Mail or Internet Accounts, independent of WM tiling."""

    def __init__(self, parent):
        super().__init__(parent)
        self.host = parent
        self.setObjectName("shade")
        self.setGeometry(parent.rect())
        layout = W.QGridLayout(self)
        self.panel = W.QFrame()
        self.panel.setObjectName("panel")
        self.panel.setFixedWidth(420)
        layout.addWidget(self.panel, 0, 0, C.Qt.AlignCenter)
        column = W.QVBoxLayout(self.panel)
        column.setContentsMargins(22, 20, 22, 20)
        column.setSpacing(12)
        title = W.QLabel(tr("Add account"))
        title.setStyleSheet("font-size:21px;font-weight:600")
        column.addWidget(title)
        column.addWidget(subtitle(tr("Choose your email provider.")))
        choices = W.QHBoxLayout()
        column.addLayout(choices)
        self.providers = []
        for google, name in [(True, "Google"), (False, tr("Other email"))]:
            b = W.QPushButton(name)
            b.setCheckable(True)
            b.clicked.connect(lambda _, g=google: self.select(g))
            self.providers.append(b)
            choices.addWidget(b)
        self.fields = W.QWidget()
        form = W.QVBoxLayout(self.fields)
        form.setContentsMargins(0, 0, 0, 0)
        self.address = W.QLineEdit()
        self.password = W.QLineEdit()
        self.password.setEchoMode(W.QLineEdit.Password)
        self.advanced = W.QPushButton(tr("IMAP and SMTP servers"))
        self.advanced.setCheckable(True)
        self.servers = W.QWidget()
        servers = W.QVBoxLayout(self.servers)
        servers.setContentsMargins(0, 0, 0, 0)
        self.incoming = W.QLineEdit()
        self.outgoing = W.QLineEdit()
        for field, name, box in [
            (self.address, tr("Email address"), form),
            (self.password, tr("Password or app password"), form),
            (self.incoming, tr("IMAP · imap.example.com:993"), servers),
            (self.outgoing, tr("SMTP · smtp.example.com:465 or 587"), servers),
        ]:
            field.setPlaceholderText(name)
            field.setAccessibleName(name)
            box.addWidget(field)
            field.returnPressed.connect(self.submit)
        form.addWidget(self.advanced)
        form.addWidget(self.servers)
        self.servers.hide()
        self.advanced.toggled.connect(self.servers.setVisible)
        self.fields.hide()
        column.addWidget(self.fields)
        self.error = W.QLabel()
        self.error.setWordWrap(True)
        self.error.setTextFormat(C.Qt.PlainText)
        self.error.hide()
        column.addWidget(self.error)
        actions = W.QHBoxLayout()
        column.addLayout(actions)
        actions.addStretch()
        self.cancel = W.QPushButton(tr("Cancel"))
        self.cancel.clicked.connect(self.dismiss)
        actions.addWidget(self.cancel)
        self.go = W.QPushButton(tr("Continue"))
        self.go.setDefault(True)
        self.go.setEnabled(False)
        self.go.clicked.connect(self.submit)
        actions.addWidget(self.go)
        self.busy = False
        self.google = None
        G.QShortcut(G.QKeySequence("Esc"), self, activated=self.dismiss)
        self.show()
        self.raise_()
        self.providers[0].setFocus()
        fade(self.panel)

    def select(self, google):
        self.google = google
        self.go.setEnabled(True)
        self.error.hide()
        self.fields.show()
        self.password.setVisible(not google)
        self.advanced.setVisible(not google)
        self.servers.setVisible(not google and self.advanced.isChecked())
        for b, g in zip(self.providers, (True, False)):
            b.setChecked(g == google)
        self.address.setFocus()

    def warn(self, text):
        self.error.setText(text)
        self.error.show()

    def dismiss(self):
        if self.busy:
            return
        self.password.clear()
        self.host.sheet = None
        self.host.surface.setEnabled(True)
        if self.host.mode == "Mail":
            self.host.welcome.setVisible(not self.host.accountsById)
        self.hide()
        self.deleteLater()

    def submit(self):
        if self.google is None or self.busy:
            return
        addr = self.address.text().strip()
        user, _, domain = addr.partition("@")
        if (
            not user
            or "." not in domain
            or "@" in domain
            or any(ch.isspace() for ch in addr)
        ):
            return self.warn(tr("Enter a valid email address."))
        google = self.google
        if (
            google
            and not Path(os.getenv("QUICKINTOSH_GOOGLE_OAUTH_FILE", "")).is_file()
        ):
            return self.warn(
                tr("To sign in with Google, set the OAuth file in QUICKINTOSH_GOOGLE_OAUTH_FILE.")
            )
        pw = self.password.text()
        if not google and not pw:
            return self.warn(tr("Enter the account password."))
        incoming = (
            "imap.gmail.com"
            if google
            else self.incoming.text().strip() or "imap." + domain
        )
        outgoing = (
            "smtp.gmail.com"
            if google
            else self.outgoing.text().strip() or "smtp." + domain
        )
        try:
            for server, default, ports in [
                (incoming, 993, (993,)),
                (outgoing, 465, (465, 587)),
            ]:
                host, port = post.server(server, default)
                if not host or port not in ports or any(c in host for c in " /@"):
                    raise ValueError()
        except ValueError:
            self.advanced.setChecked(True)
            return self.warn(tr("Check the IMAP and SMTP servers and ports."))
        if any(a["address"].casefold() == addr.casefold() for a in post.accounts()):
            return self.warn(tr("This account is already added."))
        if self.host.job and self.host.job.isRunning():
            return self.warn(tr("Wait for syncing to finish."))

        def work():
            post.secret(addr, "store", post.authorize(addr) if google else pw)
            with post.db() as db:
                db.execute(
                    "INSERT INTO accounts VALUES(?,?,?,?)",
                    (addr, incoming, outgoing, int(google)),
                )

        def finish(error):
            self.busy = False
            self.panel.setEnabled(True)
            if error:
                self.warn(
                    tr("Could not add the account. Check keyring access and try again.")
                )
                return
            self.dismiss()
            if self.host.mode == "Mail":
                self.host.refreshAccounts()
            else:
                self.host.accounts()

        self.busy = True
        self.panel.setEnabled(False)
        self.warn(tr("Waiting for Google…") if google else tr("Saving the account…"))
        self.host.run(work, lambda: None, finish)


def time_label(message):
    try:
        stamp = parsedate_to_datetime(str(message.get("Date", ""))).astimezone()
        days = C.QDate(stamp.date()).daysTo(C.QDate.currentDate())
        return (
            stamp.strftime("%H:%M")
            if days == 0
            else tr("Yesterday")
            if days == 1
            else stamp.strftime("%d/%m/%y")
        )
    except (ValueError, TypeError, OverflowError, OSError):
        return ""


def preview(view, row, msg):
    sender, address = parseaddr(str(msg.get("From", "")))
    subject = str(msg.get("Subject", "")) or tr("No subject")
    body = msg.get_body(preferencelist=("plain", "html"))
    text = post.content(body)[:1200] if body else ""
    if body and body.get_content_type() == "text/html":
        text = G.QTextDocumentFragment.fromHtml(text).toPlainText()
    text = " ".join(text.split())
    item = W.QListWidgetItem(view)
    item.setData(C.Qt.AccessibleTextRole, " ".join([sender or address, subject, text]))
    item.setSizeHint(C.QSize(0, 85))
    box = W.QWidget()
    box.setAttribute(C.Qt.WA_TransparentForMouseEvents)
    layout = W.QGridLayout(box)
    layout.setContentsMargins(6, 6, 10, 6)
    layout.setHorizontalSpacing(4)
    layout.setVerticalSpacing(1)
    layout.setColumnMinimumWidth(0, 12)
    layout.setColumnStretch(1, 1)

    def label(value, css):
        w = W.QLabel(value)
        w.setTextFormat(C.Qt.PlainText)
        w.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Preferred)
        w.setStyleSheet(css)
        return w

    if row["unread"]:
        marker = W.QLabel()
        marker.setFixedSize(9, 9)
        marker.setStyleSheet(
            "border-radius:4px;background:"
            + W.QApplication.instance().theme.colors["accent"]
        )
        layout.addWidget(marker, 0, 0)
    layout.addWidget(
        label(sender or address or tr("No sender"), "font-weight:650;font-size:14px"),
        0,
        1,
    )
    flags = W.QHBoxLayout()
    for key, color in [
        ("flag" if row["star"] else "", "#f48c20"),
        ("attach_file" if next(msg.iter_attachments(), None) else "", None),
    ]:
        if key:
            l = W.QLabel()
            image = png(key, color, 14)
            image.setDevicePixelRatio(2)
            l.setPixmap(image)
            flags.addWidget(l)
    flags.addWidget(subtitle(time_label(msg)))
    layout.addLayout(flags, 0, 2)
    layout.addWidget(label(subject, "font-size:13px"), 1, 1, 1, 2)
    snippet = label(
        text, "font-size:12px;color:" + W.QApplication.instance().theme.colors["muted"]
    )
    snippet.setWordWrap(True)
    snippet.setFixedHeight(31)
    snippet.setAlignment(C.Qt.AlignTop)
    layout.addWidget(snippet, 2, 1, 1, 2)
    view.setItemWidget(item, box)
