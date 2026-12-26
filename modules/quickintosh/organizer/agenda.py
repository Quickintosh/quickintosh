"""Calendar cells with one colour per entry and internal move/resize gestures."""

import datetime as dt
from PySide6 import QtWidgets as W, QtGui as G, QtCore as C


def move_request(row, date, hour=None, resize=False):
    first = dt.datetime.fromisoformat(row["day"] + "T" + (row["time"] or "09:00"))
    last = dt.datetime.fromisoformat(
        row["end_day"] + "T" + (row["end_time"] or "10:00")
    )
    if resize:
        last = dt.datetime.combine(date, last.time())
        if hour is not None:
            last = last.replace(hour=hour, minute=0) + dt.timedelta(hours=1)
    else:
        new = dt.datetime.combine(date, first.time())
        if hour is not None and not row["all_day"]:
            new = new.replace(hour=hour)
        last += new - first
        first = new
    return dict(
        operation="save",
        kind=row["kind"],
        title=row["title"],
        id=row["id"],
        revision=row["revision"],
        listId=row["list_id"],
        notes=row["notes"],
        priority=row["priority"],
        day=first.date().isoformat(),
        time=first.strftime("%H:%M"),
        endDay=last.date().isoformat(),
        endTime=last.strftime("%H:%M"),
        allDay=row["all_day"],
    )


class Grid(W.QTableWidget):
    changed = C.Signal(dict)

    def __init__(self):
        super().__init__()
        self.source = None
        self.setSelectionMode(W.QAbstractItemView.SingleSelection)
        self.setToolTip(
            "Arraste para mover. Segure Shift ao arrastar para alterar o término."
        )

    def mousePressEvent(self, event):
        self.source = None
        item = self.itemAt(event.position().toPoint())
        if item and event.button() == C.Qt.LeftButton and self.columnCount() != 4:
            _, rows = item.data(256)
            if rows:
                self.source = (event.position().toPoint(), rows)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        source, self.source = self.source, None
        super().mouseReleaseEvent(event)
        point = event.position().toPoint()
        item = self.itemAt(point)
        if (
            not source
            or not item
            or (source[0] - point).manhattanLength()
            < W.QApplication.startDragDistance()
        ):
            return
        date, _ = item.data(256)
        hour = item.row() - 1 if self.rowCount() == 25 and item.row() > 0 else None
        rows = source[1]
        row = rows[0]
        if len(rows) > 1:
            options = [str(j + 1) + "  " + r["title"] for j, r in enumerate(rows)]
            name, ok = W.QInputDialog.getItem(self, "Agenda", "Item", options, 0, False)
            if not ok:
                return
            row = rows[options.index(name)]
        resize = bool(event.modifiers() & C.Qt.ShiftModifier) and row["kind"] == "event"
        self.changed.emit(move_request(row, date.toPython(), hour, resize))

    def month(self, day, rows, outside):
        panel = W.QWidget()
        panel.setAttribute(C.Qt.WA_TransparentForMouseEvents)
        layout = W.QVBoxLayout(panel)
        layout.setContentsMargins(3, 3, 3, 2)
        layout.setSpacing(2)
        number = W.QLabel(str(day.day()))
        number.setAlignment(C.Qt.AlignCenter)
        number.setFixedSize(22, 22)
        if day == C.QDate.currentDate():
            number.setStyleSheet(
                "background:#ed3744;color:white;border-radius:11px;font-weight:bold"
            )
        elif outside:
            number.setStyleSheet("color:#96969b")
        layout.addWidget(number, 0, C.Qt.AlignRight)
        limit = max(1, (self.rowHeight(0) - 30) // 20)
        for row in rows[:limit]:
            accent = G.QColor(row["color"])
            label = W.QLabel(
                ("" if row["all_day"] else row["time"] + " ") + row["title"]
            )
            label.setTextFormat(C.Qt.PlainText)
            label.setFixedHeight(18)
            label.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Fixed)
            label.setStyleSheet(
                f"background:rgba({accent.red()},{accent.green()},{accent.blue()},44);border-left:3px solid {accent.name()};border-radius:3px;padding-left:3px;font-size:11px"
            )
            layout.addWidget(label)
        layout.addStretch()
        return panel
