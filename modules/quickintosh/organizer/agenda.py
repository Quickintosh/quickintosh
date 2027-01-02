"""Calendar cells with one colour per entry and internal move/resize gestures."""

from i18n import tr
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
        details=row.get("details", {}),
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
            tr("Drag to move. Hold Shift while dragging to change the end.")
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
        return MonthCell(day, rows, outside)


class MonthCell(W.QWidget):
    """Reflow short weeks when the window moves between scaled displays."""

    def __init__(self, day, rows, outside):
        super().__init__()
        self.setAttribute(C.Qt.WA_TransparentForMouseEvents)
        self.day = day
        self.rows = sorted(rows, key=lambda r: (not r["all_day"], r["day"], r["time"]))
        self.number = W.QLabel(str(day.day()), self)
        self.number.setAlignment(C.Qt.AlignCenter)
        self.number.setFixedSize(21, 21)
        if day == C.QDate.currentDate():
            self.number.setStyleSheet(
                "background:#ed3744;color:white;border-radius:10px;font-weight:bold"
            )
        elif outside:
            self.number.setStyleSheet("color:#98989f")
        self.labels = []
        self.markers = []
        self.overflow = W.QLabel(self)
        self.overflow.setObjectName("subtitle")

    def resizeEvent(self, event):
        self.number.move(max(0, self.width() - 24), 2)
        limit = max(0, (self.height() - 24) // 19)
        extra = len(self.rows) > limit
        limit = min(len(self.rows), max(0, limit - int(extra)))
        for label in self.labels + self.markers:
            label.hide()
        for index, row in enumerate(self.rows[:limit]):
            if index == len(self.labels):
                label = W.QLabel(self)
                label.setTextFormat(C.Qt.PlainText)
                self.labels.append(label)
                self.markers.append(W.QFrame(self))
            label = self.labels[index]
            c = G.QColor(row["color"])
            multi = row["day"] != row["end_day"]
            first = (
                self.day.toString(C.Qt.ISODate) == row["day"]
                or self.day.dayOfWeek() == 7
            )
            last = (
                self.day.toString(C.Qt.ISODate) == row["end_day"]
                or self.day.dayOfWeek() == 6
            )
            if row["all_day"] or multi:
                label.setStyleSheet(
                    f"background:rgba({c.red()},{c.green()},{c.blue()},55);border-radius:{0 if multi else 4}px;padding-left:4px;font-size:11px"
                )
                text = row["title"] if first else ""
            else:
                marker = self.markers[index]
                marker.setStyleSheet(f"background-color:{c.name()};border-radius:3px")
                marker.setGeometry(4, 30 + index * 19, 6, 6)
                marker.show()
                label.setStyleSheet("font-size:11px")
                text = row["time"] + " " + row["title"]
            x = (3 if first else 0) if row["all_day"] or multi else 13
            w = max(0, self.width() - x - (3 if last else 0))
            label.setGeometry(x, 24 + index * 19, w, 18)
            label.setText(
                label.fontMetrics().elidedText(text, C.Qt.ElideRight, max(0, w - 9))
            )
            label.show()
        self.overflow.setVisible(extra)
        if extra:
            y = 24 + limit * 19 if self.height() >= 43 else 2
            w = self.width() - (30 if y == 2 else 6)
            self.overflow.setGeometry(4, y, max(0, w), 18)
            self.overflow.setText("+" + str(len(self.rows) - limit))
