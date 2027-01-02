"""Shared organizer controls. All action artwork is supplied as PNGs."""

from i18n import tr
import json
import os
from pathlib import Path

from PySide6 import QtCore as C
from PySide6 import QtGui as G
from PySide6 import QtWidgets as W

ROOT = Path(os.getenv("QI_ROOT", Path(__file__).resolve().parents[3] / "shell/src"))
ART = ROOT / "assets/organizer"


def preferences():
    home = Path(os.getenv("XDG_CONFIG_HOME", Path.home() / ".config")) / "quickintosh"
    try:
        return json.loads((home / "core/settings-preferences.json").read_text()).get(
            "accessibility", {}
        )
    except (ValueError, OSError, AttributeError):
        return {}


def foreground(color):
    c = G.QColor(color)
    return (
        "#17171a"
        if c.red() * 0.299 + c.green() * 0.587 + c.blue() * 0.114 > 151
        else "#ffffff"
    )


def png(name, color=None, size=18):
    """Tint the alpha channel of an existing toolbar asset at display resolution."""
    asset = (
        ROOT / "island-shelf/icons/review/layout.png"
        if name == "view_sidebar"
        else ART / (name + ".png")
    )
    pix = G.QPixmap(str(asset))
    if color is None:
        color = W.QApplication.instance().theme.colors["text"]
    if not pix.isNull():
        painter = G.QPainter(pix)
        painter.setCompositionMode(G.QPainter.CompositionMode_SourceIn)
        painter.fillRect(pix.rect(), G.QColor(color))
        painter.end()
    return pix.scaled(
        size * 2, size * 2, C.Qt.KeepAspectRatio, C.Qt.SmoothTransformation
    )


def icon(name, color=None):
    return G.QIcon(png(name, color, 24))


def tool(name, label, fn=None):
    b = W.QPushButton()
    b.setObjectName("tool")
    b.setFocusPolicy(C.Qt.TabFocus)
    b.setFixedSize(32, 32)
    b.setAccessibleName(label)
    b.setToolTip(label)
    b.setIconSize(C.QSize(19, 19))
    b.setIcon(icon(name))
    b.setProperty("symbol", name)
    if fn:
        b.clicked.connect(lambda: fn())
    return b


def menu_button(label, actions):
    b = tool("more_horiz", label)
    menu = W.QMenu(b)
    for title, fn in actions:
        menu.addAction(title, fn)
    b.setMenu(menu)
    return b


def subtitle(text):
    l = W.QLabel(text)
    l.setObjectName("subtitle")
    l.setTextFormat(C.Qt.PlainText)
    return l


def section_item(view, title):
    item = W.QListWidgetItem(title, view)
    item.setFlags(C.Qt.ItemIsEnabled)
    item.setForeground(G.QColor(W.QApplication.instance().theme.colors["muted"]))
    font = item.font()
    font.setPixelSize(11)
    font.setBold(True)
    item.setFont(font)
    item.setSizeHint(C.QSize(0, 28))
    return item


def fade(widget, duration=180):
    if preferences().get("reduceMotion") or not widget.isVisible():
        return
    effect = W.QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    animation = C.QPropertyAnimation(effect, b"opacity", effect)
    animation.setDuration(duration)
    animation.setStartValue(0.25)
    animation.setEndValue(1.0)
    animation.finished.connect(lambda: widget.setGraphicsEffect(None))
    animation.start()


class KeyboardFocus(C.QObject):
    def eventFilter(self, obj, event):
        if event.type() in (C.QEvent.FocusIn, C.QEvent.FocusOut) and isinstance(
            obj, W.QPushButton
        ):
            keyboard = event.type() == C.QEvent.FocusIn and event.reason() in (
                C.Qt.TabFocusReason,
                C.Qt.BacktabFocusReason,
                C.Qt.ShortcutFocusReason,
            )
            if bool(obj.property("keyboardFocus")) != keyboard:
                obj.setProperty("keyboardFocus", keyboard)
                obj.style().unpolish(obj)
                obj.style().polish(obj)
                obj.update()
        return False


class SmartList(W.QPushButton):
    def __init__(self, name, color, symbol, slot):
        super().__init__()
        self.name, self.color, self.symbol = name, color, symbol
        self.setAccessibleName(name)
        self.setObjectName("smartList")
        self.setCheckable(True)
        self.clicked.connect(slot)
        self.setFixedHeight(60)
        self.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Fixed)
        layout = W.QGridLayout(self)
        layout.setContentsMargins(9, 6, 9, 6)
        layout.setVerticalSpacing(2)
        self.badge = W.QLabel()
        self.badge.setFixedSize(24, 24)
        self.badge.setAlignment(C.Qt.AlignCenter)
        self.count = W.QLabel()
        self.title = W.QLabel(name)
        for label in (self.badge, self.count, self.title):
            label.setAttribute(C.Qt.WA_TransparentForMouseEvents)
        layout.addWidget(self.badge, 0, 0)
        layout.addWidget(self.count, 0, 1, C.Qt.AlignRight)
        layout.addWidget(self.title, 1, 0, 1, 2)

    def updateCount(self, n, selected):
        colors = W.QApplication.instance().theme.colors
        self.setChecked(selected)
        self.setStyleSheet(f"QPushButton#smartList:checked{{background:{self.color};}}")
        self.count.setText(str(n))
        self.setAccessibleDescription(str(n))
        self.count.setStyleSheet(
            "font-size:18px;font-weight:700;color:"
            + ("white" if selected else colors["text"])
        )
        self.title.setStyleSheet(
            "font-weight:600;font-size:12px;color:"
            + ("white" if selected else colors["muted"])
        )
        self.badge.setStyleSheet(
            "border-radius:12px;background:" + ("white" if selected else self.color)
        )
        pix = png(self.symbol, self.color if selected else "white", 16)
        pix.setDevicePixelRatio(2)
        self.badge.setPixmap(pix)


class MiniMonth(W.QFrame):
    clicked = C.Signal(C.QDate)

    def __init__(self, date):
        super().__init__()
        self.setObjectName("mini")
        self.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Fixed)
        layout = W.QGridLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 3)
        self.caption = W.QLabel()
        self.caption.setAlignment(C.Qt.AlignCenter)
        self.caption.setStyleSheet("font-weight:600;font-size:12px")
        self.caption.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Fixed)
        layout.addWidget(self.caption, 0, 1, 1, 5)
        for col, step, symbol, name in [
            (0, -1, "chevron_left", tr("Previous month")),
            (6, 1, "chevron_right", tr("Next month")),
        ]:
            arrow = tool(
                symbol, name, lambda n=step: self.clicked.emit(self.date.addMonths(n))
            )
            arrow.setFixedSize(23, 25)
            layout.addWidget(arrow, 0, col, C.Qt.AlignCenter)
        for j, day in enumerate(tr("SMTWTFS")):
            layout.setColumnStretch(j, 1)
            label = subtitle(day)
            label.setAlignment(C.Qt.AlignCenter)
            layout.addWidget(label, 1, j)
        self.days = []
        for n in range(42):
            b = W.QPushButton()
            b.setObjectName("day")
            b.setFixedSize(21, 21)
            b.clicked.connect(lambda _, i=n: self.clicked.emit(self.first.addDays(i)))
            layout.addWidget(b, 2 + n // 7, n % 7, C.Qt.AlignCenter)
            self.days.append(b)
        self.setSelectedDate(date)

    def setSelectedDate(self, date):
        self.date = date
        self.first = C.QDate(date.year(), date.month(), 1)
        self.first = self.first.addDays(-(self.first.dayOfWeek() % 7))
        self.caption.setText(C.QLocale().toString(date, "MMMM yyyy").capitalize())
        c = W.QApplication.instance().theme.colors
        for idx, b in enumerate(self.days):
            day = self.first.addDays(idx)
            b.setText(str(day.day()))
            b.setAccessibleName(C.QLocale().toString(day, "dddd, d MMMM yyyy"))
            b.setAutoDefault(False)
            b.setFocusPolicy(C.Qt.StrongFocus if day == date else C.Qt.ClickFocus)
            color = c["text"] if day.month() == date.month() else c["muted"]
            bg = "transparent"
            if day == date:
                bg = c["accent"]
                color = foreground(bg)
            if day == C.QDate.currentDate():
                bg, color = "#e92d44", "white"
            b.setStyleSheet(
                f"QPushButton#day{{background:{bg};color:{color};border-radius:10px;font-size:11px;padding:0}} QPushButton#day:hover{{background:{c['accent']};color:{foreground(c['accent'])}}}"
            )
        for key, offset in [
            (C.Qt.Key_Left, -1),
            (C.Qt.Key_Right, 1),
            (C.Qt.Key_Up, -7),
            (C.Qt.Key_Down, 7),
        ]:
            if not self.findChild(G.QShortcut, str(key)):
                shortcut = G.QShortcut(
                    G.QKeySequence(key),
                    self,
                    activated=lambda n=offset: self.navigate(n),
                )
                shortcut.setContext(C.Qt.WidgetWithChildrenShortcut)
                shortcut.setObjectName(str(key))

    def navigate(self, offset):
        self.clicked.emit(self.date.addDays(offset))
        self.days[self.first.daysTo(self.date)].setFocus()


def style(app):
    if not hasattr(app, "organizerFocus"):
        app.organizerFocus = KeyboardFocus(app)
        app.installEventFilter(app.organizerFocus)
    dark, accent, selection = app.theme.state
    bg, side, ink, field, line, muted, card = (
        ("#222225", "#303035", "#f4f4f6", "#3b3b40", "#3b3b40", "#aaaab2", "#3c3c42")
        if dark
        else (
            "#ffffff",
            "#eff0f5",
            "#202126",
            "#e5e6eb",
            "#e8e8ed",
            "#72727b",
            "#fafafc",
        )
    )
    ac = G.QColor(accent)
    wash = f"rgba({ac.red()},{ac.green()},{ac.blue()},45)"
    hover = foreground(accent)
    accessibility = preferences()
    solid = accessibility.get("reduceTransparency") or accessibility.get(
        "increaseContrast"
    )
    try:
        config = json.loads((Path(os.getenv("XDG_CONFIG_HOME", Path.home() / ".config")) / "quickintosh/shell-config.json").read_text())
        appearance = config.get("appearance", {})
        solid = solid or not config.get("performance", {}).get("glassEnabled", True)
        tint = appearance.get("glassElements", {}).get("*", {}).get("tintAlpha", appearance.get("glassTintDark" if dark else "glassTintLight", .42))
        tint = min(1, max(0, float(tint)))
    except (ValueError, TypeError, OSError, AttributeError):
        tint = .42
    alpha = round(255 * (.72 + .24 * tint if dark else .78 + .2 * tint))
    surface = bg if solid else "transparent"
    relief = side if solid else (f"rgba(36,36,41,{alpha})" if dark else f"rgba(245,246,250,{alpha})")
    unchecked = (
        ROOT / "island-shelf/icons/review/circle.png"
        if dark
        else ART / "radio_button_unchecked.png"
    )
    checked = (
        ROOT / "island-shelf/icons/review/check-circle.png"
        if dark
        else ART / "check_circle_outline.png"
    )
    arrow = (
        ROOT / "island-shelf/icons/review/chevron.png"
        if dark
        else ART / "expand_more.png"
    )
    tick = (
        ART / "check.png"
        if hover == "#17171a"
        else ROOT / "island-shelf/icons/review/check.png"
    )
    app.setStyleSheet(f"""
    QWidget {{ color:{ink}; font-size:13px; }}
    QWidget:window {{background:{bg};}}
    QWidget#organizer {{background:transparent;}}
    QFrame#organizerSurface {{background:{surface};border-radius:17px;}}
    QFrame#shade {{background:rgba(0,0,0,95);}}
    QFrame#panel,QDialog#sheet {{background:{bg};border-radius:17px;border:1px solid {line};}}
    QFrame#panel QPushButton:checked {{background:{wash};border:1px solid {accent};}}
    QFrame#organizerContent {{background:{bg};border-radius:15px;}}
    QFrame#left {{background:{relief};border-radius:22px;border:1px solid {line};}}
    QLabel#heading {{font-family:"SF Pro Display";font-size:28px;font-weight:600;padding:2px;}}
    QLabel#subtitle {{font-size:11px;font-weight:600;color:{muted};}}
    QLabel#empty {{font-size:19px;color:{muted};}}
    QPushButton,QComboBox,QLineEdit,QDateTimeEdit,QSpinBox,QPlainTextEdit,QTextEdit {{
      background:{field};border:1px solid transparent;border-radius:11px;padding:6px 10px;
      selection-background-color:{selection};selection-color:{foreground(selection)};
    }}
    QComboBox::drop-down,QDateTimeEdit::drop-down {{border:0;width:20px;}}
    QComboBox::down-arrow,QDateTimeEdit::down-arrow {{image:url("{arrow}");width:14px;height:14px;}}
    QComboBox QAbstractItemView,QMenu {{background:{card};border:1px solid {line};padding:5px;border-radius:10px;}}
    QMenu::item {{padding:6px 18px;border-radius:6px;}}
    QMenu::item:selected,QPushButton:default {{background:{accent};color:{hover};}}
    QPushButton#tool,QPushButton#footer {{background:transparent;border-radius:12px;padding:0;}}
    QPushButton#tool[symbol="view_sidebar"] {{border-radius:16px;border:1px solid {"rgba(255,255,255,44)" if dark else "rgba(0,0,0,34)"};}}
    QPushButton#tool[symbol="view_sidebar"][keyboardFocus="true"] {{border-color:{accent};}}
    QPushButton#footer {{text-align:left;padding:5px;}}
    QPushButton::menu-indicator {{image:none;width:0;}}
    QPushButton#smartList {{background:{card};padding:0;border-radius:11px;}}
    QPushButton:hover,QPushButton#tool:hover,QPushButton#footer:hover,QPushButton#smartList:hover {{background:{wash};}}
    QPushButton:default:hover {{background:{accent};color:{hover};border-color:{ink};}}
    QPushButton[keyboardFocus="true"] {{border:1px solid {accent};}}
    QPushButton:disabled {{color:{muted};}}
    QLineEdit:focus,QTextEdit:focus,QPlainTextEdit:focus,QComboBox:focus,QDateTimeEdit:focus {{border:1px solid {accent};}}
    QAbstractItemView,QScrollArea,QTextBrowser,QSplitter {{background:transparent;border:none;gridline-color:{line};outline:0;}}
    QListWidget::item {{padding:5px 6px;border-radius:7px;min-height:18px;}}
    QListWidget::item:hover {{background:{wash};}}
    QListWidget::item:selected,QTableWidget::item:selected {{background:{wash};color:{ink};}}
    QListWidget#messages::item {{border-bottom:1px solid {line};padding:0;border-radius:7px;}}
    QListWidget#tasks::item {{border-bottom:1px solid {line};padding:8px 6px;}}
    QSplitter::handle {{background:{line};image:none;}}
    QFrame#segments {{background:{field};border-radius:16px;}}
    QPushButton#segment {{background:transparent;padding:2px 6px;}}
    QPushButton#segment:checked {{background:{bg};border-radius:13px;}}
    QListWidget::indicator,QCheckBox::indicator {{width:16px;height:16px;}}
    QListWidget::indicator:checked,QCheckBox::indicator:checked {{background:{accent};border-radius:4px;image:url("{tick}");}}
    QListWidget::indicator:unchecked,QCheckBox::indicator:unchecked {{image:url("{ROOT}/settingsapp/checkbox-unchecked.png");}}
    QListWidget#tasks::indicator {{width:21px;height:21px;background:transparent;}}
    QListWidget#tasks::indicator:unchecked {{image:url("{unchecked}");}}
    QListWidget#tasks::indicator:checked {{background:transparent;image:url("{checked}");}}
    QHeaderView::section {{background:{bg};color:{muted};padding:5px;border:0;font-size:12px;}}
    QTextBrowser {{padding:18px;font-size:15px;background:transparent;}}
    QScrollBar:vertical {{background:transparent;width:7px;margin:2px;}}
    QScrollBar::handle:vertical {{background:{muted};min-height:24px;border-radius:3px;}}
    QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}
    """)
    for widget in app.allWidgets():
        if widget.property("symbol"):
            widget.setIcon(icon(widget.property("symbol")))
