"""Quickintosh personal applications, each launched in its own Qt process."""

import os, sys, datetime as dt
from pathlib import Path
from PySide6 import QtCore as C, QtWidgets as W, QtGui as G
import post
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


def button(label, slot):
    b = W.QPushButton(label)
    b.clicked.connect(lambda: slot())
    return b


def section(layout, vertical=False):
    box = W.QVBoxLayout() if vertical else W.QHBoxLayout()
    layout.addLayout(box)
    return box


def form(parent, title, fields):
    d = W.QDialog(parent)
    d.setWindowTitle(title)
    l = W.QFormLayout(d)
    for k, v in fields:
        l.addRow(k, v)
    b = W.QDialogButtonBox(W.QDialogButtonBox.Ok | W.QDialogButtonBox.Cancel)
    b.accepted.connect(d.accept)
    b.rejected.connect(d.reject)
    l.addRow(b)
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
        self.setWindowFlag(C.Qt.FramelessWindowHint)
        self.resizeGrip = W.QSizeGrip(self)
        self.resize(1080, 690)
        self.setWindowTitle(
            dict(
                Calendar="Calendário",
                Reminders="Lembretes",
                Mail="Mail",
                Accounts="Contas de Internet",
            )[mode]
        )
        self.native = NativeWindow(self)
        self.minimize = (
            self.native.minimize
            if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
            else self.showMinimized
        )
        self.job = None
        row = W.QHBoxLayout(self)
        row.setContentsMargins(8, 8, 8, 8)
        row.setSpacing(14)
        self.left = W.QFrame()
        self.left.setObjectName("left")
        self.left.setFixedWidth(236)
        row.addWidget(self.left)
        side = W.QVBoxLayout(self.left)
        lights = Drag()
        bar = W.QHBoxLayout(lights)
        bar.setContentsMargins(6, 4, 6, 4)
        for kind, slot in [
            ("close", self.close),
            ("minimize", self.minimize),
            ("maximize", self.native.toggle_maximize),
        ]:
            b = TrafficButton(kind)
            b.clicked.connect(slot)
            bar.addWidget(b)
        self.native.maximizedChanged.connect(b.setMaximized)
        b.entered.connect(self.native.refresh_maximized)
        G.QShortcut(G.QKeySequence("F11"), self, activated=self.native.toggle_maximize)
        bar.addStretch()
        side.addWidget(lights)
        self.search = W.QLineEdit()
        self.search.setPlaceholderText("Buscar")
        self.sidePanel = W.QWidget()
        self.sidePanel.setLayout(W.QVBoxLayout())
        self.sidePanel.layout().setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.sidePanel, 1)
        side = self.sidePanel.layout()
        self.collapse = button("Ocultar", self.toggleSidebar)
        self.collapse.setFocusPolicy(C.Qt.NoFocus)
        self.collapse.setAccessibleName("Alternar barra lateral")
        bar.addWidget(self.collapse)
        G.QShortcut(G.QKeySequence("Ctrl+Shift+S"), self, activated=self.toggleSidebar)
        side.addWidget(self.search)
        self.tools = section(side, True)
        self.nav = W.QListWidget()
        side.addWidget(self.nav, 1)
        self.bottom = section(side, True)
        if mode != "Accounts":
            self.bottom.addWidget(
                button(
                    "Contas de Internet",
                    lambda: C.QProcess.startDetached("quickintosh-accounts", []),
                )
            )
        self.main = section(row, True)
        header = Drag()
        self.bar = W.QHBoxLayout(header)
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
        self.main.addWidget(self.status)
        self.main.setStretchFactor(self.body, 1)
        getattr(self, "setup" + mode)()
        G.QShortcut(G.QKeySequence("Ctrl+W"), self, activated=self.close)
        G.QShortcut(G.QKeySequence("Ctrl+F"), self, activated=self.find)

    def exportMenu(self):
        from appmenu import AppMenu

        file = []
        view = [("Alternar barra lateral", self.toggleSidebar)]
        if self.mode in ("Calendar", "Reminders"):
            file.extend([("Novo", self.edit), ("Nova lista", self.newlist)])
        if self.mode == "Calendar":
            file.extend(
                [
                    ("Importar ICS", lambda: self.exchange(True)),
                    ("Exportar ICS", lambda: self.exchange(False)),
                ]
            )
            view.extend(
                (name, lambda i=i: self.view.setCurrentIndex(i))
                for i, name in enumerate(["Dia", "Semana", "Mês", "Ano"])
            )
        if self.mode == "Mail":
            file.extend(
                [
                    ("Escrever", self.compose),
                    ("Receber", self.fetch),
                    ("Rascunhos", self.drafts),
                ]
            )
        if self.mode == "Accounts":
            file.extend([("Mail", self.account), ("CalDAV", self.addDav)])
        else:
            view.append(("Buscar", self.find))
        file.append(("Fechar", self.close))
        self.nativeMenu = AppMenu(
            [
                ("Arquivo", file),
                ("Visualizar", view),
                (
                    "Janela",
                    [
                        ("Minimizar", self.minimize),
                        ("Zoom", self.native.toggle_maximize),
                    ],
                ),
            ],
            self,
        )

    def toggleSidebar(self):
        hidden = not self.sidePanel.isHidden()
        self.sidePanel.setVisible(not hidden)
        self.collapse.setText("Mostrar" if hidden else "Ocultar")
        if hidden:
            self.bar.insertWidget(0, self.left)
            self.left.setFixedWidth(178)
        else:
            self.layout().insertWidget(0, self.left)
            self.left.setFixedWidth(236)

    def find(self):
        if self.sidePanel.isHidden():
            self.toggleSidebar()
        self.search.setFocus()

    def resizeEvent(self, event):
        self.resizeGrip.move(
            self.width() - self.resizeGrip.width(),
            self.height() - self.resizeGrip.height(),
        )
        self.resizeGrip.raise_()

    def closeEvent(self, event):
        if not (self.job and self.job.isRunning()):
            self.native.cleanup()
        if hasattr(self, "store") and not (self.job and self.job.isRunning()):
            self.timer.stop()
            self.store.close()
        if self.job and self.job.isRunning():
            event.ignore()
            self.status.setText("Aguarde o fim da operação.")

    def run(self, work, then):
        if self.job and self.job.isRunning():
            return
        self.status.setText("Aguarde…")
        self.job = Job(self)
        self.job.work = work
        self.job.finished.connect(
            lambda: (
                setattr(self.job, "work", None) if not self.job.isRunning() else None
            )
        )

        def finish(error):
            self.status.setText("Falha na operação · " + error if error else "")
            if not error:
                then()

        self.job.result.connect(finish, C.Qt.QueuedConnection)
        self.job.start()

    def setupCalendar(self):
        self.store = CalendarStore()
        self.date = C.QDate.currentDate()
        self.filter = "Todos"
        self.mini = W.QCalendarWidget()
        self.mini.setVerticalHeaderFormat(W.QCalendarWidget.NoVerticalHeader)
        self.mini.setGridVisible(False)
        self.mini.setStyleSheet(
            "QWidget#qt_calendar_navigationbar {background:transparent;} QToolButton {color:palette(text);}"
        )
        self.mini.setMaximumHeight(204)
        self.mini.setMinimumWidth(0)
        self.bottom.insertWidget(0, self.mini)
        self.mini.clicked.connect(self.go)
        self.view = Segments()
        for label in ["Dia", "Semana", "Mês", "Ano"]:
            self.view.addTab(label)
        for index, b in enumerate(self.view.buttons):
            b.setAutoExclusive(True)
            G.QShortcut(
                G.QKeySequence("Ctrl+" + str(index + 1)),
                self,
                activated=lambda i=index: self.view.setCurrentIndex(i),
            )
        self.view.setCurrentIndex(2)
        self.bar.addWidget(self.view)
        self.view.currentChanged.connect(self.render)
        for label, fn in [
            ("Anterior", lambda: self.step(-1)),
            ("Hoje", lambda: self.go(C.QDate.currentDate())),
            ("Próximo", lambda: self.step(1)),
        ]:
            self.bar.addWidget(button(label, fn))
        self.grid = Grid()
        self.grid.changed.connect(self.load)
        self.grid.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        self.grid.setWordWrap(True)
        self.grid.horizontalHeader().setSectionResizeMode(W.QHeaderView.Stretch)
        self.grid.verticalHeader().setSectionResizeMode(W.QHeaderView.Stretch)
        self.grid.verticalHeader().hide()
        self.grid.cellDoubleClicked.connect(self.pick)
        self.body.addWidget(self.grid)
        files = section(self.bottom)
        files.addWidget(button("Importar ICS", lambda: self.exchange(True)))
        files.addWidget(button("Exportar ICS", lambda: self.exchange(False)))
        self.common()

    def exchange(self, reading):
        import exchange

        try:
            if reading:
                name, _ = W.QFileDialog.getOpenFileName(
                    self, "Importar eventos", "", "iCalendar (*.ics)"
                )
                if name:
                    with open(name, "rb") as stream:
                        count = exchange.import_events(self.store, stream.read(2000001))
                    self.load()
                    self.status.setText(f"{count} eventos importados")
            else:
                name, _ = W.QFileDialog.getSaveFileName(
                    self,
                    "Exportar eventos locais visíveis",
                    "Agenda.ics",
                    "iCalendar (*.ics)",
                )
                if name:
                    Path(name).write_bytes(exchange.export(self.data["entries"]))
        except Exception as exc:
            self.status.setText("Erro de calendário · " + str(exc))

    def setupReminders(self):
        self.store = CalendarStore()
        self.date = C.QDate.currentDate()
        self.filter = "Hoje"
        cards = W.QGridLayout()
        self.tools.addLayout(cards)
        self.cards = {}
        for i, (label, color) in enumerate(
            zip(
                ["Hoje", "Agendados", "Todos", "Sinalizados", "Concluídos"],
                ["#1387ef", "#de4952", "#525861", "#eb851c", "#737f89"],
            )
        ):
            b = button(label, lambda key=label: self.choose(key))
            b.setStyleSheet(
                f"background:{color};color:white;font-weight:bold;padding:9px 2px"
            )
            cards.addWidget(b, i // 2, i % 2)
            self.cards[label] = b
        self.heading.setStyleSheet("color:#1685ed;font-size:29px")
        self.tasks = W.QListWidget()
        self.tasks.setObjectName("tasks")
        self.tasks.model().rowsMoved.connect(
            lambda *_: C.QTimer.singleShot(0, self, self.orderTasks)
        )
        self.columns = W.QScrollArea()
        self.columns.setWidgetResizable(True)
        self.body.addWidget(self.columns)
        self.groupBySection = W.QCheckBox("Colunas por seção")
        self.groupBySection.toggled.connect(self.render)
        self.bar.addWidget(self.groupBySection)
        self.tasks.setSpacing(2)
        self.body.addWidget(self.tasks)
        self.tasks.itemDoubleClicked.connect(lambda i: self.edit(i.data(256)))
        self.tasks.itemChanged.connect(self.complete)
        self.nav.itemClicked.connect(lambda i: self.choose(i.data(256)))
        self.common()

    def common(self):
        self.bar.addWidget(button("Novo", self.edit))
        G.QShortcut(G.QKeySequence("Ctrl+N"), self, activated=self.edit)
        self.bottom.addWidget(button("Nova lista", self.newlist))
        self.nav.itemChanged.connect(self.visibility)
        self.search.textChanged.connect(self.render)
        self.load()
        if self.data["canSync"]:
            self.bottom.addWidget(
                button("Sincronizar", lambda: self.run(sync, self.load))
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
            for l in self.data["lists"]:
                item = W.QListWidgetItem(l["name"], self.nav)
                item.setData(256, l["id"])
                item.setForeground(G.QColor(l["color"]))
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

    def newlist(self):
        name, ok = W.QInputDialog.getText(self, "Nova lista", "Nome")
        if ok and name.strip():
            color = W.QColorDialog.getColor(G.QColor("#1685ed"), self)
            if color.isValid():
                self.load(dict(operation="saveList", name=name, color=color.name()))

    def orderTasks(self):
        items = [self.tasks.item(i) for i in range(self.tasks.count())]
        ids = [i.data(256)["id"] for i in items if i.data(256) and i.data(257) is None]
        if ids:
            self.load(dict(operation="order", ids=ids))

    def choose(self, key):
        self.filter = key
        self.render()

    def go(self, date):
        self.date = date
        self.mini.setSelectedDate(date)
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
                self.filter != "Hoje"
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
                    return key == "Concluídos"
                return (
                    key in ("Todos", "Agendados", e["list_id"])
                    or key == "Hoje"
                    and e["day"] == today
                    or key == "Sinalizados"
                    and e.get("details", {}).get("flagged", e["priority"] > 0)
                )

            for key, b in self.cards.items():
                b.setText(key + "\n" + str(sum(match(e, key) for e in tasks)))
            self.heading.setText(
                next(
                    (l["name"] for l in self.data["lists"] if l["id"] == self.filter),
                    self.filter,
                )
            )
            with C.QSignalBlocker(self.tasks):
                self.tasks.clear()
                self.heading.setText(
                    self.heading.text()
                    + "    "
                    + str(sum(match(e, self.filter) for e in tasks))
                )
                sections = list(
                    dict.fromkeys(
                        t.get("details", {}).get("section") or "Sem seção"
                        for t in tasks
                        if match(t, self.filter)
                    )
                )
                for part, low, high in (
                    [(name, 0, 24) for name in sections]
                    if grouped
                    else [("Manhã", 0, 12), ("Tarde", 12, 18), ("Noite", 18, 24)]
                    if self.filter == "Hoje"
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
                                == (e.get("details", {}).get("section") or "Sem seção")
                            )
                            and low <= int((e["time"] or "09")[:2]) < high
                        ):
                            i = W.QListWidgetItem(
                                e["title"]
                                + "   "
                                + e.get("details", {}).get("tags", "")
                                + "     "
                                + e["day"]
                                + "  "
                                + e["time"],
                                self.tasks,
                            )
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
        v = self.view.currentIndex()
        cols = [1, 7, 7, 4][v]
        nr = [1, 1, 6, 3][v]
        start = [
            d,
            d.addDays(1 - d.dayOfWeek()),
            C.QDate(d.year(), d.month(), 1),
            C.QDate(d.year(), 1, 1),
        ][v]
        if v == 2:
            start = start.addDays(1 - start.dayOfWeek())
        self.heading.setText(
            str(d.year())
            if v == 3
            else C.QLocale().toString(d, "MMMM yyyy").capitalize()
        )
        g = self.grid
        g.setRowCount(0)
        g.clear()
        g.setRowCount(nr)
        g.setColumnCount(cols)
        g.horizontalHeader().setVisible(cols == 7)
        if cols == 7:
            g.setHorizontalHeaderLabels(
                ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
            )
        g.verticalHeader().setVisible(v < 2)
        g.verticalHeader().setSectionResizeMode(
            W.QHeaderView.Fixed if v < 2 else W.QHeaderView.Stretch
        )
        if v < 2:
            g.setRowCount(25)
            g.setVerticalHeaderLabels(
                ["Dia inteiro"] + [f"{h:02d}:00" for h in range(24)]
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
            layout.addWidget(W.QLabel("Nenhum lembrete"))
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
            "Novo"
        ]
        name, ok = W.QInputDialog.getItem(self, "Agenda", "Item", options, 0, False)
        if ok:
            self.edit(None if name == "Novo" else events[options.index(name)])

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
            lists.addItem(l["name"], l["id"])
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
            d.setDisplayFormat("dd/MM/yyyy HH:mm")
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
        action.addItems(["Salvar", "Duplicar", "Excluir"] if e else ["Salvar"])
        zone = W.QComboBox()
        zone.addItem("Local", b"")
        for name in C.QTimeZone.availableTimeZoneIds():
            zone.addItem(bytes(name).decode(), bytes(name))
        zone.setEditable(True)
        zone.setInsertPolicy(W.QComboBox.NoInsert)
        zone.completer().setFilterMode(C.Qt.MatchContains)
        allDay.toggled.connect(zone.setDisabled)
        zone.setDisabled(allDay.isChecked())
        fields = (
            [("Título", title), ("Lista", lists), ("Início", start)]
            + ([("Fim", end), ("Fuso de entrada", zone)] if kind == "event" else [])
            + [
                ("Dia inteiro", allDay),
                ("Prioridade", priority),
                ("Notas", notes),
                ("Ação", action),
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
        children.setPlaceholderText("Uma subtarefa por linha")
        extras = (
            [("Local", location), ("Link", url)]
            if kind == "event"
            else [
                ("Sinalizado", flagged),
                ("Etiquetas", tags),
                ("Seção", group),
                ("Subtarefas", children),
            ]
        )
        if not e.get("external"):
            fields.extend(extras)
        if e:
            for j in range(lists.count()):
                if lists.itemData(j).startswith("caldav-list:") or e.get("external"):
                    lists.model().item(j).setEnabled(lists.itemData(j) == e["list_id"])
        times = W.QSpinBox()
        times.setRange(1, 100)
        interval = W.QComboBox()
        interval.addItems(["Diariamente", "Semanalmente", "A cada duas semanas"])
        if not e:
            fields.extend([("Ocorrências independentes", times), ("Repetir", interval)])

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
        if not form(self, "Evento" if kind == "event" else "Lembrete", fields):
            return
        key = (
            dict(id=e["id"], revision=e["revision"])
            if e and action.currentIndex() != 1
            else {}
        )
        if action.currentIndex() == 2:
            if W.QMessageBox.question(self, "Excluir", e["title"]) == W.QMessageBox.Yes:
                self.load(dict(operation="delete", **key))
            return
        if kind == "event" and not allDay.isChecked():
            index = zone.findText(zone.currentText(), C.Qt.MatchFixedString)
            if index < 0:
                self.status.setText("Fuso horário inválido.")
                return
            if index:
                origin = C.QTimeZone(zone.itemData(index))
                local = [
                    C.QDateTime(field.date(), field.time(), origin).toLocalTime()
                    for field in (start, end)
                ]
                if not all(d.isValid() for d in local):
                    self.status.setText("Horário inexistente neste fuso.")
                    return
                start.setDateTime(local[0])
                end.setDateTime(local[1])
        self.load(
            dict(
                operation="save",
                details=dict(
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
        self.resize(790, 520)
        self.bar.addWidget(button("Mail", self.account))
        self.bar.addWidget(button("CalDAV", self.addDav))
        self.bar.addWidget(button("Ajustar Mail", self.editMail))
        self.info = W.QLabel()
        self.info.setWordWrap(True)
        self.info.setTextFormat(C.Qt.PlainText)
        self.body.addWidget(self.info)
        self.bottom.addWidget(button("Remover conta", self.remove))
        self.nav.currentItemChanged.connect(self.describe)
        self.accounts()

    def editMail(self):
        item = self.nav.currentItem()
        if not item or "dav" in item.data(256):
            self.status.setText("Selecione uma conta de e-mail.")
            return
        address = item.text()
        signature, paused = post.preferences(address)
        text = W.QPlainTextEdit(signature)
        pause = W.QCheckBox("Pausar sincronização")
        pause.setChecked(bool(paused))
        if form(self, address, [("Assinatura", text), ("", pause)]):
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
            list(zip(["Nome", "URL HTTPS da coleção", "Usuário", "Senha"], fields)),
        ):
            args = [f.text() for f in fields]
            self.run(lambda: dav.add(*args), self.accounts)

    def accounts(self):
        self.nav.clear()
        for enabled in dav.root().glob("qi_*/enabled"):
            item = W.QListWidgetItem(enabled.read_text(), self.nav)
            item.setData(256, {"dav": str(enabled.parent)})
        for a in post.accounts():
            item = W.QListWidgetItem(a["address"], self.nav)
            item.setData(256, dict(a))
        self.nav.setCurrentRow(0)
        self.describe()

    def describe(self, *args):
        item = self.nav.currentItem()
        if item and "dav" in item.data(256):
            self.info.setText(item.text() + "\n\nCalDAV · Calendário e Lembretes")
            return
        self.info.setText(
            (
                (
                    "Mail · Sincronização pausada\n\n"
                    if post.preferences(item.text())[1]
                    else "Mail\n\n"
                )
                + item.text()
                + "\nIMAP  "
                + item.data(256)["incoming"]
                + "\nSMTP  "
                + item.data(256)["outgoing"]
                if item
                else "Adicione uma conta de e-mail para começar."
            )
            + "\n\nCalendário e Lembretes usam as contas CalDAV configuradas no vdirsyncer."
        )

    def remove(self):
        item = self.nav.currentItem()
        if item and "dav" in item.data(256):
            path = Path(item.data(256)["dav"])
            if (
                W.QMessageBox.question(
                    self,
                    "Desconectar",
                    "Manter a cópia local e desconectar esta coleção?",
                )
                == W.QMessageBox.Yes
            ):
                self.run(lambda: dav.remove(path), self.accounts)
            return
        if (
            not item
            or W.QMessageBox.question(
                self,
                "Remover conta",
                "Apagar também as mensagens em cache neste computador?",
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
        address = W.QLineEdit()
        incoming = W.QLineEdit()
        outgoing = W.QLineEdit()
        password = W.QLineEdit()
        password.setEchoMode(W.QLineEdit.Password)
        gmail = W.QCheckBox("Gmail via OAuth")
        gmail.toggled.connect(
            lambda v: [w.setDisabled(v) for w in (incoming, outgoing, password)]
        )
        if not form(
            self,
            "Adicionar conta",
            [
                ("E-mail", address),
                ("", gmail),
                ("IMAP · 993", incoming),
                ("SMTP · 465 ou 587", outgoing),
                ("Senha", password),
            ],
        ):
            return
        addr = address.text().strip()
        oauth = gmail.isChecked()
        imap = "imap.gmail.com" if oauth else incoming.text().strip()
        smtp = "smtp.gmail.com" if oauth else outgoing.text().strip()
        pw = password.text()
        if "@" not in addr or not imap or not smtp or not (oauth or pw):
            self.status.setText("Preencha os dados da conta.")
            return
        if oauth and not os.environ.get("QUICKINTOSH_GOOGLE_OAUTH_FILE"):
            self.status.setText(
                "Configure QUICKINTOSH_GOOGLE_OAUTH_FILE para ativar o login Google."
            )
            return
        if any(a["address"] == addr for a in post.accounts()):
            self.status.setText("Conta já cadastrada.")
            return

        def work():
            post.secret(addr, "store", post.authorize(addr) if oauth else pw)
            with post.db() as db:
                db.execute(
                    "INSERT INTO accounts VALUES(?,?,?,?)",
                    (addr, imap, smtp, int(oauth)),
                )

        self.run(work, self.accounts)

    def setupMail(self):
        self.resize(1230, 735)
        self.box = W.QComboBox()
        self.box.addItems(
            ["Principal", "Transações", "Atualizações", "Promoções", "Todos os E-mails"]
        )
        self.box.setCurrentIndex(4)
        self.folder = W.QComboBox()
        for name, key in [
            ("Entrada", "INBOX"),
            ("Enviados", r"\sent"),
            ("Arquivo", r"\archive"),
            ("Lixo", r"\trash"),
            ("Spam", r"\junk"),
        ]:
            self.folder.addItem(name, key)
        self.tools.addWidget(self.folder)
        self.tools.addWidget(self.box)
        self.messages = W.QListWidget()
        self.reader = Reader()
        self.reader.setOpenLinks(False)
        split = W.QSplitter()
        split.addWidget(self.messages)
        split.addWidget(self.reader)
        split.setSizes([330, 620])
        self.body.addWidget(split)
        self.rows = []
        self.accountsById = {a["address"]: dict(a) for a in post.accounts(active=True)}
        self.nav.addItem("Todas as contas")
        self.nav.addItems(list(self.accountsById))
        self.nav.setCurrentRow(0)
        for label, fn in [
            ("Receber", self.fetch),
            ("Escrever", self.compose),
            ("Responder", lambda: self.compose(True)),
            ("Sinalizar", self.mark),
            ("Categoria", self.classify),
            ("Anexos", self.savefile),
        ]:
            self.bar.addWidget(button(label, fn))
        self.tools.addWidget(button("Rascunhos", self.drafts))
        actions = W.QMenu(self)
        actions.addAction("Alternar lida / não lida", lambda: self.mark(True))
        actions.addAction("Encaminhar", lambda: self.compose(forward=True))
        actions.addAction("Arquivar", lambda: self.moveMessage(r"\archive"))
        actions.addAction("Mover para o lixo", lambda: self.moveMessage(r"\trash"))
        more = W.QPushButton("Mais")
        more.setMenu(actions)
        self.bar.addWidget(more)
        self.nav.currentRowChanged.connect(self.listmail)
        self.messages.currentRowChanged.connect(self.read)
        self.search.textChanged.connect(self.listmail)
        self.box.currentIndexChanged.connect(self.listmail)
        self.folder.currentIndexChanged.connect(self.listmail)
        self.folder.currentIndexChanged.connect(self.fetch)
        self.listmail()
        self.accountWatch = C.QTimer(self)
        self.accountWatch.timeout.connect(self.refreshAccounts)
        self.accountWatch.start(5000)
        if self.accountsById:
            self.fetch()

    def refreshAccounts(self):
        updated = {a["address"]: dict(a) for a in post.accounts(active=True)}
        if self.accountsById == updated:
            return
        self.accountsById = updated
        with C.QSignalBlocker(self.nav):
            self.nav.clear()
            self.nav.addItem("Todas as contas")
            self.nav.addItems(list(updated))
            self.nav.setCurrentRow(0)
        self.listmail()
        if updated:
            self.fetch()

    def fetch(self):
        selected = self.nav.currentRow()
        folder = self.folder.currentData()
        accounts = list(self.accountsById.values())
        if accounts:
            self.run(
                lambda: [
                    post.refresh(a, folder)
                    for a in (
                        accounts[selected - 1 : selected] if selected else accounts
                    )
                ],
                self.listmail,
            )

    def listmail(self):
        self.messages.clear()
        self.rows = []
        with post.db() as db:
            self.populate(db)

    def populate(self, db):
        self.threads = {}
        for row in db.execute(
            "SELECT m.*,f.unread,f.star FROM messages m LEFT JOIN flags f USING(address,folder,validity,uid) WHERE m.folder=? AND m.address NOT IN (SELECT address FROM preferences WHERE paused=1) ORDER BY m.rowid DESC",
            (self.folder.currentData(),),
        ):
            if (
                self.nav.currentRow() > 0
                and row["address"] != self.nav.currentItem().text()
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
            item = W.QListWidgetItem(
                ("Sinalizada · " if row["star"] else "")
                + sender
                + "\n"
                + subject
                + "\n"
                + str(msg.get("Date", ""))
            )
            font = item.font()
            font.setBold(bool(row["unread"]))
            item.setFont(font)
            self.messages.addItem(item)
        self.messages.setCurrentRow(0)
        self.read()

    def read(self, *args):
        idx = self.messages.currentRow()
        if idx < 0:
            self.reader.setPlainText(
                "Nenhuma mensagem selecionada"
                if self.accountsById
                else "Adicione uma conta em Contas de Internet."
            )
            return
        row, msg = self.rows[idx]
        self.reader.clear()
        for _, message in self.threads[
            post.thread_key(row["address"], msg, row["uid"])
        ]:
            self.displayMessage(message)
            self.reader.moveCursor(G.QTextCursor.End)
            self.reader.insertPlainText("\n\n")
        self.reader.moveCursor(G.QTextCursor.Start)

    def displayMessage(self, msg):
        part = msg.get_body(preferencelist=("plain", "html"))
        self.reader.setFontWeight(700)
        self.reader.insertPlainText(str(msg.get("Subject", "")) + "\n")
        self.reader.setFontWeight(400)
        self.reader.insertPlainText(
            str(msg.get("From", "")) + "\n" + str(msg.get("Date", "")) + "\n\n"
        )
        if part:
            if part.get_content_type() == "text/html":
                self.reader.insertHtml(post.content(part))
            else:
                self.reader.insertPlainText(post.content(part))
        self.reader.moveCursor(G.QTextCursor.Start)

    def classify(self):
        if self.messages.currentRow() < 0:
            return
        row, msg = self.rows[self.messages.currentRow()]
        labels = [self.box.itemText(i) for i in range(4)]
        v, ok = W.QInputDialog.getItem(
            self, "Categoria", "Mensagens deste remetente", labels, 0, False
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
                self, "Salvar anexo", Path(part.get_filename() or "anexo").name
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
                self, "Mail", "Mover a mensagem mais recente para o lixo?"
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
            self.status.setText("Nenhum rascunho")
            return
        labels = [
            f"{i + 1}  {r['subject']}  ·  {r['recipient']}" for i, r in enumerate(rows)
        ]
        value, ok = W.QInputDialog.getItem(
            self, "Rascunhos", "Mensagem", labels, 0, False
        )
        if ok:
            self.compose(saved=rows[labels.index(value)])

    def compose(self, reply=False, forward=False, saved=None):
        import uuid

        identifier = saved["id"] if saved else str(uuid.uuid4())
        if not self.accountsById:
            self.status.setText("Adicione uma conta primeiro.")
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
            if forward:
                to.clear()
                sub.setText("Fwd: " + str(msg.get("Subject", "")))
                body.setPlainText(self.reader.toPlainText())

        def save():
            post.draft(
                sender.currentText(), to.text(), sub.text(), body.toHtml(), identifier
            )
            self.status.setText("Rascunho salvo sem anexos")

        def sent():
            with post.db() as db:
                db.execute("DELETE FROM drafts WHERE id=?", (identifier,))
            self.status.setText("Mensagem enviada")

        controls = W.QWidget()
        toolbar = W.QHBoxLayout(controls)
        toolbar.setContentsMargins(0, 0, 0, 0)
        attach = button("Anexar", lambda: add_files())

        def add_files():
            files.extend(W.QFileDialog.getOpenFileNames(self)[0])
            attach.setText(f"Anexos ({len(files)})")
            attach.setToolTip("\n".join(Path(f).name for f in files))

        def signature():
            body.moveCursor(G.QTextCursor.End)
            body.insertPlainText("\n\n" + post.preferences(sender.currentText())[0])

        for widget in [
            button(
                "Negrito",
                lambda: body.setFontWeight(400 if body.fontWeight() >= 600 else 700),
            ),
            button("Itálico", lambda: body.setFontItalic(not body.fontItalic())),
            button("Assinatura", signature),
            attach,
        ]:
            toolbar.addWidget(widget)
        if not form(
            self,
            "Nova mensagem",
            [
                ("De", sender),
                ("Para", to),
                ("Assunto", sub),
                ("", body),
                ("", controls),
                ("", button("Salvar rascunho sem anexos", save)),
            ],
        ):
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
        if (
            to.text()
            and W.QMessageBox.question(self, "Enviar", "Enviar para " + to.text() + "?")
            == W.QMessageBox.Yes
        ):
            save()
            self.run(
                lambda: post.send(*args),
                sent,
            )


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


def application():
    os.umask(0o077)
    os.environ.setdefault(
        "QUICKINTOSH_TRAFFIC_ASSETS", str(ROOT / "assets/window-controls")
    )
    C.QLocale.setDefault(C.QLocale("pt_BR"))
    app = W.QApplication(sys.argv)
    app.setFont(G.QFont("SF Pro Text", 10))
    app.theme = Theme(app)
    app.theme.changed.connect(lambda: style(app))
    style(app)
    return app


def style(app):
    dark, accent, selection = app.theme.state
    bg, side, ink, field, line = (
        ("#222225", "#303034", "#eeeef0", "#39393d", "#414146")
        if dark
        else ("#ffffff", "#f1f2f6", "#22232a", "#e6e7eb", "#e4e5e9")
    )
    app.setStyleSheet(f"""
 QWidget {{ color:{ink}; }} QWidget:window {{background:{bg};}}
 QFrame#left {{background:{side};border-radius:17px;}}
 QLabel#heading {{font-size:24px;font-weight:bold;padding:6px;}}
 QPushButton,QComboBox,QLineEdit {{background:{field};border:none;border-radius:13px;padding:7px 11px;}}
 QPushButton:hover {{background:#3188e9;color:white;}}
 QListWidget,QTextBrowser,QTableWidget {{background:transparent;border:none;gridline-color:{line};}}
 QListWidget::item {{padding:9px;border-radius:8px;}}
 QListWidget::item:selected {{background:{selection};color:white;}}
 QFrame#segments {{background:{field};border-radius:16px;}}
 QPushButton#segment {{background:transparent;padding:3px 8px;}}
 QPushButton#segment:checked {{background:{bg};border-radius:13px;}}
 QListWidget#tasks::item {{border-bottom:1px solid {line};padding:10px 7px;}}
 QListWidget::indicator {{width:16px;height:16px;}}
 QListWidget::indicator:checked {{image:url("{ROOT}/settingsapp/checkbox-checked.png");}}
 QListWidget::indicator:unchecked {{image:url("{ROOT}/settingsapp/checkbox-unchecked.png");}}
 QLineEdit:focus,QPushButton:focus {{border:1px solid {accent};}}
 QHeaderView::section {{background:{bg};padding:5px;border:0;}}
 QTextBrowser {{padding:18px;font-size:15px;}}
 """)


if __name__ == "__main__":
    if "--background" in sys.argv:
        import session

        os.umask(0o077)
        sys.exit(session.main(CalendarStore()))
    app = application()
    mode = sys.argv[1]
    app.setDesktopFileName("org.quickintosh." + mode)
    win = App(mode)
    win.show()
    win.exportMenu()
    sys.exit(app.exec())
