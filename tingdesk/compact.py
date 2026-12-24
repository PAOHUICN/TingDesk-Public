"""Small, keyboard-accessible Qt controls for TingDesk's input bar."""

import sys

from PySide6.QtCore import QPoint, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

BLUE = "#2453CE"
INK = "#253551"
MUTED = "#64738C"
PAPER = "#FFFFFF"
RED = "#CD3F48"
BAR_WIDTH = 232
ICON_BAR_WIDTH = 132
BAR_HEIGHT = 38
PANEL_HEIGHT = 84

STYLE = """
QWidget { color:#192D49; font-size:12px; background:transparent; }
QPushButton {
    padding:0px; border:1px solid transparent; border-radius:5px;
    color:#243655; font-weight:500;
}
QPushButton:hover { background:#EFF3FA; }
QPushButton:pressed { background:#DFE8F8; }
QWidget[editing="true"] QPushButton:focus { border:1px solid #7699F6; }
QPushButton#start { color:#184EC2; font-weight:600; }
QPushButton#start:hover { background:#EAF0FF; }
QPushButton#start:pressed { background:#DDE7FC; }
QPushButton#stop { background:#FFF0F0; color:#B42D38; font-weight:600; }
QPushButton#stop:hover { background:#FFE1E3; }
QPushButton#small { font-size:11px; color:#355393; border-radius:4px; }
QPushButton#insert { font-size:11px; background:#EAF0FF; color:#1748BD; border-radius:4px; }
QPushButton#insert:hover { background:#DAE5FF; }
QPushButton#cancel:hover { background:#FFE8EA; }
QPushButton:disabled, QPushButton#start:disabled, QPushButton#stop:disabled {
    color:#A1ACBF; background:transparent;
}
QPlainTextEdit {
    background:transparent; border:none; padding:0; font-size:13px;
    selection-background-color:#2453CE; selection-color:#FFFFFF;
}
QScrollBar:vertical { background:transparent; width:5px; margin:0; }
QScrollBar::handle:vertical { background:#C3CEE2; min-height:12px; border-radius:2px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:transparent; }
QMenu { background:white; color:#192D49; border:1px solid #D6DFEC; padding:4px; font-size:12px; }
QMenu::item { padding:5px 14px; border-radius:5px; }
QMenu::item:selected { background:#EAF0FF; color:#1748BD; }
QMenu::item:disabled { color:#98A5BC; }
QMenu::separator { height:1px; background:#E2E9F4; margin:4px; }
"""


def icon(kind, color=MUTED):
    """Draw on a 20-unit grid, with high-DPI backing pixels."""
    im = QPixmap(60, 60)
    im.setDevicePixelRatio(3)
    im.fill(Qt.GlobalColor.transparent)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    ink = QColor(color)
    p.setPen(
        QPen(
            ink,
            1.7,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    line = p.drawLine
    if kind == "mic":
        p.drawRoundedRect(QRectF(7, 2.1, 6, 10), 3, 3)
        p.drawArc(QRectF(4, 3.4, 12, 12), 180 * 16, 180 * 16)
        line(10, 16, 10, 18)
    elif kind == "stop":
        p.setBrush(ink)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(4.5, 4.5, 11, 11), 2, 2)
    elif kind == "translate":
        line(2, 5, 12, 5)
        line(7, 2, 7, 5)
        p.drawArc(QRectF(-8, -5, 18.5, 19), 0, -70 * 16)
        line(4, 8, 9, 13)
        line(10, 17, 14, 8)
        line(14, 8, 18, 17)
        line(12, 14, 16, 14)
    elif kind == "dots":
        p.setBrush(ink)
        p.setPen(Qt.PenStyle.NoPen)
        for x in (4, 10, 16):
            p.drawEllipse(QRectF(x - 1.4, 8.6, 2.8, 2.8))
    elif kind == "hide":
        line(5, 10, 15, 10)
    elif kind == "cancel":
        line(5, 5, 15, 15)
        line(5, 15, 15, 5)
    elif kind in ("up", "down"):
        a, b = (12, 7) if kind == "up" else (8, 13)
        line(5, a, 10, b)
        line(10, b, 15, a)
    elif kind == "copy":
        p.drawRoundedRect(QRectF(7, 7, 10, 11), 2, 2)
        p.drawPolyline(
            [QPoint(4, 13), QPoint(3, 13), QPoint(3, 2), QPoint(12, 2), QPoint(12, 4)]
        )
    elif kind == "clear":
        line(3, 5, 17, 5)
        line(8, 2, 12, 2)
        p.drawRoundedRect(QRectF(5, 5, 10, 12), 1.5, 1.5)
        line(9, 8, 9, 14)
        line(12, 8, 12, 14)
    p.end()
    return QIcon(im)


def button(title, fn, w, kind, tip, h=26):
    b = QPushButton(title)
    b.clicked.connect(lambda: fn())
    b.setFixedSize(w, h)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setIconSize(QSize(15, 15))
    style_button(b, kind, title, tip)
    return b


def style_button(b, kind, title, tip):
    if kind != b.objectName():
        b.setObjectName(kind)
        b.style().unpolish(b)
        b.style().polish(b)
        b.update()
    b.setText(title)
    b.setAccessibleName(tip)
    b.setToolTip(tip)


def label(text="", style=""):
    obj = QLabel(text)
    obj.setTextFormat(Qt.TextFormat.PlainText)
    obj.setStyleSheet(style)
    obj.setMinimumWidth(0)
    return obj


def screen_at(pos):
    return (
        QApplication.screenAt(pos) or QApplication.primaryScreen()
    ).availableGeometry()


def bound(pos, sz, rect):
    return QPoint(
        max(rect.left(), min(pos.x(), rect.right() + 1 - sz.width())),
        max(rect.top(), min(pos.y(), rect.bottom() + 1 - sz.height())),
    )


class Surface(QWidget):
    """Small floating surface with a transparent rim for its shadow."""

    def __init__(self, flags):
        super().__init__(
            None,
            flags
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(STYLE)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        card = QRectF(self.rect()).adjusted(2.5, 2.5, -2.5, -3.5)
        p.setPen(Qt.PenStyle.NoPen)
        for inset, alpha in [(1.5, 6), (0.75, 10)]:
            p.setBrush(QColor(18, 42, 89, alpha))
            p.drawRoundedRect(
                card.adjusted(-inset, 1 - inset, inset, 1 + inset),
                7 + inset,
                7 + inset,
            )
        p.setBrush(QColor(PAPER))
        p.setPen(QPen(QColor("#CED9E9"), 1))
        p.drawRoundedRect(card, 7, 7)
        p.end()


class Grip(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(12, 26)
        self.setToolTip("Drag to move · Double-click to center")
        self.setAccessibleName("Move dictation bar")
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.offset = None

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#778BA8" if self.underMouse() else "#A4B3CB"))
        for y in (9, 13, 17):
            for x in (4, 8):
                p.drawEllipse(QRectF(x - 1, y - 1, 2, 2))
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.offset = event.globalPosition().toPoint() - self.window().pos()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self.offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            pt = event.globalPosition().toPoint()
            w = self.window()
            w.move(bound(pt - self.offset, w.size(), screen_at(pt)))

    def mouseReleaseEvent(self, event):
        self.offset = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.offset = None
            self.window().center_bar()


class Levels(QWidget):
    """A short envelope of the most recent PCM samples, drawn only while listening."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(22, 16)
        self.peaks = [0] * 6
        self.source = None
        self.tick = QTimer(self)
        self.tick.setInterval(90)
        self.tick.timeout.connect(self.sample)

    def listen(self, capture):
        if self.source is capture:
            return
        self.source = capture
        self.peaks = [0] * 6
        if capture is None:
            self.tick.stop()
        else:
            self.tick.start()
        self.update()

    def sample(self):
        if self.source is None:
            return
        chunk = self.source.buffer[-2880:]
        values = memoryview(chunk)[: len(chunk) // 2 * 2].cast("h")
        peak = max(map(abs, values), default=0)
        self.peaks = self.peaks[1:] + [min(1, (peak / 12500) ** 0.6)]
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(BLUE), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for i, peak in enumerate(self.peaks):
            h = 1 + round(peak * 5)
            p.drawLine(3 + 3 * i, 8 - h, 3 + 3 * i, 8 + h)
        p.end()


class Float(Surface):
    """Read-only preview that never takes focus from the destination field."""

    def __init__(self, bar):
        F = Qt.WindowType
        flags = F.Tool | F.WindowDoesNotAcceptFocus | F.WindowTransparentForInput
        if sys.platform.startswith("linux"):
            flags |= F.X11BypassWindowManagerHint
        super().__init__(flags)
        self.bar = bar
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedWidth(BAR_WIDTH)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(11, 6, 11, 8)
        layout.setSpacing(2)
        line = QHBoxLayout()
        line.setSpacing(4)
        self.levels = Levels()
        line.addWidget(self.levels)
        self.title = label("", "color:#234EB9;font-size:11px;font-weight:600")
        self.caption = label("", "color:#586B84;font-size:10px")
        line.addWidget(self.title)
        line.addStretch()
        line.addWidget(self.caption)
        layout.addLayout(line)
        self.body = label("", "font-size:13px;color:#1B2A45")
        layout.addWidget(self.body)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.reset)

    def reset(self):
        self.timer.stop()
        self.levels.listen(None)
        self.hide()
        for part in (self.title, self.body, self.caption):
            part.clear()

    def display(self, head, body, hint, ms=0, capture=None):
        self.timer.stop()
        self.levels.listen(capture)
        self.levels.setVisible(capture is not None)
        self.title.setText(head)
        hint_width = (
            self.width()
            - 31
            - self.title.fontMetrics().horizontalAdvance(head)
            - (26 if capture is not None else 0)
        )
        elide = Qt.TextElideMode
        self.caption.setText(
            self.caption.fontMetrics().elidedText(
                hint, elide.ElideRight, max(0, hint_width)
            )
        )
        lines = body.splitlines()[-2:] or [""]
        self.body.setText(
            "\n".join(
                self.body.fontMetrics().elidedText(
                    s, elide.ElideLeft, self.width() - 24
                )
                for s in lines
            )
        )
        self.setFixedHeight(
            32 + max(19, self.body.fontMetrics().lineSpacing()) * len(lines)
        )
        if self.bar.isVisible():
            rect = self.bar.geometry()
            g = screen_at(rect.center())
            y = rect.top() - self.height() + 2
            if y < g.top():
                y = rect.bottom() - 1
            pt = QPoint(rect.center().x() - self.width() // 2, y)
        else:
            g = screen_at(QCursor.pos())
            pt = QPoint(
                g.center().x() - self.width() // 2, g.bottom() - self.height() - 48
            )
        self.move(bound(pt, self.size(), g))
        self.show()
        if ms:
            self.timer.start(ms)
