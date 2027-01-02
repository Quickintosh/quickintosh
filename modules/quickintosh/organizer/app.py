"""Quickintosh personal applications, each launched in its own Qt process."""

from i18n import language, tr
import os, sys, datetime as dt
from pathlib import Path

if __name__ == "__main__" and "--background" in sys.argv:
    # The reminder service runs all day and has no window: leave before the
    # window toolkit is loaded.
    sys.path.insert(
        0,
        str(
            Path(
                os.environ.get(
                    "QI_ROOT", Path(__file__).resolve().parents[3] / "shell/src"
                )
            )
            / "island-shelf"
        ),
    )
    import session
    from calendar_store import CalendarStore

    os.umask(0o077)
    sys.exit(session.main(CalendarStore()))

from PySide6 import QtCore as C, QtWidgets as W, QtGui as G
import post
from mail_ui import AccountSheet, preview, time_label
import dav

ROOT = Path(
    os.environ.get("QI_ROOT", Path(__file__).resolve().parents[3] / "shell/src")
)
sys.path.insert(0, str(ROOT / "island-shelf"))
from calendar_store import CalendarStore
from controls import TrafficButton, Segments
from theme import Theme
from native_windows import NativeWindow
from agenda import Grid
from widgets import (
    SmartList,
    MiniMonth,
    icon,
    menu_button,
    section_item,
    style,
    tool,
    subtitle,
    fade,
    png,
)


def button(label, slot):
    b = W.QPushButton(label)
    b.setFocusPolicy(C.Qt.TabFocus)
    b.clicked.connect(lambda: slot())
    return b


def section(layout, vertical=False):
    box = W.QVBoxLayout() if vertical else W.QHBoxLayout()
    layout.addLayout(box)
    return box


def form(parent, title, fields):
    d = W.QDialog(parent)
    d.setWindowTitle(title)
    d.setWindowFlag(C.Qt.FramelessWindowHint)
    d.setObjectName("sheet")
    d.setMinimumWidth(540 if title == tr("New message") else 410)
    outer = W.QVBoxLayout(d)
    outer.setContentsMargins(20, 18, 20, 18)
    outer.setSpacing(12)
    heading = W.QLabel(title)
    heading.setTextFormat(C.Qt.PlainText)
    heading.setStyleSheet("font-size:19px;font-weight:600")
    outer.addWidget(heading)
    # Scroll the fields as a unit, keeping Save and Cancel reachable on small displays.
    scroll = W.QScrollArea()
    scroll.setWidgetResizable(True)
    content = W.QWidget()
    stack = W.QVBoxLayout(content)
    stack.setContentsMargins(0, 0, 8, 0)
    stack.setSpacing(10)
    scroll.setWidget(content)
    outer.addWidget(scroll)
    l = W.QFormLayout()
    l.setRowWrapPolicy(W.QFormLayout.WrapLongRows)
    l.setFieldGrowthPolicy(W.QFormLayout.AllNonFixedFieldsGrow)
    l.setVerticalSpacing(9)
    stack.addLayout(l)
    advanced = []
    for k, v in fields:
        if isinstance(v, W.QComboBox):
            v.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Fixed)
        if isinstance(v, W.QPlainTextEdit):
            v.setFixedHeight(65)
        if k == tr("Action") and v.count() == 1:
            v.setParent(d)
            v.hide()
            continue
        if k in (
            tr("Time zone"),
            tr("Priority"),
            tr("Notes"),
            "Link",
            tr("Tags"),
            tr("Section"),
            tr("Subtasks"),
            tr("Independent occurrences"),
            tr("Repeat"),
        ):
            advanced.append((k, v))
        elif k:
            l.addRow(k, v)
        else:
            l.addRow(v)
    if advanced:
        more = W.QPushButton(tr("More details"))
        more.setCheckable(True)
        more.setAutoDefault(False)
        stack.addWidget(more)
        extra = W.QWidget()
        rows = W.QFormLayout(extra)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.setRowWrapPolicy(W.QFormLayout.WrapLongRows)
        rows.setFieldGrowthPolicy(W.QFormLayout.AllNonFixedFieldsGrow)
        for k, v in advanced:
            rows.addRow(k, v)
        stack.addWidget(extra)
        extra.hide()

        def expand(visible):
            extra.setVisible(visible)
            more.setText(tr("Fewer details") if visible else tr("More details"))
            fit()

        more.toggled.connect(expand)
    buttons = W.QDialogButtonBox()
    buttons.addButton(tr("Cancel"), W.QDialogButtonBox.RejectRole)
    ok = buttons.addButton(
        tr("Send") if title == tr("New message") else tr("Save"),
        W.QDialogButtonBox.AcceptRole,
    )
    ok.setDefault(True)

    def confirm():
        if title == tr("New message"):
            recipient = dict(fields)[tr("To")]
            if not recipient.text().strip():
                recipient.setFocus()
                recipient.setPlaceholderText(tr("Enter a recipient"))
                return
            if (
                W.QMessageBox.question(
                    d, tr("Send"), tr("Send to ") + recipient.text() + "?"
                )
                != W.QMessageBox.Yes
            ):
                return
        d.accept()

    buttons.accepted.connect(confirm)
    buttons.rejected.connect(d.reject)
    outer.addWidget(buttons)
    bounds = parent.screen().availableGeometry()

    def fit():
        stack.invalidate()
        height = min(
            min(parent.height(), bounds.height()) - 150,
            530,
            content.sizeHint().height() + 4,
        )
        scroll.setFixedHeight(max(100, height))
        d.adjustSize()
        if d.isVisible() and d.geometry().bottom() > bounds.bottom():
            d.move(d.x(), max(bounds.top(), bounds.bottom() - d.height()))

    fit()
    if title == tr("Event") and hasattr(parent, "grid") and parent.grid.currentItem():
        g = parent.grid
        rect = g.visualItemRect(g.currentItem())
        pos = g.viewport().mapToGlobal(rect.topRight())
        if pos.x() + d.width() > bounds.right():
            pos.setX(g.viewport().mapToGlobal(rect.topLeft()).x() - d.width())
        d.move(
            max(bounds.left(), pos.x()),
            max(bounds.top(), min(bounds.bottom() - d.height(), pos.y())),
        )
    for control in d.findChildren(W.QPushButton):
        control.setAutoDefault(control is ok)
    ok.setDefault(True)
    accepted = d.exec()
    d.deleteLater()
    return accepted


class Drag(W.QFrame):
    def mouseDoubleClickEvent(self, event):
        if event.button() == C.Qt.LeftButton:
            self.window().native.toggle_maximize()

    def mousePressEvent(self, e):
        if e.button() == C.Qt.LeftButton:
            self.window().windowHandle().startSystemMove()


class Job(C.QThread):
    result = C.Signal(str)

    def run(self):
        try:
            self.work()
            self.result.emit("")
        except Exception as e:
            self.result.emit(type(e).__name__)


class App(W.QWidget):
    def __init__(self, mode):
        super().__init__()
        self.mode = mode
        self.setAttribute(C.Qt.WA_TranslucentBackground)
        self.setObjectName("organizer")
        self.setWindowFlag(C.Qt.FramelessWindowHint)
        self.resizeGrip = W.QSizeGrip(self)
        self.resizeGrip.setStyleSheet("QSizeGrip {image:none;background:transparent;}")
        self.resize(1080, 690)
        self.setWindowTitle(
            dict(
                Calendar=tr("Calendar"),
                Reminders=tr("Reminders"),
                Mail="Mail",
                Accounts=tr("Internet Accounts"),
            )[mode]
        )
        self.native = NativeWindow(self)
        self.minimize = (
            self.native.minimize
            if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
            else self.showMinimized
        )
        self.job = None
        self.sheet = None
        self.setFocusPolicy(C.Qt.StrongFocus)
        self.setFocus(C.Qt.OtherFocusReason)
        self.surface = W.QFrame(self)
        self.surface.setObjectName("organizerSurface")
        outer = W.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.surface)
        row = W.QHBoxLayout(self.surface)
        row.setContentsMargins(8, 8, 8, 8)
        row.setSpacing(10)
        self.left = W.QFrame()
        self.left.setObjectName("left")
        self.left.setFixedWidth(214 if self.mode in ("Mail", "Calendar") else 236)
        row.addWidget(self.left)
        side = W.QVBoxLayout(self.left)
        side.setContentsMargins(9, 7, 9, 8)
        side.setSpacing(7)
        lights = Drag()
        bar = W.QHBoxLayout(lights)
        bar.setContentsMargins(5, 0, 1, 0)
        bar.setSpacing(6)
        for kind, slot in [
            ("close", self.close),
            ("minimize", self.minimize),
            ("maximize", self.native.toggle_maximize),
        ]:
            b = TrafficButton(kind)
            b.setFixedSize(14, 14)
            b.clicked.connect(slot)
            bar.addWidget(b)
        self.native.maximizedChanged.connect(b.setMaximized)
        b.entered.connect(self.native.refresh_maximized)
        G.QShortcut(G.QKeySequence("F11"), self, activated=self.native.toggle_maximize)
        bar.addStretch()
        side.addWidget(lights)
        self.search = W.QLineEdit()
        self.search.setPlaceholderText(tr("Search"))
        self.search.setClearButtonEnabled(False)
        self.searchAction = self.search.addAction(
            icon("search"), W.QLineEdit.LeadingPosition
        )
        self.sidePanel = W.QWidget()
        self.sidePanel.setLayout(W.QVBoxLayout())
        self.sidePanel.layout().setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.sidePanel, 1)
        side = self.sidePanel.layout()
        self.collapse = tool(
            "view_sidebar", tr("Toggle sidebar"), self.toggleSidebar
        )
        self.collapse.setFocusPolicy(C.Qt.TabFocus)
        self.collapse.setAccessibleName(tr("Toggle sidebar"))
        bar.addWidget(self.collapse)
        G.QShortcut(G.QKeySequence("Ctrl+Shift+S"), self, activated=self.toggleSidebar)
        self.sidebarPreview = False
        self.sidebarDelay = C.QTimer(self)
        self.sidebarDelay.setSingleShot(True)
        self.sidebarDelay.timeout.connect(self.previewSidebar)
        self.surface.setAttribute(C.Qt.WA_Hover)
        self.surface.installEventFilter(self)
        side.addWidget(self.search)
        self.tools = section(side, True)
        self.nav = W.QListWidget()
        side.addWidget(self.nav, 1)
        self.bottom = section(side, True)
        self.nav.setTextElideMode(C.Qt.ElideRight)
        self.nav.setHorizontalScrollBarPolicy(C.Qt.ScrollBarAlwaysOff)
        self.nav.setIconSize(C.QSize(17, 17))
        self.nav.setVerticalScrollMode(W.QAbstractItemView.ScrollPerPixel)
        content = W.QFrame()
        content.setObjectName("organizerContent")
        row.addWidget(content, 1)
        self.main = W.QVBoxLayout(content)
        self.main.setContentsMargins(0, 0, 0, 0)
        header = Drag()
        self.bar = W.QHBoxLayout(header)
        self.bar.setContentsMargins(5, 4, 6, 4)
        self.bar.setSpacing(4)
        self.main.addWidget(header)
        self.heading = W.QLabel(self.windowTitle())
        self.heading.setObjectName("heading")
        self.heading.setTextFormat(C.Qt.PlainText)
        self.bar.addWidget(self.heading)
        self.bar.addStretch()
        self.body = section(self.main)
        self.status = W.QLabel()
        self.status.setTextFormat(C.Qt.PlainText)
        self.native.failed.connect(self.status.setText)
        self.status.setMaximumHeight(21)
        self.status.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Preferred)
        self.main.addWidget(self.status)
        self.main.setStretchFactor(self.body, 1)
        getattr(self, "setup" + mode)()
        screen = self.screen().availableGeometry()
        if self.mode == "Mail" and screen.width() < 1002:
            for control, _ in self.compactActions:
                control.hide()
        self.resize(
            min(self.width(), screen.width() - 32),
            min(self.height(), screen.height() - 56),
        )
        W.QApplication.instance().theme.changed.connect(self.retheme)
        G.QShortcut(G.QKeySequence("Ctrl+W"), self, activated=self.close)
        G.QShortcut(G.QKeySequence("Ctrl+F"), self, activated=self.find)

    def retheme(self):
        self.searchAction.setIcon(icon("search"))
        if self.mode in ("Calendar", "Reminders"):
            self.load()
        elif self.mode == "Accounts":
            self.describe()
        elif self.mode == "Mail":
            self.hero.setPixmap(
                png(
                    "mail_outline", W.QApplication.instance().theme.colors["accent"], 40
                ).scaled(62, 62, C.Qt.KeepAspectRatio, C.Qt.SmoothTransformation)
            )
            self.listmail()

    def openAccounts(self):
        C.QProcess.startDetached("quickintosh-accounts", [])

    def exportMenu(self):
        from appmenu import AppMenu

        file = []
        view = [(tr("Toggle sidebar"), self.toggleSidebar)]
        if self.mode in ("Calendar", "Reminders"):
            file.extend([(tr("New"), self.edit), (tr("New list"), self.newlist)])
        if self.mode == "Calendar":
            file.extend(
                [
                    (tr("Import ICS"), lambda: self.exchange(True)),
                    (tr("Export ICS"), lambda: self.exchange(False)),
                ]
            )
            view.extend(
                (name, lambda i=i: self.view.setCurrentIndex(i))
                for i, name in enumerate([tr("Day"), tr("Week"), tr("Month"), tr("Year")])
            )
        if self.mode == "Mail":
            file.extend(
                [
                    (tr("Compose"), self.compose),
                    (tr("Get mail"), self.fetch),
                    (tr("Drafts"), self.drafts),
                ]
            )
        if self.mode == "Accounts":
            file.extend([("Mail", self.account), ("CalDAV", self.addDav)])
        else:
            view.append((tr("Search"), self.find))
        file.append((tr("Close"), self.close))
        self.nativeMenu = AppMenu(
            [
                (tr("File"), file),
                (tr("View"), view),
                (
                    tr("Window"),
                    [
                        ("Minimizar", self.minimize),
                        ("Zoom", self.native.toggle_maximize),
                    ],
                ),
            ],
            self,
        )

    def eventFilter(self, obj, event):
        if obj is self.surface and event.type() in (
            C.QEvent.HoverMove, C.QEvent.HoverEnter, C.QEvent.HoverLeave
        ):
            x = event.position().x()
            outside = event.type() == C.QEvent.HoverLeave
            if self.sidebarPreview:
                pending = outside or x > self.left.width() + 24
            else:
                pending = self.sidePanel.isHidden() and not outside and 0 <= x <= 12
            if not pending or W.QApplication.mouseButtons() or self.sheet is not None:
                self.sidebarDelay.stop()
            elif not self.sidebarDelay.isActive():
                self.sidebarDelay.start(300 if self.sidebarPreview else 180)
        return super().eventFilter(obj, event)

    def previewSidebar(self):
        if self.sheet is not None or not self.isVisible() or W.QApplication.mouseButtons():
            return
        if self.sidebarPreview or self.sidePanel.isHidden():
            self.setSidebarHidden(self.sidebarPreview, preview=not self.sidebarPreview)

    def toggleSidebar(self):
        if self.sheet is not None:
            return
        self.setSidebarHidden(not self.sidebarPreview and not self.sidePanel.isHidden())

    def setSidebarHidden(self, hidden, preview=False):
        self.sidebarDelay.stop()
        self.sidebarPreview = preview
        self.sidePanel.setVisible(not hidden)
        self.collapse.setToolTip(
            tr("Show sidebar") if hidden else tr("Hide sidebar")
        )
        if hidden:
            self.bar.insertWidget(0, self.left)
            self.left.setFixedWidth(122)
        else:
            self.surface.layout().insertWidget(0, self.left)
            self.left.setFixedWidth(214 if self.mode in ("Mail", "Calendar") else 236)

        self.left.show()
        if self.mode == "Mail":
            self.compactMail()
        if not hidden:
            fade(self.sidePanel, 200)

    def find(self):
        if self.sheet is not None:
            return
        if self.mode == "Reminders" and self.sidePanel.isHidden():
            self.toggleSidebar()
        self.search.setFocus()

    def placeEmpty(self):
        if self.mode == "Reminders":
            self.empty.setGeometry(self.tasks.viewport().rect())

    def resizeEvent(self, event):
        if self.sheet is not None:
            self.sheet.setGeometry(self.rect())
        if hasattr(self, "compactActions"):
            self.compactMail()
        if hasattr(self, "tasks"):
            C.QTimer.singleShot(0, self, self.placeEmpty)
        self.resizeGrip.move(
            self.width() - self.resizeGrip.width(),
            self.height() - self.resizeGrip.height(),
        )
        self.resizeGrip.raise_()

    def closeEvent(self, event):
        if self.sheet is not None and not self.sheet.busy:
            self.sheet.dismiss()
        if not (self.job and self.job.isRunning()):
            self.native.cleanup()
        if hasattr(self, "store") and not (self.job and self.job.isRunning()):
            self.timer.stop()
            self.store.close()
        if self.job and self.job.isRunning():
            event.ignore()
            self.status.setText(tr("Wait for the operation to finish."))

    def run(self, work, then, result=None):
        if self.job and self.job.isRunning():
            return
        self.status.setText(tr("Please wait…"))
        self.job = Job(self)
        self.job.work = work
        job = self.job
        job.finished.connect(lambda: setattr(job, "work", None))

        def finish(error):
            self.status.setText(tr("Operation failed · ") + error if error else "")
            if not error:
                then()

        self.job.result.connect(finish, C.Qt.QueuedConnection)
        if result is not None:
            self.job.result.connect(result, C.Qt.QueuedConnection)
        self.job.start()

    def setupCalendar(self):
        self.store = CalendarStore()
        self.date = C.QDate.currentDate()
        self.filter = tr("All")
        self.heading.setTextFormat(C.Qt.RichText)
        self.heading.setStyleSheet("font-weight:700;font-size:28px")
        self.mini = MiniMonth(self.date)
        self.bottom.insertWidget(0, self.mini)
        self.mini.clicked.connect(self.go)
        self.view = Segments()
        for label in [tr("Day"), tr("Week"), tr("Month"), tr("Year")]:
            self.view.addTab(label)
        for index, b in enumerate(self.view.buttons):
            b.setAutoExclusive(True)
            G.QShortcut(
                G.QKeySequence("Ctrl+" + str(index + 1)),
                self,
                activated=lambda i=index: self.view.setCurrentIndex(i),
            )
        self.view.setCurrentIndex(2)
        self.bar.removeWidget(self.heading)
        self.bar.insertWidget(0, tool("add", tr("New event"), self.edit))
        self.bar.insertWidget(
            1,
            menu_button(
                tr("Calendar options"),
                [
                    (tr("Import ICS"), lambda: self.exchange(True)),
                    (tr("Export ICS"), lambda: self.exchange(False)),
                    (tr("Internet Accounts"), self.openAccounts),
                ],
            ),
        )
        self.bar.insertWidget(2, self.view)
        self.search.setMaximumWidth(210)
        self.search.setMinimumWidth(100)
        self.bar.addWidget(self.search)
        self.view.currentChanged.connect(self.render)
        nav = W.QHBoxLayout()
        self.main.insertLayout(1, nav)
        nav.addWidget(self.heading)
        nav.addStretch()
        nav.addWidget(tool("chevron_left", tr("Previous"), lambda: self.step(-1)))
        nav.addWidget(button(tr("Today"), lambda: self.go(C.QDate.currentDate())))
        nav.addWidget(tool("chevron_right", tr("Next"), lambda: self.step(1)))
        self.grid = Grid()
        self.grid.changed.connect(self.load)
        self.grid.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        self.grid.setWordWrap(True)
        self.grid.horizontalHeader().setSectionResizeMode(W.QHeaderView.Stretch)
        self.grid.verticalHeader().setSectionResizeMode(W.QHeaderView.Stretch)
        self.grid.verticalHeader().hide()
        self.grid.cellDoubleClicked.connect(self.pick)
        self.body.addWidget(self.grid)
        self.common()

    def exchange(self, reading):
        import exchange

        try:
            if reading:
                name, _ = W.QFileDialog.getOpenFileName(
                    self, tr("Import events"), "", "iCalendar (*.ics)"
                )
                if name:
                    with open(name, "rb") as stream:
                        count = exchange.import_events(self.store, stream.read(2000001))
                    self.load()
                    self.status.setText(tr("%1 events imported").replace("%1", str(count)))
            else:
                name, _ = W.QFileDialog.getSaveFileName(
                    self,
                    tr("Export visible local events"),
                    "Agenda.ics",
                    "iCalendar (*.ics)",
                )
                if name:
                    Path(name).write_bytes(exchange.export(self.data["entries"]))
        except Exception as exc:
            self.status.setText(tr("Calendar error · ") + str(exc))

    def setupReminders(self):
        self.store = CalendarStore()
        self.date = C.QDate.currentDate()
        self.filter = tr("Today")
        cards = W.QGridLayout()
        self.tools.addLayout(cards)
        self.cards = {}
        for i, (label, color) in enumerate(
            zip(
                [tr("Today"), tr("Scheduled"), tr("All"), tr("Flagged"), tr("Completed")],
                ["#1387ef", "#de4952", "#525861", "#eb851c", "#737f89"],
            )
        ):
            b = SmartList(
                label,
                color,
                ["today", "calendar_today", "inbox", "flag", "check"][i],
                lambda checked=False, key=label: self.choose(key),
            )
            cards.addWidget(b, i // 2, i % 2)
            self.cards[label] = b
        self.tools.addWidget(subtitle(tr("  My Lists")))
        self.empty = W.QLabel(tr("No reminders"), self)
        self.empty.setObjectName("empty")
        self.empty.setAlignment(C.Qt.AlignCenter)
        self.empty.setAttribute(C.Qt.WA_TransparentForMouseEvents)
        self.empty.hide()
        self.tasks = W.QListWidget()
        self.tasks.setObjectName("tasks")
        self.tasks.model().rowsMoved.connect(
            lambda *_: C.QTimer.singleShot(0, self, self.orderTasks)
        )
        self.columns = W.QScrollArea()
        self.columns.setWidgetResizable(True)
        self.body.addWidget(self.columns)
        self.groupBySection = W.QCheckBox(tr("Columns by section"))
        self.groupBySection.toggled.connect(self.render)
        self.groupBySection.setParent(self)
        self.groupBySection.hide()
        menu = menu_button(tr("View"), [(tr("Internet Accounts"), self.openAccounts)])
        action = menu.menu().addAction(tr("Columns by section"))
        action.setCheckable(True)
        action.toggled.connect(self.groupBySection.setChecked)
        self.groupBySection.toggled.connect(action.setChecked)
        self.bar.addWidget(menu)
        self.empty.setParent(self.tasks.viewport())
        self.tasks.setSpacing(2)
        self.body.addWidget(self.tasks)
        self.tasks.itemDoubleClicked.connect(
            lambda i: self.edit(i.data(256)) if i.data(256) else None
        )
        self.tasks.itemChanged.connect(self.complete)
        self.nav.itemClicked.connect(lambda i: self.choose(i.data(256)))
        self.nav.itemActivated.connect(lambda i: self.choose(i.data(256)))
        self.common()

    def common(self):
        if self.mode == "Reminders":
            self.bar.addWidget(tool("add", tr("New reminder"), self.edit))
        G.QShortcut(G.QKeySequence("Ctrl+N"), self, activated=self.edit)
        add = button(
            tr("Add list") if self.mode == "Reminders" else tr("New calendar"),
            self.newlist,
        )
        add.setIcon(icon("add"))
        add.setProperty("symbol", "add")
        add.setObjectName("footer")
        self.bottom.insertWidget(0, add)
        self.nav.setContextMenuPolicy(C.Qt.CustomContextMenu)
        self.nav.customContextMenuRequested.connect(self.listOptions)
        self.nav.itemChanged.connect(self.visibility)
        self.search.textChanged.connect(self.render)
        self.load()
        if self.data["canSync"]:
            self.bottom.addWidget(
                button(tr("Sync"), lambda: self.run(sync, self.load))
            )
        self.timer = C.QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(2500)

    def check(self):
        if not W.QApplication.activeModalWidget():
            data = self.store.handle({})
            if data != self.rawData:
                self.load(snapshot=data)
            elif self.dateToday != C.QDate.currentDate():
                self.dateToday = C.QDate.currentDate()
                self.render()

    def load(self, change=None, snapshot=None):
        try:
            self.rawData = snapshot or self.store.handle(change or {})
            self.dateToday = C.QDate.currentDate()
            self.data = dict(
                self.rawData, entries=[dict(e) for e in self.rawData["entries"]]
            )
        except (ValueError, OSError) as e:
            self.status.setText(str(e))
            return
        with C.QSignalBlocker(self.nav):
            self.nav.clear()
            external = None
            for l in sorted(self.data["lists"], key=lambda x: bool(x.get("external"))):
                if self.mode == "Calendar" and external != bool(l.get("external")):
                    external = bool(l.get("external"))
                    section_item(self.nav, "CalDAV" if external else tr("On this computer"))
                name = (
                    tr("Personal")
                    if l["id"] == "personal" and l["name"] == "Personal"
                    else l["name"]
                )
                item = W.QListWidgetItem(name, self.nav)
                item.setData(256, l["id"])
                if self.mode == "Reminders":
                    item.setIcon(icon("list", l["color"]))
                    count = sum(
                        e["kind"] == "task"
                        and e["list_id"] == l["id"]
                        and not e["completed"]
                        for e in self.data["entries"]
                    )
                    item.setData(258, count)
                    counter = subtitle(str(count))
                    counter.setAlignment(C.Qt.AlignRight | C.Qt.AlignVCenter)
                    counter.setContentsMargins(0, 0, 7, 0)
                    counter.setAttribute(C.Qt.WA_TransparentForMouseEvents)
                    self.nav.setItemWidget(item, counter)
                    item.setSelected(self.filter == l["id"])
                else:
                    item.setForeground(
                        G.QColor(l["color"]).darker(145)
                        if not W.QApplication.instance().theme.state[0]
                        else G.QColor(l["color"])
                    )
                if self.mode == "Calendar":
                    item.setCheckState(C.Qt.Checked if l["visible"] else C.Qt.Unchecked)
        self.render()

    def visibility(self, i):
        self.load(
            dict(
                operation="visibility",
                id=i.data(256),
                visible=i.checkState() == C.Qt.Checked,
            )
        )

    def listOptions(self, point):
        item = self.nav.itemAt(point)
        if not item:
            return
        entry = next((d for d in self.data["lists"] if d["id"] == item.data(256)), None)
        if not entry or entry.get("external"):
            return
        menu = W.QMenu(self)
        rename = menu.addAction(tr("Edit list"))
        delete = menu.addAction(tr("Delete empty list"))
        delete.setEnabled(entry["id"] != "personal")
        action = menu.exec(self.nav.mapToGlobal(point))
        if action == rename:
            self.newlist(entry)
        elif (
            action == delete
            and W.QMessageBox.question(self, tr("Delete list"), entry["name"])
            == W.QMessageBox.Yes
        ):
            self.load(dict(operation="deleteList", id=entry["id"]))
            if self.filter == entry["id"]:
                self.choose(tr("All"))
        menu.deleteLater()

    def newlist(self, entry=None):
        entry = entry or {}
        name, ok = W.QInputDialog.getText(
            self,
            tr("Edit list") if entry else tr("New list"),
            tr("Name"),
            text=entry.get("name", ""),
        )
        if ok and name.strip():
            color = W.QColorDialog.getColor(
                G.QColor(
                    entry.get("color", W.QApplication.instance().theme.colors["accent"])
                ),
                self,
            )
            if color.isValid():
                self.load(
                    dict(
                        operation="saveList",
                        id=entry.get("id"),
                        name=name,
                        color=color.name(),
                    )
                )

    def orderTasks(self):
        items = [self.tasks.item(i) for i in range(self.tasks.count())]
        ids = [i.data(256)["id"] for i in items if i.data(256) and i.data(257) is None]
        if ids:
            self.load(dict(operation="order", ids=ids))

    def choose(self, key):
        self.filter = key
        if key in self.cards:
            self.nav.clearSelection()
        self.render()
        fade(self.tasks, 120)

    def go(self, date):
        self.date = date
        self.render()

    def step(self, n):
        i = self.view.currentIndex()
        self.go(
            self.date.addDays(n * (1 if i == 0 else 7))
            if i < 2
            else self.date.addMonths(n * (1 if i == 2 else 12))
        )

    def render(self):
        for entry in self.data["entries"]:
            entry.setdefault("end_day", entry["day"])
            entry.setdefault("time", "")
            entry.setdefault("end_time", "")
            entry.setdefault("all_day", True)
            entry.setdefault("color", "#1685ed")
        rows = [
            e
            for e in self.data["entries"]
            if self.search.text().casefold()
            in (
                " ".join(
                    [
                        e["title"],
                        e["notes"],
                        *(
                            e.get("details", {}).get(k, "")
                            for k in ("tags", "location", "section", "url")
                        ),
                    ]
                )
            ).casefold()
        ]
        if self.mode == "Reminders":
            today = dt.date.today().isoformat()
            tasks = [e for e in rows if e["kind"] == "task"]

            tasks.sort(
                key=lambda e: e["position"] if e.get("position") is not None else 999999
            )
            grouped = self.groupBySection.isChecked()
            self.tasks.setVisible(not grouped)
            self.columns.setVisible(grouped)
            canMove = (
                self.filter != tr("Today")
                and not grouped
                and not self.search.text()
                and not any(
                    t.get("external") or t.get("details", {}).get("subtasks")
                    for t in tasks
                )
            )
            self.tasks.setDragDropMode(
                W.QAbstractItemView.InternalMove
                if canMove
                else W.QAbstractItemView.NoDragDrop
            )

            def match(e, key):
                if e["completed"]:
                    return key == tr("Completed")
                return (
                    key in (tr("All"), tr("Scheduled"), e["list_id"])
                    or key == tr("Today")
                    and e["day"] == today
                    or key == tr("Flagged")
                    and e.get("details", {}).get("flagged", e["priority"] > 0)
                )

            for key, b in self.cards.items():
                b.updateCount(sum(match(e, key) for e in tasks), key == self.filter)
            color = (
                self.cards[self.filter].color
                if self.filter in self.cards
                else next(
                    (l["color"] for l in self.data["lists"] if l["id"] == self.filter),
                    "#1387ef",
                )
            )
            self.heading.setStyleSheet(f"color:{color};font-weight:700")
            self.empty.setVisible(
                not grouped and not any(match(e, self.filter) for e in tasks)
            )
            self.empty.raise_()
            C.QTimer.singleShot(0, self, self.placeEmpty)
            self.heading.setText(
                next(
                    (
                        (
                            tr("Personal")
                            if l["id"] == "personal" and l["name"] == "Personal"
                            else l["name"]
                        )
                        for l in self.data["lists"]
                        if l["id"] == self.filter
                    ),
                    self.filter,
                )
            )
            with C.QSignalBlocker(self.tasks):
                self.tasks.clear()
                sections = list(
                    dict.fromkeys(
                        t.get("details", {}).get("section") or tr("No section")
                        for t in tasks
                        if match(t, self.filter)
                    )
                )
                for part, low, high in (
                    [(name, 0, 24) for name in sections]
                    if grouped
                    else [(tr("Morning"), 0, 12), (tr("Afternoon"), 12, 18), (tr("Night"), 18, 24)]
                    if self.filter == tr("Today")
                    else [("", 0, 24)]
                ):
                    if part:
                        i = W.QListWidgetItem(part, self.tasks)
                        i.setFlags(C.Qt.ItemIsEnabled)
                        font = i.font()
                        font.setBold(True)
                        i.setFont(font)
                    for e in tasks:
                        if (
                            match(e, self.filter)
                            and (
                                not grouped
                                or part
                                == (e.get("details", {}).get("section") or tr("No section"))
                            )
                            and low <= int((e["time"] or "09")[:2]) < high
                        ):
                            when = C.QDate.fromString(e["day"], C.Qt.ISODate)
                            day = {0: tr("Today"), 1: tr("Tomorrow"), -1: tr("Yesterday")}.get(
                                C.QDate.currentDate().daysTo(when),
                                C.QLocale().toString(when, "dd MMM"),
                            )
                            details = ", ".join(filter(None, [day, e["time"]]))
                            tags = e.get("details", {}).get("tags", "")
                            i = W.QListWidgetItem(
                                e["title"]
                                + "     "
                                + details
                                + ("    " + tags if tags else ""),
                                self.tasks,
                            )
                            if e["priority"] or e.get("details", {}).get("flagged"):
                                i.setIcon(icon("flag", "#ed851c"))
                            i.setData(256, e)
                            for index, child in enumerate(
                                e.get("details", {}).get("subtasks", [])
                            ):
                                sub = W.QListWidgetItem(
                                    "       " + child["title"], self.tasks
                                )
                                sub.setData(256, e)
                                sub.setData(257, index)
                                sub.setCheckState(
                                    C.Qt.Checked if child["done"] else C.Qt.Unchecked
                                )
                            i.setCheckState(
                                C.Qt.Checked if e["completed"] else C.Qt.Unchecked
                            )
            if grouped:
                self.showColumns()
            return
        d = self.date
        self.mini.setSelectedDate(d)
        v = self.view.currentIndex()
        cols = [1, 7, 7, 4][v]
        nr = [1, 1, 6, 3][v]
        start = [
            d,
            d.addDays(-(d.dayOfWeek() % 7)),
            C.QDate(d.year(), d.month(), 1),
            C.QDate(d.year(), 1, 1),
        ][v]
        if v == 2:
            start = start.addDays(-(start.dayOfWeek() % 7))
        self.heading.setText(
            str(d.year())
            if v == 3
            else C.QLocale().toString(d, "MMMM").capitalize()
            + f' <span style="font-weight:400">{d.year()}</span>'
        )
        g = self.grid
        g.setRowCount(0)
        g.clear()
        g.setRowCount(nr)
        g.setColumnCount(cols)
        g.horizontalHeader().setVisible(cols == 7)
        if cols == 7:
            g.setHorizontalHeaderLabels(
                [tr("Sun"), tr("Mon"), tr("Tue"), tr("Wed"), tr("Thu"), tr("Fri"), tr("Sat")]
            )
        g.verticalHeader().setVisible(v < 2)
        g.verticalHeader().setSectionResizeMode(
            W.QHeaderView.Fixed if v < 2 else W.QHeaderView.Stretch
        )
        if v < 2:
            g.setRowCount(25)
            g.setVerticalHeaderLabels(
                [tr("All day")] + [f"{h:02d}:00" for h in range(24)]
            )
            g.horizontalHeader().show()
            g.setHorizontalHeaderLabels(
                [C.QLocale().toString(start.addDays(j), "ddd dd") for j in range(cols)]
            )
            for j in range(cols):
                date = start.addDays(j)
                iso = date.toString(C.Qt.ISODate)
                day = [
                    e
                    for e in rows
                    if not e["completed"] and e["day"] <= iso <= e["end_day"]
                ]
                for h in range(25):
                    g.setRowHeight(h, 48)
                    matches = [
                        e
                        for e in day
                        if (0 if e["all_day"] else int(e["time"][:2]) + 1) == h
                    ]
                    item = W.QTableWidgetItem("\n".join(e["title"] for e in matches))
                    item.setData(256, (date, matches))
                    if matches:
                        color = G.QColor(matches[0]["color"])
                        color.setAlpha(65)
                        item.setBackground(color)
                    g.setItem(h, j, item)
            C.QTimer.singleShot(
                35,
                self,
                lambda: (
                    g.verticalScrollBar().setValue(
                        8
                        if g.verticalScrollMode() == W.QAbstractItemView.ScrollPerItem
                        else 8 * g.rowHeight(0)
                    )
                    if self.view.currentIndex() < 2
                    else None
                ),
            )
            return
        for j in range(cols * nr):
            date = start.addMonths(j) if v == 3 else start.addDays(j)
            iso = date.toString(C.Qt.ISODate)
            end = (
                date.addMonths(1).addDays(-1).toString(C.Qt.ISODate) if v == 3 else iso
            )
            events = [
                e
                for e in rows
                if not e["completed"] and e["day"] <= end and e["end_day"] >= iso
            ]
            label = C.QLocale().toString(date, "MMMM" if v == 3 else "dd").capitalize()
            lines = [
                ("" if e["all_day"] else e["time"] + " ") + e["title"] for e in events
            ]
            i = W.QTableWidgetItem(label + "\n" + "\n".join(lines))
            i.setData(256, (date, events))
            i.setToolTip("\n".join(lines))
            i.setTextAlignment(C.Qt.AlignTop | C.Qt.AlignLeft)
            if date == C.QDate.currentDate():
                i.setForeground(G.QColor("#ee3947"))
            elif events:
                i.setForeground(G.QColor(events[0]["color"]))
            if v == 2 and date.month() != d.month():
                i.setForeground(G.QColor("#999999"))
            if v == 2:
                if date.dayOfWeek() > 5:
                    i.setBackground(G.QColor(128, 128, 138, 18))
                i.setText("")
                g.setCellWidget(
                    j // cols,
                    j % cols,
                    g.month(date, events, date.month() != d.month()),
                )
            g.setItem(j // cols, j % cols, i)

    def showColumns(self):
        content = W.QWidget()
        layout = W.QHBoxLayout(content)
        for index in range(self.tasks.count()):
            item = self.tasks.item(index)
            if not item.data(256):
                panel = section(layout, True)
                title = W.QLabel(item.text())
                title.setTextFormat(C.Qt.PlainText)
                title.setFont(item.font())
                panel.addWidget(title)
                column = W.QListWidget()
                column.setMinimumWidth(260)
                column.setWordWrap(True)
                column.setObjectName("tasks")
                column.itemDoubleClicked.connect(lambda i: self.edit(i.data(256)))
                column.itemChanged.connect(
                    lambda i: C.QTimer.singleShot(
                        0, self, lambda entry=i.clone(): self.complete(entry)
                    )
                )
                panel.addWidget(column)
            else:
                column.addItem(item.clone())
        if not self.tasks.count():
            layout.addWidget(W.QLabel(tr("No reminders")))
        self.columns.setWidget(content)

    def pick(self, r, c):
        date, events = self.grid.item(r, c).data(256)
        if self.view.currentIndex() == 3:
            self.view.setCurrentIndex(2)
            self.go(date)
            return
        self.go(date)
        if not events:
            return self.edit(hour=r - 1 if self.view.currentIndex() < 2 and r else 9)
        options = [str(i + 1) + "  " + e["title"] for i, e in enumerate(events)] + [
            tr("New")
        ]
        name, ok = W.QInputDialog.getItem(self, "Agenda", "Item", options, 0, False)
        if ok:
            self.edit(None if name == tr("New") else events[options.index(name)])

    def complete(self, i):
        e = i.data(256)
        if e and i.data(257) is not None:
            self.load(
                dict(
                    operation="subtask",
                    id=e["id"],
                    index=i.data(257),
                    revision=e["revision"],
                    done=i.checkState() == C.Qt.Checked,
                )
            )
            return
        if e:
            self.load(
                dict(
                    operation="complete",
                    id=e["id"],
                    revision=e["revision"],
                    completed=i.checkState() == C.Qt.Checked,
                )
            )

    def edit(self, e=None, hour=9):
        e = e or {}
        kind = e.get("kind", "task" if self.mode == "Reminders" else "event")
        title = W.QLineEdit(e.get("title", ""))
        notes = W.QPlainTextEdit(e.get("notes", ""))
        lists = W.QComboBox()
        for l in self.data["lists"]:
            lists.addItem(
                tr("Personal")
                if l["id"] == "personal" and l["name"] == "Personal"
                else l["name"],
                l["id"],
            )
        lists.setCurrentIndex(max(0, lists.findData(e.get("list_id", self.filter))))

        def datefield(day, time, h):
            d = W.QDateTimeEdit(
                C.QDateTime(
                    C.QDate.fromString(e[day], C.Qt.ISODate) if e else self.date,
                    C.QTime.fromString(e.get(time, ""), "HH:mm")
                    if e.get(time)
                    else C.QTime(h, 0),
                )
            )
            d.setCalendarPopup(True)
            d.setDisplayFormat(tr("dd/MM/yyyy HH:mm"))
            return d

        start = datefield("day", "time", hour)
        end = datefield("end_day", "end_time", (hour + 1) % 24)
        if not e and hour == 23:
            end.setDate(end.date().addDays(1))
        start.dateTimeChanged.connect(
            lambda value: (
                end.setDateTime(value.addSecs(3600))
                if end.dateTime() <= value
                else None
            )
        )
        allDay = W.QCheckBox()
        allDay.setChecked(e.get("all_day", False))
        priority = W.QSpinBox()
        priority.setRange(0, 3)
        priority.setValue(e.get("priority", 0))
        action = W.QComboBox()
        action.addItems([tr("Save"), tr("Duplicate"), tr("Delete")] if e else [tr("Save")])
        zone = W.QComboBox()
        zone.addItem(tr("Location"), b"")
        for name in C.QTimeZone.availableTimeZoneIds():
            zone.addItem(bytes(name).decode(), bytes(name))
        zone.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        zone.setEditable(True)
        zone.setInsertPolicy(W.QComboBox.NoInsert)
        zone.completer().setFilterMode(C.Qt.MatchContains)
        allDay.toggled.connect(zone.setDisabled)
        zone.setDisabled(allDay.isChecked())
        fields = (
            [(tr("Title"), title), (tr("List"), lists), (tr("Start"), start)]
            + ([(tr("End"), end), (tr("Time zone"), zone)] if kind == "event" else [])
            + [
                (tr("All day"), allDay),
                (tr("Priority"), priority),
                (tr("Notes"), notes),
                (tr("Action"), action),
            ]
        )
        details = e.get("details", {})
        tags = W.QLineEdit(details.get("tags", ""))
        group = W.QLineEdit(details.get("section", ""))
        location = W.QLineEdit(details.get("location", ""))
        url = W.QLineEdit(details.get("url", ""))
        flagged = W.QCheckBox()
        flagged.setChecked(details.get("flagged", e.get("priority", 0) > 0))
        children = W.QPlainTextEdit()
        children.setMaximumHeight(78)
        notes.setMaximumHeight(78)
        children.setPlainText(
            "\n".join(r["title"] for r in details.get("subtasks", []))
        )
        children.setPlaceholderText(tr("One subtask per line"))
        extras = (
            [(tr("Location"), location), ("Link", url)]
            if kind == "event"
            else [
                (tr("Flagged"), flagged),
                (tr("Tags"), tags),
                (tr("Section"), group),
                (tr("Subtasks"), children),
            ]
        )
        alert = W.QComboBox()
        for minutes, label in [
            (0, tr("At time of event")),
            (5, tr("5 minutes before")),
            (15, tr("15 minutes before")),
            (30, tr("30 minutes before")),
            (60, tr("1 hour before")),
            (1440, tr("1 day before")),
            (-1, tr("None")),
        ]:
            alert.addItem(label, minutes)
        alert.setCurrentIndex(max(0, alert.findData(details.get("alertMinutes", 0))))
        if not e.get("external"):
            if kind == "event":
                extras.append((tr("Alert"), alert))
            fields.extend(extras)
        if e:
            for j in range(lists.count()):
                if lists.itemData(j).startswith("caldav-list:") or e.get("external"):
                    lists.model().item(j).setEnabled(lists.itemData(j) == e["list_id"])
        times = W.QSpinBox()
        times.setRange(1, 100)
        interval = W.QComboBox()
        interval.addItems([tr("Daily"), tr("Weekly"), tr("Every two weeks")])
        if not e:
            fields.extend([(tr("Independent occurrences"), times), (tr("Repeat"), interval)])

            def local_only():
                local = not str(lists.currentData()).startswith("caldav-list:")
                if not local:
                    times.setValue(1)
                for _, control in extras:
                    control.setEnabled(local)
                times.setEnabled(local)
                interval.setEnabled(local)

            lists.currentIndexChanged.connect(local_only)
            local_only()
        if not form(self, tr("Event") if kind == "event" else tr("Reminder"), fields):
            return
        key = (
            dict(id=e["id"], revision=e["revision"])
            if e and action.currentIndex() != 1
            else {}
        )
        if action.currentIndex() == 2:
            if W.QMessageBox.question(self, tr("Delete"), e["title"]) == W.QMessageBox.Yes:
                self.load(dict(operation="delete", **key))
            return
        if kind == "event" and not allDay.isChecked():
            index = zone.findText(zone.currentText(), C.Qt.MatchFixedString)
            if index < 0:
                self.status.setText(tr("Invalid time zone."))
                return
            if index:
                origin = C.QTimeZone(zone.itemData(index))
                local = [
                    C.QDateTime(field.date(), field.time(), origin).toLocalTime()
                    for field in (start, end)
                ]
                if not all(d.isValid() for d in local):
                    self.status.setText(tr("This time does not exist in this time zone."))
                    return
                start.setDateTime(local[0])
                end.setDateTime(local[1])
        self.load(
            dict(
                operation="save",
                details=dict(
                    alertMinutes=alert.currentData(),
                    tags=tags.text(),
                    section=group.text(),
                    location=location.text(),
                    url=url.text(),
                    flagged=flagged.isChecked(),
                    subtasks=[
                        dict(
                            title=t.strip(),
                            done=any(
                                r["title"] == t.strip() and r["done"]
                                for r in details.get("subtasks", [])
                            ),
                        )
                        for t in children.toPlainText().splitlines()
                        if t.strip()
                    ],
                ),
                intervalDays=[1, 7, 14][interval.currentIndex()],
                occurrences=times.value(),
                kind=kind,
                title=title.text(),
                listId=lists.currentData(),
                day=start.date().toString(C.Qt.ISODate),
                time=start.time().toString("HH:mm"),
                endDay=(end if kind == "event" else start)
                .date()
                .toString(C.Qt.ISODate),
                endTime=end.time().toString("HH:mm"),
                allDay=allDay.isChecked(),
                priority=priority.value(),
                notes=notes.toPlainText(),
                **key,
            )
        )

    def setupAccounts(self):
        self.search.hide()
        self.resize(720, 500)
        self.heading.setStyleSheet("font-size:20px")
        self.bar.addWidget(
            tool("mail_outline", tr("Add email account"), self.account)
        )
        self.bar.addWidget(tool("calendar_today", tr("Add CalDAV"), self.addDav))
        self.bar.addWidget(tool("settings", tr("Mail settings"), self.editMail))
        self.info = W.QLabel()
        self.info.setWordWrap(True)
        self.info.setTextFormat(C.Qt.PlainText)
        self.info.setAlignment(C.Qt.AlignCenter)
        column = section(self.body, True)
        column.addStretch()
        self.accountHero = W.QLabel()
        column.addWidget(self.accountHero, 0, C.Qt.AlignCenter)
        self.accountTitle = W.QLabel()
        self.accountTitle.setTextFormat(C.Qt.PlainText)
        self.accountTitle.setStyleSheet("font-size:19px;font-weight:600;")
        column.addWidget(self.accountTitle, 0, C.Qt.AlignCenter)
        column.addWidget(self.info)
        add = button(tr("Add account"), self.account)
        add.setDefault(True)
        column.addWidget(add, 0, C.Qt.AlignCenter)
        column.addStretch()
        self.bottom.addWidget(button(tr("Remove account"), self.remove))
        self.nav.currentItemChanged.connect(self.describe)
        self.accounts()

    def editMail(self):
        item = self.nav.currentItem()
        if not item or "dav" in item.data(256):
            self.status.setText(tr("Select an email account."))
            return
        address = item.text()
        signature, paused = post.preferences(address)
        text = W.QPlainTextEdit(signature)
        pause = W.QCheckBox(tr("Pause syncing"))
        pause.setChecked(bool(paused))
        if form(self, address, [(tr("Signature"), text), ("", pause)]):
            with post.db() as db:
                db.execute(
                    "INSERT OR REPLACE INTO preferences VALUES(?,?,?)",
                    (address, text.toPlainText(), pause.isChecked()),
                )
            self.describe()

    def addDav(self):
        fields = [W.QLineEdit() for _ in range(4)]
        fields[-1].setEchoMode(W.QLineEdit.Password)
        if form(
            self,
            "CalDAV",
            list(zip([tr("Name"), tr("Collection HTTPS URL"), tr("Username"), tr("Password")], fields)),
        ):
            args = [f.text() for f in fields]
            self.run(lambda: dav.add(*args), self.accounts)

    def accounts(self):
        self.nav.clear()
        for enabled in dav.root().glob("qi_*/enabled"):
            item = W.QListWidgetItem(enabled.read_text(), self.nav)
            item.setIcon(icon("calendar_today"))
            item.setData(256, {"dav": str(enabled.parent)})
        for a in post.accounts():
            item = W.QListWidgetItem(a["address"], self.nav)
            item.setIcon(icon("mail_outline"))
            item.setData(256, dict(a))
        self.nav.setCurrentRow(0)
        self.describe()

    def describe(self, *args):
        item = self.nav.currentItem()
        self.accountTitle.setText(item.text() if item else tr("Internet Accounts"))
        mark = png(
            "calendar_today" if item and "dav" in item.data(256) else "mail_outline",
            W.QApplication.instance().theme.colors["accent"],
            36,
        )
        mark.setDevicePixelRatio(1.5)
        self.accountHero.setPixmap(mark)
        if item and "dav" in item.data(256):
            self.info.setText(item.text() + tr("\n\nCalDAV · Calendar and Reminders"))
            return
        self.info.setText(
            (
                (
                    tr("Mail · Syncing paused\n\n")
                    if post.preferences(item.text())[1]
                    else "Mail\n\n"
                )
                + "IMAP  "
                + item.data(256)["incoming"]
                + "\nSMTP  "
                + item.data(256)["outgoing"]
                if item
                else tr("Add an email account to get started.")
            )
            + tr("\n\nUse a CalDAV account to sync Calendar and Reminders.")
        )

    def remove(self):
        item = self.nav.currentItem()
        if item and "dav" in item.data(256):
            path = Path(item.data(256)["dav"])
            if (
                W.QMessageBox.question(
                    self,
                    tr("Disconnect"),
                    tr("Keep the local copy and disconnect this collection?"),
                )
                == W.QMessageBox.Yes
            ):
                self.run(lambda: dav.remove(path), self.accounts)
            return
        if (
            not item
            or W.QMessageBox.question(
                self,
                tr("Remove account"),
                tr("Also delete the cached messages on this computer?"),
            )
            != W.QMessageBox.Yes
        ):
            return
        addr = item.text()

        def work():
            post.secret(addr, "clear")
            with post.db() as db:
                for table in [
                    "messages",
                    "categories",
                    "drafts",
                    "preferences",
                    "flags",
                    "accounts",
                ]:
                    db.execute("DELETE FROM " + table + " WHERE address=?", (addr,))

        self.run(work, self.accounts)

    def account(self):
        if self.sheet is not None:
            return
        if self.mode == "Mail":
            self.welcome.hide()
        self.surface.setEnabled(False)
        self.sheet = AccountSheet(self)

    def setupMail(self):
        self.resize(1130, 690)
        self.heading.hide()
        self.bar.takeAt(1)
        self.mailTitle = W.QLabel(tr("All Inboxes"))
        self.mailTitle.setStyleSheet("font-weight:650;font-size:15px")
        self.mailTitle.setTextFormat(C.Qt.PlainText)
        self.mailTitle.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Preferred)
        self.mailCount = subtitle("")
        titles = section(self.bar, True)
        titles.setSpacing(1)
        titles.addWidget(self.mailTitle)
        titles.addWidget(self.mailCount)
        self.bar.setStretchFactor(titles, 1)
        self.mailTitle.setMinimumWidth(144)
        self.actions = []
        for symbol, label, fn in [
            ("mail_outline", tr("Get mail"), self.fetch),
            ("create", tr("Compose"), self.compose),
            ("archive", tr("Archive"), lambda: self.moveMessage(r"\archive")),
            (
                "delete_outline",
                tr("Move to Trash"),
                lambda: self.moveMessage(r"\trash"),
            ),
            ("report", tr("Move to Spam"), lambda: self.moveMessage(r"\junk")),
            ("reply", tr("Reply"), lambda: self.compose(True)),
            (
                "reply_all",
                tr("Reply all"),
                lambda: self.compose(True, reply_all=True),
            ),
            ("forward", tr("Forward"), lambda: self.compose(forward=True)),
            ("outlined_flag", tr("Flag"), self.mark),
            ("attach_file", tr("Save attachments"), self.savefile),
        ]:
            b = tool(symbol, label, fn)
            self.bar.addWidget(b)
            self.actions.append(b)
        more = menu_button(
            tr("More"),
            [
                (tr("Mark as read or unread"), lambda: self.mark(True)),
                (tr("Sender category"), self.classify),
                (tr("Add account"), self.account),
                (tr("Internet Accounts"), self.openAccounts),
            ],
        )
        self.compactActions = []
        for index in (3, 4, 6, 7, 8, 9):
            control = self.actions[index]
            action = more.menu().addAction(control.toolTip(), control.click)
            control.setMinimumWidth(0)
            control.setSizePolicy(W.QSizePolicy.Preferred, W.QSizePolicy.Fixed)
            self.compactActions.append((control, action))
        self.bar.addWidget(more)
        self.search.setMinimumWidth(104)
        self.search.setMaximumWidth(200)
        self.bar.addWidget(self.search)
        self.search.setPlaceholderText(tr("Search Mail"))
        self.box = Segments()
        self.box.setAccessibleName(tr("Categories"))
        for i, (name, symbol) in enumerate(
            [
                (tr("Primary"), "inbox"),
                (tr("Transactions"), "archive"),
                (tr("Updates"), "refresh"),
                (tr("Promotions"), "label"),
                (tr("All mail"), "mail_outline"),
            ]
        ):
            self.box.addTab(name)
            b = self.box.buttons[i]
            b.setMinimumWidth(33)
            b.setText("")
            b.setIcon(icon(symbol))
            b.setProperty("symbol", symbol)
            b.setToolTip(name)
            b.setAccessibleName(name)
        self.box.setCurrentIndex(4)
        self.messages = W.QListWidget()
        self.messages.setObjectName("messages")
        self.messages.setVerticalScrollMode(W.QAbstractItemView.ScrollPerPixel)
        self.messages.setHorizontalScrollBarPolicy(C.Qt.ScrollBarAlwaysOff)
        self.messages.setMinimumWidth(230)
        self.reader = Reader()
        self.reader.setOpenLinks(False)
        self.reader.setMinimumWidth(170)
        self.reader.setFrameShape(W.QFrame.NoFrame)
        self.split = W.QSplitter()
        self.split.setChildrenCollapsible(False)
        self.split.setHandleWidth(1)
        self.mailColumn = W.QWidget()
        column = W.QVBoxLayout(self.mailColumn)
        column.setContentsMargins(0, 0, 7, 0)
        column.addWidget(self.box)
        column.addWidget(self.messages)
        self.split.addWidget(self.mailColumn)
        self.pages = W.QStackedWidget()
        self.pages.addWidget(self.reader)
        self.blank = W.QLabel(tr("No message selected"))
        self.blank.setObjectName("empty")
        self.blank.setAlignment(C.Qt.AlignCenter)
        self.blank.setWordWrap(True)
        self.pages.addWidget(self.blank)
        self.split.addWidget(self.pages)
        self.split.setStretchFactor(0, 0)
        self.split.setStretchFactor(1, 1)
        self.split.setSizes([310, 590])
        self.body.addWidget(self.split)
        self.split.splitterMoved.connect(
            lambda pos, _: self.mailPrefs.setValue("listWidth", pos)
        )
        self.mailPrefs = C.QSettings("Quickintosh", "Mail")
        self.welcome = W.QWidget()
        welcome = W.QVBoxLayout(self.welcome)
        welcome.addStretch()
        hero = self.hero = W.QLabel()
        hero.setPixmap(
            png(
                "mail_outline", W.QApplication.instance().theme.colors["accent"], 40
            ).scaled(62, 62, C.Qt.KeepAspectRatio, C.Qt.SmoothTransformation)
        )
        welcome.addWidget(hero, 0, C.Qt.AlignCenter)
        title = W.QLabel(tr("Welcome to Mail"))
        title.setStyleSheet("font-size:25px;font-weight:600")
        welcome.addWidget(title, 0, C.Qt.AlignCenter)
        welcome.addWidget(
            subtitle(tr("Add an account to send and receive email.")),
            0,
            C.Qt.AlignCenter,
        )
        welcome.addSpacing(10)
        add = button(tr("Add account"), self.account)
        add.setDefault(True)
        welcome.addWidget(add, 0, C.Qt.AlignCenter)
        welcome.addStretch()
        self.body.addWidget(self.welcome)
        accounts = button(tr("Internet Accounts"), self.openAccounts)
        accounts.setObjectName("footer")
        accounts.setIcon(icon("settings"))
        accounts.setProperty("symbol", "settings")
        self.bottom.addWidget(accounts)
        self.rows = []
        self.mailAccount = None
        self.mailFolder = "INBOX"
        self.collapsed = set()
        self.accountsById = {a["address"]: dict(a) for a in post.accounts(active=True)}
        self.nav.itemClicked.connect(self.chooseMailbox)
        G.QShortcut(
            G.QKeySequence("Return"),
            self.nav,
            activated=lambda: self.chooseMailbox(self.nav.currentItem()),
        ).setContext(C.Qt.WidgetShortcut)
        self.messages.currentRowChanged.connect(self.read)
        self.search.textChanged.connect(self.listmail)
        self.box.currentChanged.connect(self.listmail)
        self.listmail()
        self.accountWatch = C.QTimer(self)
        self.accountWatch.timeout.connect(self.refreshAccounts)
        self.accountWatch.start(5000)
        G.QShortcut(G.QKeySequence("Ctrl+N"), self, activated=self.compose)
        if self.accountsById:
            self.fetch()

    def compactMail(self):
        narrow = self.width() < (810 if self.sidePanel.isHidden() else 970)
        for control, action in self.compactActions:
            control.setVisible(not narrow)
            action.setVisible(narrow)
            action.setEnabled(control.isEnabled())

    def mailNavigation(self):
        self.nav.clear()
        with post.db() as db:
            counts = {
                (r[0], r[1]): r[2]
                for r in db.execute(
                    "SELECT address,folder,sum(unread) FROM flags GROUP BY address,folder"
                )
                if r[0] in self.accountsById
            }
        accent = W.QApplication.instance().theme.colors["accent"]

        def add(name, key, symbol, account=None):
            count = (
                counts.get((account, key), 0)
                if account
                else sum(n for (_, k), n in counts.items() if k == key)
            )
            item = W.QListWidgetItem(icon(symbol, accent), name, self.nav)
            if count:
                counter = subtitle(str(count))
                counter.setContentsMargins(0, 0, 7, 0)
                counter.setAlignment(C.Qt.AlignRight | C.Qt.AlignVCenter)
                counter.setAttribute(C.Qt.WA_TransparentForMouseEvents)
                self.nav.setItemWidget(item, counter)
            item.setData(256, (account, key, name))
            if (account, key) == (self.mailAccount, self.mailFolder):
                self.nav.setCurrentItem(item)
                self.mailTitle.setText(name)

        section_item(self.nav, tr("Favorites"))
        add(tr("All Inboxes"), "INBOX", "inbox")
        add(tr("Flagged"), "flagged", "flag")
        add(tr("Drafts"), "drafts", "drafts")
        add(tr("Sent"), r"\sent", "send")
        for account in self.accountsById:
            item = section_item(self.nav, account)
            item.setToolTip(account)
            item.setData(256, (account, "toggle", account))
            item.setIcon(
                icon("chevron_right" if account in self.collapsed else "expand_more")
            )
            if account in self.collapsed:
                continue
            for name, key, symbol in [
                (tr("Inbox"), "INBOX", "inbox"),
                (tr("Sent"), r"\sent", "send"),
                (tr("File"), r"\archive", "archive"),
                (tr("Trash"), r"\trash", "delete_outline"),
                ("Spam", r"\junk", "report"),
            ]:
                add(name, key, symbol, account)

    def chooseMailbox(self, item):
        if not item or not item.data(256):
            return
        account, key, name = item.data(256)
        if key == "toggle":
            self.collapsed.symmetric_difference_update({account})
            self.mailNavigation()
            return
        if key == "drafts":
            self.drafts()
            self.mailNavigation()
            return
        self.mailAccount, self.mailFolder = account, key
        self.mailTitle.setText(name)
        self.listmail()
        if key != "flagged":
            self.fetch()

    def refreshAccounts(self):
        updated = {a["address"]: dict(a) for a in post.accounts(active=True)}
        if self.accountsById == updated:
            return
        self.accountsById = updated
        if self.mailAccount not in updated:
            self.mailAccount, self.mailFolder = None, "INBOX"
        self.listmail()
        if updated:
            self.fetch()

    def fetch(self):
        folder = self.mailFolder if self.mailFolder != "flagged" else "INBOX"
        accounts = [
            a
            for key, a in self.accountsById.items()
            if not self.mailAccount or key == self.mailAccount
        ]
        if accounts:
            self.run(lambda: [post.refresh(a, folder) for a in accounts], self.listmail)

    def listmail(self):
        current = self.messages.currentRow()
        keep = (
            tuple(
                self.rows[current][0][k]
                for k in ("address", "folder", "validity", "uid")
            )
            if 0 <= current < len(self.rows)
            else None
        )
        self.messages.clear()
        self.rows = []
        self.mailNavigation()
        with post.db() as db:
            self.populate(db)
        configured = bool(self.accountsById)
        self.welcome.setVisible(not configured and self.sheet is None)
        self.split.setVisible(configured)
        self.split.handle(1).setEnabled(configured and bool(self.rows))
        self.split.setHandleWidth(1)
        self.split.handle(1).setAttribute(
            C.Qt.WA_TransparentForMouseEvents, not self.rows
        )
        self.split.handle(1).setCursor(
            C.Qt.SplitHCursor if self.rows else C.Qt.ArrowCursor
        )
        width = max(
            230,
            min(self.width() - 420, self.mailPrefs.value("listWidth", 310, type=int)),
        )
        self.split.setSizes([width, max(200, self.split.width() - width)])
        unread = sum(bool(row["unread"]) for row, _ in self.rows)
        self.mailCount.setText(
            (tr("1 conversation") if len(self.rows) == 1 else tr("%1 conversations").replace("%1", str(len(self.rows))))
            + (" · " + tr("%1 unread").replace("%1", str(unread)) if unread else "")
        )
        self.search.setEnabled(configured)
        if keep:
            for index, (row, _) in enumerate(self.rows):
                if (
                    tuple(row[k] for k in ("address", "folder", "validity", "uid"))
                    == keep
                ):
                    self.messages.setCurrentRow(index)
                    break
        self.read()

    def populate(self, db):
        self.threads = {}
        for row in db.execute(
            "SELECT m.*,f.unread,f.star FROM messages m LEFT JOIN flags f USING(address,folder,validity,uid) WHERE ((?='flagged' AND f.star=1) OR m.folder=?) AND m.address NOT IN (SELECT address FROM preferences WHERE paused=1) ORDER BY m.rowid DESC",
            (self.mailFolder, self.mailFolder),
        ):
            if row["address"] not in self.accountsById or (
                self.mailAccount and row["address"] != self.mailAccount
            ):
                continue
            msg = post.parse(row["raw"])
            sender = str(msg.get("From", ""))
            subject = str(msg.get("Subject", ""))
            saved = db.execute(
                "SELECT category FROM categories WHERE address=? AND sender=?",
                (row["address"], sender),
            ).fetchone()
            if self.box.currentIndex() not in (
                4,
                saved[0] if saved else post.category(msg),
            ):
                continue
            query = self.search.text().casefold()
            if query and query not in (sender + " " + subject).casefold():
                body = msg.get_body(preferencelist=("plain", "html"))
                if not body or query not in post.content(body).casefold():
                    continue
            key = post.thread_key(row["address"], msg, row["uid"])
            group = self.threads.setdefault(key, [])
            group.append((row, msg))
            if len(group) > 1:
                continue
            self.rows.append((row, msg))
            preview(self.messages, row, msg)
        self.messages.setCurrentRow(-1)

    def read(self, *args):
        idx = self.messages.currentRow()
        for i, b in enumerate(self.actions):
            b.setEnabled(bool(self.accountsById) and (i < 2 or idx >= 0))
        self.compactMail()
        self.pages.setCurrentWidget(self.reader if idx >= 0 else self.blank)
        if idx < 0:
            self.reader.clear()
            self.blank.setText(
                tr("No message selected")
                if self.rows
                else tr("No messages found")
                if self.search.text()
                else tr("No messages in this mailbox")
            )
            return
        row, msg = self.rows[idx]
        self.reader.clear()
        for _, message in self.threads[
            post.thread_key(row["address"], msg, row["uid"])
        ]:
            self.displayMessage(message)
            self.reader.moveCursor(G.QTextCursor.End)
            files = [
                part.get_filename() or tr("Attachment") for part in message.iter_attachments()
            ]
            if files:
                self.reader.insertPlainText(tr("\n\nAttachments · ") + ", ".join(files))
            self.reader.insertPlainText("\n\n")
        self.reader.moveCursor(G.QTextCursor.Start)

    def displayMessage(self, msg):
        part = msg.get_body(preferencelist=("plain", "html"))
        self.reader.setFontPointSize(16)
        self.reader.setFontWeight(700)
        self.reader.insertPlainText(str(msg.get("Subject", "")) + "\n")
        self.reader.setFontPointSize(10)
        self.reader.setFontWeight(400)
        self.reader.insertPlainText(
            str(msg.get("From", ""))
            + "    "
            + time_label(msg)
            + "\nPara: "
            + str(msg.get("To", ""))
            + "\n\n"
        )
        if part:
            if part.get_content_type() == "text/html":
                self.reader.insertHtml(post.content(part))
            else:
                self.reader.insertPlainText(post.content(part))
        self.reader.moveCursor(G.QTextCursor.End)

    def classify(self):
        if self.messages.currentRow() < 0:
            return
        row, msg = self.rows[self.messages.currentRow()]
        labels = [b.toolTip() for b in self.box.buttons[:4]]
        v, ok = W.QInputDialog.getItem(
            self, tr("Category"), tr("Messages from this sender"), labels, 0, False
        )
        if ok:
            with post.db() as db:
                db.execute(
                    "INSERT OR REPLACE INTO categories VALUES(?,?,?)",
                    (row["address"], str(msg.get("From", "")), labels.index(v)),
                )
            self.listmail()

    def mark(self, read=False):
        if self.messages.currentRow() < 0:
            return
        row, _ = self.rows[self.messages.currentRow()]
        account = self.accountsById[row["address"]]
        self.run(
            lambda: post.flag(
                account,
                row,
                r"\Seen" if read else r"\Flagged",
                bool(row["unread"]) if read else not row["star"],
            ),
            self.listmail,
        )

    def savefile(self):
        if self.messages.currentRow() < 0:
            return
        for part in self.rows[self.messages.currentRow()][1].iter_attachments():
            name, _ = W.QFileDialog.getSaveFileName(
                self, tr("Save attachment"), Path(part.get_filename() or "anexo").name
            )
            if name:
                Path(name).write_bytes(part.get_payload(decode=True))

    def moveMessage(self, target):
        if self.messages.currentRow() < 0:
            return
        row, msg = self.rows[self.messages.currentRow()]
        if (
            target == r"\trash"
            and W.QMessageBox.question(
                self, "Mail", tr("Move the latest message to Trash?")
            )
            != W.QMessageBox.Yes
        ):
            return
        self.run(
            lambda: post.move(self.accountsById[row["address"]], row, target),
            self.listmail,
        )

    def drafts(self):
        with post.db() as db:
            rows = db.execute("SELECT * FROM drafts ORDER BY rowid DESC").fetchall()
        if not rows:
            self.status.setText(tr("No drafts"))
            return
        labels = [
            f"{i + 1}  {r['subject']}  ·  {r['recipient']}" for i, r in enumerate(rows)
        ]
        value, ok = W.QInputDialog.getItem(
            self, tr("Drafts"), tr("Message"), labels, 0, False
        )
        if ok:
            self.compose(saved=rows[labels.index(value)])

    def compose(self, reply=False, forward=False, saved=None, reply_all=False):
        import uuid

        identifier = saved["id"] if saved else str(uuid.uuid4())
        if self.sheet is not None:
            return
        if not self.accountsById:
            self.account()
            return
        sender = W.QComboBox()
        sender.addItems(list(self.accountsById))
        to = W.QLineEdit()
        sub = W.QLineEdit()
        body = Editor()
        files = []
        if saved:
            sender.setCurrentText(saved["address"])
            to.setText(saved["recipient"])
            sub.setText(saved["subject"])
            body.setHtml(saved["body"])
        if reply or forward:
            if self.messages.currentRow() < 0:
                return
            row, msg = self.rows[self.messages.currentRow()]
            sender.setCurrentText(row["address"])
            to.setText(str(msg.get("Reply-To", msg.get("From", ""))))
            sub.setText("Re: " + str(msg.get("Subject", "")))
            if reply_all:
                from email.utils import getaddresses

                addresses = getaddresses(
                    [to.text(), str(msg.get("To", "")), str(msg.get("Cc", ""))]
                )
                to.setText(
                    ", ".join(
                        dict.fromkeys(
                            a
                            for _, a in addresses
                            if a and a.casefold() != row["address"].casefold()
                        )
                    )
                )
            if forward:
                to.clear()
                sub.setText("Fwd: " + str(msg.get("Subject", "")))
                body.setPlainText(self.reader.toPlainText())

        initial = [(to.text(), sub.text(), body.toHtml())]

        def save():
            initial[0] = (to.text(), sub.text(), body.toHtml())
            post.draft(
                sender.currentText(), to.text(), sub.text(), body.toHtml(), identifier
            )
            self.status.setText(tr("Draft saved without attachments"))

        def sent():
            with post.db() as db:
                db.execute("DELETE FROM drafts WHERE id=?", (identifier,))
            self.status.setText(tr("Message sent"))

        controls = W.QWidget()
        toolbar = W.QHBoxLayout(controls)
        toolbar.setContentsMargins(0, 0, 0, 0)
        attach = button(tr("Attach"), lambda: add_files())

        def add_files():
            files.extend(W.QFileDialog.getOpenFileNames(self)[0])
            attach.setText(tr("Attachments (%1)").replace("%1", str(len(files))))
            attach.setToolTip("\n".join(Path(f).name for f in files))

        def signature():
            body.moveCursor(G.QTextCursor.End)
            body.insertPlainText("\n\n" + post.preferences(sender.currentText())[0])

        for widget in [
            button(
                tr("Bold"),
                lambda: body.setFontWeight(400 if body.fontWeight() >= 600 else 700),
            ),
            button(tr("Italic"), lambda: body.setFontItalic(not body.fontItalic())),
            button(tr("Signature"), signature),
            attach,
        ]:
            toolbar.addWidget(widget)
        if not form(
            self,
            tr("New message"),
            [
                (tr("From"), sender),
                (tr("To"), to),
                (tr("Subject"), sub),
                ("", body),
                ("", controls),
                ("", button(tr("Save draft without attachments"), save)),
            ],
        ):
            if (to.text(), sub.text(), body.toHtml()) != initial[0] or files:
                if (
                    W.QMessageBox.question(
                        self,
                        tr("Draft"),
                        tr("Save changes as a draft without attachments?"),
                    )
                    == W.QMessageBox.Yes
                ):
                    save()
            return
        args = (
            self.accountsById[sender.currentText()],
            to.text(),
            sub.text(),
            body.toPlainText(),
            body.toHtml(),
            files,
            msg if reply else None,
        )
        save()
        self.run(lambda: post.send(*args), sent)


class Editor(W.QTextEdit):
    def loadResource(self, kind, url):
        return C.QByteArray()


class Reader(W.QTextBrowser):
    def loadResource(self, kind, url):
        return C.QByteArray()


def sync():
    store = CalendarStore()
    try:
        store.handle({"operation": "sync"})
    finally:
        store.close()


def set_locale():
    """Dates in the shell's language; English keeps the system's own formats."""
    code = language()
    if code != "en":
        C.QLocale.setDefault(C.QLocale(code))
    elif C.QLocale.system().language() != C.QLocale.English:
        C.QLocale.setDefault(C.QLocale("en_US"))


def application():
    os.umask(0o077)
    os.environ.setdefault(
        "QUICKINTOSH_TRAFFIC_ASSETS", str(ROOT / "assets/window-controls")
    )
    set_locale()
    app = W.QApplication(sys.argv)
    app.setFont(G.QFont("SF Pro Text", 10))
    app.theme = Theme(app)
    app.theme.changed.connect(lambda: style(app))
    style(app)
    return app


if __name__ == "__main__":
    app = application()
    mode = sys.argv[1]
    app.setDesktopFileName("org.quickintosh." + mode)
    win = App(mode)
    win.show()
    win.exportMenu()
    sys.exit(app.exec())
