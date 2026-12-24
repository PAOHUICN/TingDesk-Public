import os
import threading
import time
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    QLockFile,
    QObject,
    QPoint,
    QSettings,
    QSize,
    QStandardPaths,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QActionGroup,
    QColor,
    QCursor,
    QIcon,
    QKeySequence,
    QPainter,
    QPen,
    QPixmap,
    QShortcut,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QMenu,
    QPlainTextEdit,
    QSizePolicy,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from .assets import DATA, SPEECH, default_asr, missing, valid
from .compact import (
    BAR_HEIGHT,
    BAR_WIDTH,
    BLUE,
    ICON_BAR_WIDTH,
    INK,
    PANEL_HEIGHT,
    RED,
    Float,
    Grip,
    Levels,
    Surface,
    bound,
    button,
    icon,
    label,
    screen_at,
    style_button,
)
from .platforms import KEYS, LINUX, Desktop, insertable
from .speech import DEMO_TEXT, Session, TextDemo


def mark():
    im = QPixmap(96, 96)
    im.fill(Qt.GlobalColor.transparent)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#2250CE"))
    p.drawRoundedRect(0, 0, 96, 96, 26, 26)
    for x, h in enumerate([18, 40, 63, 32, 18]):
        p.setPen(
            QPen(
                QColor("#ABF5DA" if x == 2 else "#FFFFFF"),
                8,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
            )
        )
        p.drawLine(20 + x * 14, 48 - h // 2, 20 + x * 14, 48 + h // 2)
    p.end()
    return QIcon(im)


class Hooks(QObject):
    key = Signal(str)
    progress = Signal(str, str, str, int)
    done = Signal(str, str, str)


class Window(Surface):
    def __init__(self):
        super().__init__(Qt.WindowType.Window | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.editing = self.manual = False
        self.backend = default_asr()
        self.testing_file = False
        self.choosing = False
        self.session = self.target = self.task = None
        self.internal = self.review = self.demo = False
        self.raw = self.answer = self.prev = ""
        self.quitting = False
        self.setWindowTitle("TingDesk")
        self.setWindowIcon(mark())
        self.setFixedSize(BAR_WIDTH, BAR_HEIGHT)
        self._make_bar()
        self.float = Float(self)
        self.center_bar()
        self.h = Hooks()
        self.h.progress.connect(self.onupdate)
        self.h.done.connect(self.done)
        self.h.key.connect(self.action, Qt.ConnectionType.QueuedConnection)
        self.platform = Desktop(
            lambda i: self.h.key.emit(("zh", "en", "cancel", "cancel")[i])
        )
        self._make_menus()
        self.controls(False)
        self._panel(None)
        self.esc = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self.esc.activated.connect(self.escape)
        issues = missing(backend=self.backend)
        if issues:
            self.problem(issues)

    def _make_bar(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 3, 8, 5)
        layout.setSpacing(0)
        self.panel = QWidget()
        self.panel.setFixedHeight(PANEL_HEIGHT)
        layout.addWidget(self.panel)
        fields = QVBoxLayout(self.panel)
        fields.setContentsMargins(3, 3, 3, 0)
        fields.setSpacing(3)
        top = QHBoxLayout()
        top.setSpacing(1)
        fields.addLayout(top)
        self.levels = Levels()
        self.status = label("", "color:#335588;font-size:11px;font-weight:600")
        self.status.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.elapsed = label("", "color:#526783;font-size:11px")
        self.swap = button("Original", self.compare, 52, "small", "Show original", 21)
        self.clear = button("", self.forget, 22, "small", "Clear text", 21)
        self.clear.setIcon(icon("clear"))
        self.clear.setIconSize(QSize(14, 14))
        self.copy = button("", self.copytext, 22, "small", "Copy text", 21)
        self.copy.setIcon(icon("copy", BLUE))
        self.copy.setIconSize(QSize(14, 14))
        self.insert = button(
            "Insert",
            self.insert_text,
            44,
            "insert",
            "Click a text field, then click Insert",
            21,
        )
        top.addWidget(self.levels)
        top.addWidget(self.status, 1)
        for b in (self.elapsed, self.swap, self.clear, self.copy, self.insert):
            top.addWidget(b)
        self.box = QPlainTextEdit()
        self.box.viewport().installEventFilter(self)
        self.box.document().setDocumentMargin(0)
        self.box.setMinimumSize(0, 0)
        self.box.setTabChangesFocus(True)
        self.box.setAccessibleName("Dictation text")
        self.box.setPlaceholderText("Start speaking…")
        self.box.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.notice = QPlainTextEdit()
        self.notice.setReadOnly(True)
        self.notice.setStyleSheet("color:#334A69;font-size:12px;")
        self.notice.setMinimumSize(0, 0)
        self.notice.document().setDocumentMargin(0)
        self.notice.setTabChangesFocus(True)
        self.notice.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        fields.addWidget(self.box, 1)
        fields.addWidget(self.notice, 1)
        divider = QWidget()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background:#E2E9F4")
        fields.addWidget(divider)

        self.toolbar = QWidget()
        self.toolbar.setFixedHeight(BAR_HEIGHT - 8)
        controls = QHBoxLayout(self.toolbar)
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(1)
        layout.addWidget(self.toolbar, 0, Qt.AlignmentFlag.AlignHCenter)
        self.grip = Grip()
        self.zh = button(
            "Dictate",
            lambda: self.action("zh", True),
            72,
            "start",
            "Dictate in Chinese",
        )
        self.en = button(
            "Translate", lambda: self.action("en", True), 80, "translate", "Translate"
        )
        line = QWidget()
        line.setFixedSize(1, 14)
        line.setStyleSheet("background:#DFE6F0")
        self.more = button("", self.popup, 22, "menu", "More options")
        self.more.setIcon(icon("dots", INK))
        self.fold = button("", self.toggle, 22, "fold", "Collapse")
        self.cancel = button(
            "", lambda: self.action("cancel"), 22, "cancel", "Cancel recording"
        )
        self.cancel.setIcon(icon("cancel", RED))
        for item in (
            self.grip,
            self.zh,
            self.en,
            line,
            self.more,
            self.fold,
            self.cancel,
        ):
            controls.addWidget(item)
        self.panel.hide()
        self.cancel.hide()

    def _make_menus(self):
        self.options = QMenu(self)
        self.settings = QSettings("TingDesk", "TingDesk")
        self.automatic = self.options.addAction("Auto-insert")
        self.automatic.setCheckable(True)
        self.automatic.setChecked(self.settings.value("autoInsert", True, type=bool))
        self.automatic.triggered.connect(
            lambda on: self.settings.setValue("autoInsert", on)
        )
        self.icons = self.options.addAction("Icons only")
        self.icons.setCheckable(True)
        self.icons.setChecked(self.settings.value("iconsOnly", False, type=bool))
        self.icons.toggled.connect(self.change_size)
        self.icons.triggered.connect(lambda on: self.settings.setValue("iconsOnly", on))
        self.engines = self.options.addMenu("Speech engine")
        self.engine_group = QActionGroup(self.engines)
        for name, title in (
            ("whisper", "Whisper Base"),
            ("sensevoice", "SenseVoiceSmall"),
        ):
            item = self.engines.addAction(title)
            item.setData(name)
            item.setCheckable(True)
            item.setChecked(name == self.backend)
            self.engine_group.addAction(item)
        self.engine_group.triggered.connect(self.choose_engine)
        self.engines.aboutToShow.connect(self.refresh_engines)
        self.options.addSeparator()
        self.example = self.options.addAction(
            "Try text translation", lambda: self.action("demo", True)
        )
        self.file_test = self.options.addAction("Test local WAV…", self.choose_file)
        self.last_action = self.options.addAction("Edit last result", self.edit_result)
        self.options.addSeparator()
        self.tips = self.options.addAction("Shortcuts and help", self.show_help)
        self.info = self.options.addAction("Privacy and licenses", self.show_privacy)
        self.options.addAction("Center bar at bottom", self.center_bar)
        self.options.addSeparator()
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.options.addAction("Hide to tray", self.close)
        self.options.addAction("Quit TingDesk", lambda: self.action("quit"))

        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.setToolTip("TingDesk")
        tray_menu = QMenu(self)
        for title, cmd in [
            ("Show dictation bar", "show"),
            ("Dictate in Chinese", "zh"),
            ("Translate", "en"),
            ("Cancel recording", "cancel"),
            ("Quit", "quit"),
        ]:
            tray_menu.addAction(title).triggered.connect(
                lambda checked=False, k=cmd: self.action(k, True)
            )
        self.tray.setContextMenu(tray_menu)
        self.tray.activated.connect(
            lambda reason: (
                self.present()
                if reason == QSystemTrayIcon.ActivationReason.Trigger
                else None
            )
        )
        self.tray.show()
        self.hint = "Click a text field before dictating."
        if LINUX:
            profile = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
            if (profile / "kglobalaccel/localvoice-toggle.desktop").exists():
                self.hint = "Keys in use. Click the bar."
            elif not (
                Path(os.getenv("XDG_RUNTIME_DIR", "/tmp")) / "local-voice-fcitx.sock"
            ).is_socket():
                self.hint = "Fcitx5 offline. Use Copy."
            else:
                self.hint = "Set up shortcuts in KDE."
        elif self.platform.failed:
            failed = ", ".join(
                k for i, k in enumerate(KEYS) if self.platform.failed & (1 << i)
            )
            self.hint = "Unavailable shortcuts: " + failed
        self.more.setToolTip("More options · " + self.hint)

    def refresh_engines(self):
        for item in self.engine_group.actions():
            item.setEnabled(all(valid(DATA / n, False) for n in SPEECH[item.data()]))

    def choose_engine(self, item):
        if not self.session:
            self.backend = item.data()
            self.show_notice(
                "Speech engine",
                item.text() + " selected for this session. No files downloaded.",
            )

    def choose_file(self):
        if self.session or self.choosing:
            return
        self.choosing = True
        try:
            path, _ = QFileDialog.getOpenFileName(
                self,
                "Choose an authorized 16 kHz mono PCM16 WAV (up to 60 s)",
                "",
                "WAV files (*.wav *.WAV)",
            )
        finally:
            self.choosing = False
        if path:
            self.action("file", True, Path(path))

    def show_privacy(self):
        if not self.session:
            self.show_notice(
                "Privacy and licenses",
                "Audio stays local. Insert sends text to the chosen app. Copy uses the system clipboard. "
                "Clear the last result with the trash button.\n"
                "TingDesk code (MIT). Qt, PySide6 and Shiboken (LGPL). "
                "See PRIVACY.md, NOTICE.md and licenses/ in the app folder.",
            )

    def popup(self):
        menu = self.options
        anchor = self.more.mapToGlobal(QPoint(0, 0))
        g = screen_at(anchor)
        sz = menu.sizeHint()
        y = anchor.y() - sz.height() - 8
        if y < g.top():
            y = anchor.y() + self.more.height() + 8
        menu.popup(bound(QPoint(anchor.x() + 40 - sz.width(), y), sz, g))

    def center_bar(self):
        g = screen_at(QCursor.pos())
        pt = QPoint(g.center().x() - self.width() // 2, g.bottom() - self.height() - 44)
        self.move(bound(pt, self.size(), g))

    def change_size(self):
        self.controls(False)
        self._panel(self.panel_kind)

    def _panel(self, kind):
        if kind is not None:
            self.float.reset()
        if kind != "result":
            self.set_editing(False)
        self.panel_kind = kind
        old = self.geometry()
        self.panel.setVisible(kind is not None)
        result = kind == "result"
        self.box.setVisible(kind in ("live", "result"))
        self.notice.setVisible(kind == "notice")
        self.elapsed.setVisible(kind == "live")
        self.levels.setVisible(kind == "live" and self.levels.source is not None)
        self.swap.setVisible(result and self.swap.isEnabled())
        self.copy.setVisible(result)
        self.insert.setVisible(result)
        self.clear.setVisible(result)
        if kind:
            glyph, tip = "down", "Collapse"
        elif self.raw or self.answer:
            glyph, tip = "up", "Show last result"
        elif QSystemTrayIcon.isSystemTrayAvailable():
            glyph, tip = "hide", "Hide to tray"
        else:
            glyph, tip = "hide", "Minimize"
        self.fold.setIcon(icon(glyph))
        style_button(self.fold, "fold", "", tip)
        width = BAR_WIDTH if kind else self.bar_width
        height = BAR_HEIGHT + (PANEL_HEIGHT if kind else 0)
        if self.size() != QSize(width, height):
            self.setFixedSize(width, height)
            # Keep the controls centered under the panel when icons are used.
            pt = QPoint(
                old.left() + (old.width() - width) // 2, old.bottom() + 1 - height
            )
            self.move(bound(pt, self.size(), screen_at(old.center())))
            self.layout().activate()

    def show_notice(self, title, text):
        self.status.setText(title)
        self.notice.setPlainText(text)
        self.notice.setToolTip(text)
        self._panel("notice")

    def problem(self, issues):
        self.show_notice(
            "Missing files", "Check " + ", ".join(issues) + "\nModels: " + str(DATA)
        )

    def show_help(self):
        if self.session:
            return
        self.show_notice(
            "Press again to finish",
            f"{KEYS[0]} Dictate   {KEYS[1]} Translate\n{KEYS[2]} Cancel\n{self.hint}",
        )

    def show_result(self):
        if not self.session and (self.raw or self.answer):
            self.status.setText("Transcript" if self.review else self.result_title)
            self._panel("result")

    def set_editing(self, enabled):
        # Only the text editor needs keyboard focus. A click on Dictate, Done
        # or Insert must leave the destination app's input context intact.
        if self.editing == enabled:
            return
        self.editing = enabled
        self.setProperty("editing", enabled)
        visible, pos = self.isVisible(), self.pos()
        self.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus, not enabled)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, not enabled)
        self.move(pos)
        if visible:
            self.show()
        if enabled:
            self.activateWindow()
            self.box.setFocus(Qt.FocusReason.MouseFocusReason)

    def edit_result(self):
        if self.session or not (self.raw or self.answer):
            return
        self.show_result()
        self.set_editing(True)

    def eventFilter(self, obj, event):
        if (
            event.type() == QEvent.Type.MouseButtonPress
            and obj == self.box.viewport()
            and not self.box.isReadOnly()
        ):
            self.set_editing(True)
        return super().eventFilter(obj, event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if (
            event.type() == QEvent.Type.ActivationChange
            and self.editing
            and not self.isActiveWindow()
        ):
            # Let the window manager finish moving focus before remapping.
            QTimer.singleShot(0, self.leave_editor)

    def leave_editor(self):
        if not self.isActiveWindow():
            self.set_editing(False)

    def escape(self):
        if self.session:
            self.action("cancel")
        elif self.panel_kind:
            self._panel(None)
        else:
            self.minimize()

    def minimize(self):
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.hide()
        else:
            self.showMinimized()

    def toggle(self):
        if self.session:
            return
        if self.panel_kind:
            self._panel(None)
        elif self.raw or self.answer:
            self.show_result()
        else:
            self.minimize()

    def present(self):
        self.move(bound(self.pos(), self.size(), screen_at(self.geometry().center())))
        self.showNormal()
        self.raise_()

    def closeEvent(self, e):
        if self.session and (self.internal or self.manual):
            self.session.action("cancel")
        if not self.quitting and QSystemTrayIcon.isSystemTrayAvailable():
            e.ignore()
            self.hide()
        else:
            self.quitting = True
            e.accept()
            QApplication.quit()

    def shutdown(self):
        self.levels.listen(None)
        self.float.reset()
        if self.session:
            self.session.action("cancel")
            self.platform.draft(self.target, "")
            if self.task:
                self.task.join(2)
            self.session = None
        self.platform.close()
        self.tray.hide()

    def controls(self, busy):
        self.zh.setEnabled(True)
        self.en.setEnabled(True)
        self.cancel.setVisible(busy)
        self.cancel.setEnabled(busy)
        self.fold.setVisible(not busy)
        self.example.setEnabled(not busy)
        self.file_test.setEnabled(not busy)
        self.engines.setEnabled(not busy)
        self.info.setEnabled(not busy)
        self.automatic.setEnabled(not busy)
        self.icons.setEnabled(not busy)
        self.tips.setEnabled(not busy)
        self.last_action.setEnabled(not busy and bool(self.answer or self.raw))
        self.swap.setEnabled(not busy and bool(self.raw) and self.raw != self.answer)
        self.box.setReadOnly(busy)
        self.clear.setEnabled(not busy)
        self.copy.setEnabled(not busy)
        self.insert.setEnabled(not busy)
        self.zh.setIcon(icon("mic", BLUE))
        self.en.setIcon(icon("translate", INK))
        compact = self.icons.isChecked()
        self.bar_width = ICON_BAR_WIDTH if compact else BAR_WIDTH
        self.toolbar.setFixedWidth(self.bar_width - 16)
        self.zh.setFixedWidth(27 if compact else 72)
        self.en.setFixedWidth(27 if compact else 80)
        style_button(
            self.zh,
            "start",
            "" if compact else "Dictate",
            "Dictate in Chinese · " + KEYS[0],
        )
        style_button(
            self.en,
            "translate",
            "" if compact else "Translate",
            "Translate Chinese to English · " + KEYS[1],
        )
        self.stage = None
        self.levels.listen(None)

    def set_stage(self, stage):
        if self.stage == stage:
            return
        self.stage = stage
        compact = self.icons.isChecked()
        if stage in ("zh", "polishing"):
            self.zh.setIcon(icon("stop", RED))
            use_raw = stage == "polishing"
            style_button(
                self.zh,
                "stop",
                "" if compact else ("Skip" if use_raw else "Done"),
                ("Use original" if use_raw else "Finish dictation") + " · " + KEYS[0],
            )
            self.en.setEnabled(not use_raw)
            self.en.setToolTip("Finish and translate · " + KEYS[1])
        else:
            self.zh.setEnabled(False)
            self.zh.setIcon(icon("mic", "#93A4BD"))
            self.en.setEnabled(stage == "en")
            self.en.setIcon(icon("stop", RED))
            style_button(
                self.en,
                "stop",
                "" if compact else ("Done" if stage == "en" else "Working"),
                "Finish and translate · " + KEYS[1],
            )
        if self.internal:
            self.levels.listen(self.session.cap if stage in ("zh", "en") else None)
            self._panel("live")

    def compare(self):
        if self.review:
            self.raw = self.box.toPlainText()
        else:
            self.answer = self.box.toPlainText()
        self.review = not self.review
        self.box.setPlainText(self.raw if self.review else self.answer)
        self.status.setText("Transcript" if self.review else self.result_title)
        style_button(
            self.swap,
            "small",
            "Result" if self.review else "Original",
            "Show result" if self.review else "Show original",
        )

    def forget(self):
        self.prev = self.raw = self.answer = ""
        self.float.reset()
        self.status.clear()
        self.notice.clear()
        self.notice.setToolTip("")
        self.review = False
        self.box.clear()
        style_button(self.swap, "small", "Original", "Show original")
        self.swap.setEnabled(False)
        self.last_action.setEnabled(False)
        self._panel(None)

    def copytext(self):
        if self.box.toPlainText():
            QApplication.clipboard().setText(self.box.toPlainText())
            self.status.setText("Copied")

    def insert_text(self):
        """Send the visible version, including edits, once on explicit request."""
        if self.session or not (self.raw or self.answer):
            return
        text = self.box.toPlainText()
        if not insertable(text):
            failure = "Single line" if text.strip() else "No text"
        else:
            target = (
                None if self.editing or self.isActiveWindow() else self.platform.focus()
            )
            if target == "private":
                failure = "Protected"
            elif not target:
                failure = "Pick a field"
            elif self.platform.commit(target, text):
                self._panel(None)
                self.float.display("Inserted", text, "", 1500)
                return
            else:
                failure = "Not inserted"
        self.show_result()
        self.status.setText(failure)
        self.present()

    def action(self, key, manual=False, path=None):
        if key == "quit":
            self.quitting = True
            QApplication.quit()
            return
        if self.choosing or (key == "file" and path is None):
            return
        if key == "tray":
            if not QSystemTrayIcon.isSystemTrayAvailable():
                self.present()
            return
        if key == "show":
            self.present()
            return
        if key == "insert":
            self.insert_text()
            return
        if self.session:
            if key in ("zh", "en", "cancel"):
                self.session.action(key)
            return
        if key == "cancel":
            return
        issues = missing(backend=self.backend, text_only=key == "demo")
        if issues:
            self.problem(issues)
            self.present()
            return
        demo = key == "demo"
        local = demo or key == "file" or self.editing or self.isActiveWindow()
        target = None if local else self.platform.focus()
        if target == "private":
            self.float.display(
                "Microphone off",
                "Protected field",
                "Select a regular text field.",
                3000,
            )
            return
        self.demo, self.manual = demo, manual
        self.testing_file = key == "file"
        self.internal = (
            local or not self.automatic.isChecked() or (manual and not target)
        )
        self.target = None if self.internal else target
        self.forget()
        self.controls(True)
        self.prev = ""
        if self.internal:
            self.present()
        if demo:
            self.session = TextDemo()
            self.onupdate("translating", DEMO_TEXT, "", 0)
        else:
            self.session = Session(
                key == "en", path if self.testing_file else None, backend=self.backend
            )
            self.onupdate("en" if self.session.english else "zh", "", "", 0)
        self.task = threading.Thread(
            target=self.worker, args=(self.session,), daemon=True
        )
        self.task.start()

    def worker(self, session):
        try:
            result = session.run(self.h.progress.emit)
        except Exception as ex:
            result = ("error", "", str(ex)[:180] or type(ex).__name__)
        self.h.done.emit(*result)

    def onupdate(self, stage, raw, draft, sec):
        if not self.session or self.session.cancel.is_set():
            return
        if draft != self.prev and self.target:
            reply = self.platform.draft(self.target, draft)
            if reply == b"private":
                self.session.action("cancel")
                return
            if reply not in (None, b"ok", b"disabled"):
                self.target = None
            self.prev = draft
        self.set_stage(stage)
        recording = stage in ("zh", "en")
        zh = stage in ("zh", "polishing")
        head = {
            "zh": "Listening",
            "en": "Translate",
            "polishing": "Polishing",
            "translating": "Translating",
        }[stage]
        if self.demo:
            head = "Text demo"
        elif self.testing_file and recording:
            head = "Local WAV"
        clock = f"{sec // 60:02d}:{sec % 60:02d}"
        body = raw if zh or not draft else raw + "\n" + draft
        self.status.setText(head)
        self.elapsed.setVisible(self.internal and not self.demo)
        self.elapsed.setText(clock + " / 01:00")
        self.box.setPlainText(body)
        bar = self.box.verticalScrollBar()
        bar.setValue(bar.maximum())
        if not self.internal:
            key = KEYS[0] if zh else KEYS[1]
            if not recording and not zh:
                keys = "Please wait"
            elif self.manual and self.icons.isChecked():
                keys = "Click ■ to stop" if recording else "Click ■ to skip"
            else:
                keys = ("Click" if self.manual else key) + (
                    " Done" if recording else " Skip"
                )
            self.float.display(
                head + "  " + clock,
                body or "Start speaking…",
                keys,
                capture=self.session.cap if recording else None,
            )

    def done(self, mode, raw, text):
        if not self.session:
            return
        if self.session.cancel.is_set():
            mode = "cancel"
            raw = text = ""
        elif mode == "zh" and self.session.skip.is_set():
            text = raw
        self.session = None
        self.task = None
        self.prev = ""
        self.raw = raw if mode not in ("error", "cancel") else ""
        self.answer = text if mode not in ("error", "cancel") else ""
        self.controls(False)
        self.float.reset()
        self.box.setPlainText(text if mode not in ("error", "cancel") else "")
        if mode in ("cancel", "error"):
            self.platform.draft(self.target, "")
            msg = "Canceled" if mode == "cancel" else text
            if self.internal and mode == "error":
                self.show_notice("Dictation stopped", msg)
            else:
                self._panel(None)
                if not self.internal:
                    self.float.display("TingDesk", msg, "", 2300)
            return
        inserted = (
            mode != "failed"
            and not self.internal
            and bool(self.target)
            and self.platform.commit(self.target, text)
        )
        if self.target and not inserted:
            self.platform.draft(self.target, "")
        self.result_title = (
            "Translation"
            if mode == "en"
            else ("Polished" if text != raw else "Transcript")
        )
        if mode == "failed":
            self.result_title = "No translation"
        elif not self.internal and not inserted:
            self.result_title = "Not inserted"
        elif self.demo:
            self.result_title = "Demo"
        if inserted:
            self._panel(None)
            self.float.display("Inserted", text, self.result_title, 1900)
        else:
            self.show_result()
            self.present()


def start(cmd):
    app = QApplication(["TingDesk"])
    app.setApplicationName("TingDesk")
    app.setQuitOnLastWindowClosed(False)
    folder = Path(
        QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation
        )
    )
    folder.mkdir(parents=True, exist_ok=True)
    import hashlib

    name = "TingDesk-" + hashlib.sha256(str(folder).encode()).hexdigest()[:16]
    lock = QLockFile(str(folder / "session.lock"))
    if not lock.tryLock(100):
        for i in range(30):
            client = QLocalSocket()
            client.connectToServer(name)
            if client.waitForConnected(100):
                client.write(cmd.encode() + b"\n")
                client.waitForBytesWritten(900)
                client.disconnectFromServer()
                return 0
            time.sleep(0.08)
        return 2
    if cmd in ("cancel", "insert"):
        return 0
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    QLocalServer.removeServer(name)
    if not server.listen(name):
        return 3
    ui = Window()

    def receive():
        while server.hasPendingConnections():
            c = server.nextPendingConnection()
            if c.canReadLine() or c.waitForReadyRead(250):
                op = bytes(c.readLine(24)).strip().decode("ascii", "ignore")
                if op in ("show", "zh", "en", "cancel", "demo", "insert"):
                    ui.action(op)
            c.disconnectFromServer()
            c.deleteLater()

    server.newConnection.connect(receive)
    app.aboutToQuit.connect(ui.shutdown)
    QTimer.singleShot(0, lambda: ui.action(cmd))
    code = app.exec()
    server.close()
    lock.unlock()
    return code
