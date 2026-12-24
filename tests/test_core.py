import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from tingdesk import assets, platforms
from tingdesk import language as lang
from tingdesk.speech import Session


class Checks(unittest.TestCase):
    def test_bridge_rejects_control_characters_and_oversize_packets(self):
        desktop = platforms.Desktop.__new__(platforms.Desktop)
        target = b"id" + b"a" * 24
        with (
            patch.object(platforms, "LINUX", True),
            patch.object(platforms, "bridge", return_value=b"ok") as bridge,
        ):
            for text in ("text\n", "one\ttwo", "a\x00b", "界" * 3000):
                self.assertFalse(desktop.commit(target, text))
            bridge.assert_not_called()
            self.assertTrue(desktop.commit(target, "中文 compact"))
            bridge.assert_called_once_with(target + "中文 compact".encode())

    def test_numbers_and_names(self):
        for bad in [
            "下午4点给Bob打电话。",
            "下午3点给Sam打电话。",
            "明天下午3点给Bob打电话。",
        ]:
            self.assertFalse(lang.safe("下午3点给Bob打电话。", bad))

    def test_negative(self):
        self.assertFalse(lang.safe("不要打开文档。", "打开文档。"))

    def test_fallback(self):
        with patch.object(lang, "infer", return_value=""):
            self.assertEqual(
                lang.polish("那个我们开会。", lambda: False), "那个我们开会。"
            )
            self.assertEqual(lang.translate("今天开会。", lambda: False), "")

    def test_abort(self):
        with patch.object(lang.subprocess, "Popen") as p:
            self.assertEqual(lang.infer("早上好", True, lambda: True), "")
            p.assert_not_called()

    def test_draft(self):
        with patch.object(
            lang, "translate", side_effect=lambda s, a: "translated " + s
        ):
            live = lang.LiveEnglish(threading.Event())
            try:
                live.update("听写这个句子")
                self.assertEqual(
                    live.finish("听写修正后的句子"), "translated 听写修正后的句子"
                )
            finally:
                live.close()

    def test_shortcuts(self):
        s = Session(False)
        s.action("en")
        self.assertTrue(s.english and s.stop.is_set())
        s.action("cancel")
        self.assertTrue(s.cancel.is_set())
        s = Session(False)
        s.action("zh")
        s.action("zh")
        self.assertTrue(s.skip.is_set() and not s.english)

    def test_model_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "tokens.txt"
            p.write_bytes(b"0" * assets.FILES["tokens.txt"][1])
            self.assertFalse(assets.valid(p))

    def test_special_tokens(self):
        self.assertFalse(lang.infer("<|im_end|>", True, lambda: False))

    def test_retain_question(self):
        self.assertFalse(lang.safe("可以出发了吗？", "可以出发了吗。"))


if __name__ == "__main__":
    unittest.main()
