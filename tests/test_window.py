import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import unittest
from unittest.mock import Mock, patch

from tingdesk import desktop as d
from tingdesk.speech import Session


class Interface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = d.QApplication.instance() or d.QApplication([])

    def setUp(self):
        self.platform = Mock(failed=0)
        self.platform.draft.return_value = b"ok"
        self.platform.commit.return_value = True
        self.platform.focus.return_value = b"idold"
        with (
            patch.object(d, "Desktop", return_value=self.platform),
            patch.object(
                d,
                "QSettings",
                return_value=Mock(value=lambda key, default, **kw: default),
            ),
            patch.object(d, "missing", return_value=[]),
        ):
            self.w = d.Window()
        self.w.internal = False
        self.w.target = b"idold"
        self.w.session = Session(False)

    def tearDown(self):
        self.w.shutdown()
        self.w.float.hide()
        self.w.hide()
        self.w.deleteLater()
        self.app.processEvents()

    def test_late_cancel(self):
        self.w.session.action("cancel")
        self.w.done("zh", "草稿", "结果")
        self.platform.commit.assert_not_called()
        self.assertEqual(self.w.box.toPlainText(), "")

    def test_skip_waiting_in_queue(self):
        self.w.session.action("zh")
        self.w.session.action("zh")
        self.w.done("zh", "保留原文", "已润色")
        self.platform.commit.assert_called_once_with(b"idold", "保留原文")

    def test_cancel_clears_preedit(self):
        self.w.onupdate("zh", "草稿", "草稿", 2)
        self.w.done("cancel", "", "")
        self.platform.draft.assert_called_with(b"idold", "")
        self.platform.commit.assert_not_called()

    def test_failed_translation(self):
        self.w.done("failed", "中文", "中文")
        self.assertEqual(self.w.box.toPlainText(), "中文")
        self.platform.commit.assert_not_called()

    def test_privacy(self):
        self.w.session = None
        self.platform.focus.return_value = "private"
        with (
            patch.object(d, "missing", return_value=[]),
            patch.object(d, "Session") as s,
        ):
            self.w.action("zh")
            s.assert_not_called()

    def test_focus_changes_disable_external_output(self):
        self.platform.draft.return_value = b"changed"
        self.w.onupdate("zh", "草稿", "草稿", 2)
        self.w.done("zh", "草稿", "确定")
        self.platform.commit.assert_not_called()
        self.assertEqual(self.w.box.toPlainText(), "确定")

    def test_error_not_reviewable_as_text(self):
        self.w.done("error", "", "麦克风错误")
        self.assertFalse(self.w.answer)
        self.assertFalse(self.w.swap.isEnabled())

    def test_shutdown_no_late_commit(self):
        self.w.shutdown()
        self.w.done("zh", "草稿", "结果")
        self.platform.commit.assert_not_called()

    def test_success_and_clear(self):
        self.w.prev = "机密草稿"
        self.w.done("en", "原文", "Output text")
        self.platform.commit.assert_called_once_with(b"idold", "Output text")
        self.w.forget()
        self.assertFalse(self.w.float.isVisible())
        self.assertEqual(self.w.float.body.text(), "")
        self.assertFalse(
            self.w.raw or self.w.answer or self.w.prev or self.w.box.toPlainText()
        )

    def test_no_reentrant_capture(self):
        with patch.object(d, "Session") as s:
            self.w.action("demo")
            self.w.action("zh")
            s.assert_not_called()

    def test_overlay_only_platform(self):
        for reply in (None, b"disabled"):
            self.platform.draft.return_value = reply
            self.w.session = Session(False)
            self.w.target = True
            self.w.onupdate("zh", "草稿", "草稿", 1)
            self.w.done("zh", "确定", "确定")
            self.platform.commit.assert_called_once_with(True, "确定")
            self.platform.commit.reset_mock()

    def test_close_window_stops_internal_mic(self):
        self.w.internal = True
        with patch.object(
            d.QSystemTrayIcon, "isSystemTrayAvailable", return_value=True
        ):
            self.w.closeEvent(Mock())
        self.assertTrue(self.w.session.cancel.is_set())

    def test_idle_bar_and_options(self):
        self.w.session = None
        self.w.present()
        self.app.processEvents()
        self.assertLessEqual(self.w.width(), 232)
        self.assertLessEqual(self.w.height(), 38)
        self.assertTrue(self.w.zh.isVisible() and self.w.en.isVisible())
        self.assertFalse(self.w.box.isVisible())
        self.assertIn(self.w.example, self.w.options.actions())
        self.assertEqual(self.w.zh.text(), "Dictate")
        self.assertEqual(self.w.en.text(), "Translate")

    def test_review_can_fold_without_losing_edits(self):
        self.w.internal = True
        self.w.present()
        self.w.done("en", "原话", "First version")
        self.assertTrue(self.w.box.isVisible())
        self.assertLessEqual(self.w.height(), 122)
        self.w.box.setPlainText("Edited")
        self.w.fold.click()
        self.assertFalse(self.w.box.isVisible())
        self.assertLessEqual(self.w.height(), 38)
        self.w.fold.click()
        self.assertTrue(self.w.box.isVisible())
        self.assertEqual(self.w.box.toPlainText(), "Edited")
        self.w.swap.click()
        self.assertEqual(self.w.box.toPlainText(), "原话")
        self.w.swap.click()
        self.assertEqual(self.w.box.toPlainText(), "Edited")
        self.w.clear.click()
        self.assertFalse(self.w.box.isVisible())
        self.assertFalse(self.w.answer or self.w.raw)

    def test_fixed_toolbar_anchor(self):
        self.w.internal = True
        self.w.present()
        self.app.processEvents()
        y = self.w.zh.mapToGlobal(self.w.zh.rect().center()).y()
        self.w.done("zh", "测试", "测试")
        self.app.processEvents()
        self.assertEqual(y, self.w.zh.mapToGlobal(self.w.zh.rect().center()).y())

    def test_small_nonactivating_overlay(self):
        self.w.onupdate(
            "en", "这是一段很长的测试" * 60, "a long line of text " * 80, 17
        )
        self.assertLessEqual(self.w.float.width(), 232)
        self.assertLessEqual(self.w.float.height(), 80)
        self.assertTrue(
            self.w.float.windowFlags() & d.Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.assertTrue(
            self.w.float.windowFlags() & d.Qt.WindowType.WindowTransparentForInput
        )
        self.assertEqual(self.w.float.body.text().count("\n"), 1)
        self.assertLess(len(self.w.float.body.text()), 120)

    def test_error_stays_readable_and_dismisses(self):
        self.w.internal = True
        self.w.present()
        self.w.done("error", "", "没有听清，请重试")
        self.assertTrue(self.w.panel.isVisible())
        self.assertIn("没有听清", self.w.notice.toPlainText())
        self.assertFalse(self.w.copy.isVisible())
        self.w.fold.click()
        self.assertLessEqual(self.w.height(), 38)

    def test_record_controls_and_escape(self):
        self.w.internal = True
        self.w.present()
        self.w.controls(True)
        self.w.onupdate("zh", "正在听写", "正在听写", 18)
        self.assertTrue(self.w.cancel.isVisible())
        self.assertFalse(self.w.swap.isVisible())
        self.assertFalse(self.w.example.isEnabled())
        self.assertIn("00:18", self.w.elapsed.text())
        self.assertEqual(self.w.zh.text(), "Done")
        self.w.escape()
        self.assertTrue(self.w.session.cancel.is_set())

    def test_english_recording_uses_one_stop_button(self):
        self.w.session = Session(True)
        self.w.internal = True
        self.w.controls(True)
        self.w.onupdate("en", "今天", "Today", 3)
        self.assertFalse(self.w.zh.isEnabled())
        self.assertEqual(self.w.en.text(), "Done")
        self.w.en.click()
        self.assertTrue(self.w.session.stop.is_set())

    def test_start_in_chinese_and_finish_as_english(self):
        self.w.internal = True
        self.w.controls(True)
        self.w.onupdate("zh", "试一下", "试一下", 2)
        self.w.en.click()
        self.assertTrue(self.w.session.english and self.w.session.stop.is_set())

    def test_compact_menu_exposes_demo_and_help(self):
        self.w.session = None
        self.w.present()
        self.w.more.click()
        self.app.processEvents()
        self.assertTrue(self.w.options.isVisible())
        self.w.options.hide()
        with patch.object(self.w, "action") as action:
            self.w.example.trigger()
            action.assert_called_once_with("demo", True)
        self.w.tips.trigger()
        self.assertTrue(self.w.notice.isVisible())
        self.assertIn(d.KEYS[0], self.w.notice.toPlainText())
        self.w.escape()
        self.assertEqual(self.w.height(), d.BAR_HEIGHT)

    def test_drag_grip_and_recenter(self):
        from PySide6.QtCore import QPoint
        from PySide6.QtTest import QTest

        self.w.session = None
        self.w.present()
        self.app.processEvents()
        grip = self.w.grip
        origin = self.w.pos()
        center = grip.rect().center()
        QTest.mousePress(grip, d.Qt.MouseButton.LeftButton, pos=center)
        QTest.mouseMove(grip, center + QPoint(-34, -47))
        QTest.mouseRelease(grip, d.Qt.MouseButton.LeftButton, pos=center)
        self.assertNotEqual(self.w.pos(), origin)
        QTest.mouseDClick(grip, d.Qt.MouseButton.LeftButton, pos=center)
        self.assertEqual(self.w.pos(), origin)

    def test_levels_follow_capture_and_stop(self):
        self.w.internal = True
        self.w.controls(True)
        self.w.onupdate("zh", "", "", 0)
        self.w.session.cap.buffer.extend(b"\\x00\\x40" * 1440)
        self.w.levels.sample()
        self.assertTrue(self.w.levels.tick.isActive())
        self.assertGreater(self.w.levels.peaks[-1], 0.5)
        self.w.onupdate("polishing", "原文", "原文", 1)
        self.assertIsNone(self.w.levels.source)
        self.assertFalse(self.w.levels.tick.isActive())
        self.assertEqual(self.w.zh.text(), "Skip")

    def test_insertion_keeps_bar_collapsed(self):
        self.w.present()
        self.w.onupdate("zh", "文稿", "文稿", 4)
        self.assertFalse(self.w.panel.isVisible())
        self.assertTrue(self.w.float.isVisible())
        self.w.done("zh", "文稿", "文稿。")
        self.assertEqual(self.w.height(), d.BAR_HEIGHT)
        self.assertTrue(self.w.last_action.isEnabled())
        self.w.fold.click()
        self.assertEqual(self.w.box.toPlainText(), "文稿。")
        self.assertTrue(self.w.box.isVisible())
        self.assertFalse(self.w.float.isVisible())

    def start_from_bar(self, key="zh"):
        self.w.session = None
        with (
            patch.object(d, "missing", return_value=[]),
            patch.object(d.threading, "Thread"),
        ):
            getattr(self.w, key).click()

    def test_bar_keeps_destination_and_commits_once(self):
        self.assertTrue(self.w.windowFlags() & d.Qt.WindowType.WindowDoesNotAcceptFocus)
        self.assertTrue(
            self.w.testAttribute(d.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        )
        self.assertTrue(self.w.automatic.isChecked())
        self.start_from_bar()
        self.assertFalse(self.w.internal)
        self.w.onupdate("zh", "原文", "原文", 3)
        self.platform.draft.assert_called_with(b"idold", "原文")
        self.w.zh.click()
        self.w.done("zh", "原文", "修改后")
        self.w.done("zh", "原文", "修改后")
        self.platform.commit.assert_called_once_with(b"idold", "修改后")
        self.assertTrue(self.w.panel.isHidden())

    def test_private_field_blocks_both_buttons(self):
        self.platform.focus.return_value = "private"
        for key in ("zh", "en"):
            self.start_from_bar(key)
            self.assertIsNone(self.w.session)
            self.assertIn("Protected", self.w.float.body.text())
        self.platform.commit.assert_not_called()

    def test_no_field_then_insert_edits_into_selected_field(self):
        self.platform.focus.return_value = None
        self.start_from_bar("en")
        self.assertTrue(self.w.internal)
        self.w.done("en", "原话", "First draft")
        self.platform.commit.assert_not_called()
        self.w.box.setPlainText("Edited output")
        self.platform.focus.return_value = b"idnew"
        self.w.insert.click()
        self.platform.commit.assert_called_once_with(b"idnew", "Edited output")
        self.assertTrue(self.w.panel.isHidden())
        self.assertEqual(self.w.box.toPlainText(), "Edited output")

    def test_auto_insert_opt_out_and_explicit_original(self):
        self.w.automatic.trigger()
        self.w.settings.setValue.assert_called_once_with("autoInsert", False)
        self.start_from_bar("en")
        self.w.onupdate("en", "早上好", "Morning", 2)
        self.w.done("en", "早上好", "Good morning")
        self.platform.draft.assert_not_called()
        self.platform.commit.assert_not_called()
        self.w.swap.click()
        self.w.insert.click()
        self.platform.commit.assert_called_once_with(b"idold", "早上好")

    def test_auto_insert_rejects_a_new_field_until_explicit_retry(self):
        self.start_from_bar("en")
        self.platform.draft.return_value = b"changed"
        self.w.onupdate("en", "早上好", "Morning", 2)
        self.platform.focus.return_value = b"idother"
        self.w.done("en", "早上好", "Good morning")
        self.platform.focus.assert_called_once()
        self.platform.commit.assert_not_called()
        self.w.action("insert")
        self.platform.commit.assert_called_once_with(b"idother", "Good morning")

    def test_insert_guard_and_recovery(self):
        self.w.internal = True
        self.w.done("zh", "草稿", "草稿。")
        for field in (None, "private"):
            self.platform.focus.return_value = field
            self.w.insert.click()
            self.assertFalse(self.w.panel.isHidden())
            self.assertEqual(self.w.box.toPlainText(), "草稿。")
        self.platform.commit.assert_not_called()
        self.platform.focus.return_value = b"idother"
        self.platform.commit.return_value = False
        self.w.insert.click()
        self.assertEqual(self.w.status.text(), "Not inserted")
        self.assertTrue(self.w.insert.isVisible())
        self.assertEqual(self.w.box.toPlainText(), "草稿。")
        self.platform.commit.assert_called_once_with(b"idother", "草稿。")

    def test_no_insertion_of_drafts_cleared_text_or_control_keys(self):
        self.w.onupdate("zh", "草稿", "草稿", 2)
        self.w.action("insert")
        self.w.internal = True
        self.w.done("zh", "草稿", "草稿。")
        self.platform.focus.return_value = b"idnew"
        for text in ("", "  ", "one\ntwo", "one\ttwo", "one\x1btwo", "one\u2028two"):
            self.w.box.setPlainText(text)
            self.w.insert.click()
        self.w.forget()
        self.w.action("insert")
        self.platform.commit.assert_not_called()

    def test_text_demo_never_auto_inserts(self):
        self.w.session = None
        with (
            patch.object(d, "missing", return_value=[]),
            patch.object(d.threading, "Thread"),
        ):
            self.w.example.trigger()
        self.w.done("en", d.DEMO_TEXT, "There is a blue notebook on the windowsill.")
        self.platform.focus.assert_not_called()
        self.platform.commit.assert_not_called()
        self.assertTrue(self.w.insert.isVisible())

    def test_editing_cannot_insert_into_own_result(self):
        self.w.internal = True
        self.w.done("en", "原文", "Result")
        self.w.edit_result()
        self.assertTrue(self.w.editing)
        self.w.insert.click()
        self.platform.commit.assert_not_called()
        self.w.fold.click()
        self.assertFalse(self.w.editing)
        self.assertTrue(self.w.windowFlags() & d.Qt.WindowType.WindowDoesNotAcceptFocus)

    def test_icons_only_keeps_button_positions_and_tooltips(self):
        self.w.session = None
        self.w.present()
        self.w.icons.trigger()
        self.app.processEvents()
        self.w.settings.setValue.assert_called_once_with("iconsOnly", True)
        self.assertLessEqual(self.w.width(), 132)
        self.assertEqual(self.w.zh.text(), "")
        self.assertIn("Dictate", self.w.zh.accessibleName())
        self.assertIn("Translate", self.w.en.toolTip())

        def pos():
            return self.w.zh.mapToGlobal(self.w.zh.rect().center())

        start = pos()
        self.w.session = Session(False)
        self.w.internal = True
        self.w.controls(True)
        self.w.onupdate("zh", "测试", "测试", 2)
        self.app.processEvents()
        self.assertEqual(pos(), start)
        self.assertFalse(self.w.icons.isEnabled())
        self.assertFalse(self.w.zh.text())
        self.w.done("zh", "测试", "测试")
        self.w.fold.click()
        self.app.processEvents()
        self.assertEqual(pos(), start)
        self.assertLessEqual(self.w.width(), 132)
        self.w.icons.trigger()
        self.assertEqual(self.w.zh.text(), "Dictate")

    def test_english_labels_and_text_fit(self):
        from PySide6.QtWidgets import QPushButton

        self.w.present()

        def verify():
            self.app.processEvents()
            words = [
                self.w.windowTitle(),
                self.w.box.placeholderText(),
                self.w.hint,
                self.w.status.text(),
                self.w.float.title.text(),
                self.w.grip.toolTip(),
                self.w.tray.toolTip(),
                self.w.notice.toPlainText(),
            ]
            for menu in (self.w.options, self.w.tray.contextMenu()):
                words.extend(a.text() for a in menu.actions())
            for b in self.w.findChildren(QPushButton):
                words.extend((b.toolTip(), b.text(), b.accessibleName()))
                if b.isVisible() and b.text():
                    need = b.fontMetrics().horizontalAdvance(b.text())
                    if not b.icon().isNull():
                        need += b.iconSize().width() + 4
                    self.assertLessEqual(need, b.width() - 2, b.text())
            if self.w.status.isVisible():
                status = self.w.status
                self.assertLessEqual(
                    status.fontMetrics().horizontalAdvance(status.text()),
                    status.width(),
                    status.text(),
                )
            self.assertNotRegex(" ".join(words), "[一-鿿]")

        verify()
        self.w.internal = True
        for stage in ("zh", "polishing", "en", "translating"):
            self.w.controls(True)
            self.w.onupdate(stage, "示例", "Example", 3)
            verify()
        self.w.done("en", "示例", "Example")
        verify()
        self.w.swap.click()
        self.assertEqual(self.w.box.toPlainText(), "示例")
        verify()
        self.w.show_help()
        verify()

    def test_local_wav_never_commits_or_looks_up_focus(self):
        self.w.session = None
        with (
            patch.object(d, "missing", return_value=[]),
            patch.object(d.threading, "Thread"),
            patch.object(
                d.QFileDialog, "getOpenFileName", return_value=("chosen.wav", "")
            ),
        ):
            self.w.file_test.trigger()
        self.assertEqual(self.w.session.cap.example.name, "chosen.wav")
        self.assertTrue(self.w.internal)
        self.w.done("zh", "本地", "本地。")
        self.platform.focus.assert_not_called()
        self.platform.commit.assert_not_called()
        self.assertEqual(self.w.box.toPlainText(), "本地。")

    def test_cancel_file_chooser_no_audio_or_loss(self):
        self.w.internal = True
        self.w.done("zh", "保留", "保留")
        with (
            patch.object(d.QFileDialog, "getOpenFileName", return_value=("", "")),
            patch.object(d, "Session") as capture,
        ):
            self.w.file_test.trigger()
            capture.assert_not_called()
        self.assertEqual(self.w.box.toPlainText(), "保留")
        self.assertFalse(self.w.choosing)

    def test_text_demo_no_asr_or_mic(self):
        self.w.session = None
        with (
            patch.object(d, "missing", return_value=[]) as files,
            patch.object(d.threading, "Thread"),
            patch.object(d, "Session") as record,
        ):
            self.w.example.trigger()
            self.assertIsInstance(self.w.session, d.TextDemo)
            self.assertTrue(files.call_args.kwargs["text_only"])
            record.assert_not_called()
        self.w.action("cancel")
        self.w.done("en", "示例", "Example")
        self.platform.commit.assert_not_called()

    def test_engine_switch_only_while_idle(self):
        self.w.session = None
        with patch.object(d, "valid", return_value=True):
            self.w.refresh_engines()
            self.w.engine_group.actions()[1].trigger()
        self.assertEqual(self.w.backend, "sensevoice")
        self.start_from_bar()
        self.assertEqual(self.w.session.backend, "sensevoice")
        self.assertFalse(self.w.engines.isEnabled())
        self.assertFalse(self.w.file_test.isEnabled())

    def test_legal_notice_does_not_clear_result(self):
        self.w.internal = True
        self.w.done("zh", "文本", "文本")
        self.w.info.trigger()
        self.assertIn("PRIVACY.md", self.w.notice.toPlainText())
        self.w.show_result()
        self.assertEqual(self.w.box.toPlainText(), "文本")
