"""Cases missed in 1.0.0. No hardware, shell bindings, or accounts needed."""

import io
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tingdesk import assets, language, speech
from tingdesk.speech import Session


class Audio(unittest.TestCase):
    def test_cancel_before_start(self):
        s = Session(False)
        s.action("cancel")
        with (
            patch.object(s.cap.thread, "start") as start,
            patch.object(s.cap.thread, "join"),
            patch.object(speech, "Recognizer") as rec,
        ):
            self.assertEqual(s.run(lambda *a: None)[0], "cancel")
            start.assert_not_called()
            rec.assert_not_called()

    def test_unexpected_end_is_not_a_commit(self):
        for rc in (0, 7):
            s = Session(False)
            process = Mock()
            process.stdout = io.BytesIO(bytes(32000))
            process.poll.return_value = rc
            process.wait.return_value = rc
            with (
                patch.object(speech.sys, "platform", "linux"),
                patch.object(speech.shutil, "which", return_value="parecord"),
                patch.object(speech.subprocess, "Popen") as start,
                patch.object(speech, "Recognizer") as rec,
                patch.object(speech, "polish", return_value="半句"),
            ):
                start.return_value.__enter__.return_value = process
                rec.return_value.partial.return_value = "半句"
                with self.assertRaises(RuntimeError):
                    s.run(lambda *a: None)
                self.assertFalse(s.cap.thread.is_alive())

    def test_silence(self):
        r = speech.Recognizer.__new__(speech.Recognizer)
        import numpy as np

        self.assertEqual(r.decode(np.zeros(32000, dtype="float32")), "")

    def test_60_second_segment_boundaries(self):
        r = speech.Recognizer.__new__(speech.Recognizer)
        r.offset = 0
        r.prefix = ""
        r.decode = lambda samples: "x" * len(samples)
        data = bytes(60 * 32000)
        for end in range(8000, len(data) // 2 + 1, 8000):
            self.assertEqual(len(r.partial(data, end)), end)

    def test_stalled_audio_stops(self):
        s = Session(False)
        p = Mock()
        p.poll.return_value = None
        import subprocess

        p.wait.side_effect = [subprocess.TimeoutExpired("parecord", 0.1), -9]
        s.cap.proc = p
        with (
            patch.object(s.cap.thread, "join"),
            patch.object(s.cap.thread, "is_alive", return_value=True),
        ):
            s.cap.close()
        p.kill.assert_called_once()
        self.assertTrue(s.cap.failure)


class Semantics(unittest.TestCase):
    def test_protect_chinese(self):
        for orig, bad in [
            ("气温是-20度。", "气温是20度。"),
            ("零下5度。", "5度。"),
            ("下降了−20%。", "下降了20%。"),
            ("温度为负三度。", "温度为三度。"),
            ("总价是120元。", "总价是120美元。"),
            ("增长率为50%。", "增长率为50。"),
            ("请勿回复客户。", "请回复客户。"),
            ("项目暂缓发布。", "项目发布。"),
            ("单价是3万元。", "单价是3元。"),
        ]:
            with self.subTest(src=orig):
                self.assertFalse(language.safe(orig, bad))

    def test_translate_guard(self):
        for src, dst in [
            ("下午5点开会。", "Meet at 16:00."),
            ("明天下午三点开会。", "Meeting tomorrow at 4 PM."),
            ("今天零下五度。", "It is five degrees today."),
            ("不需要发送。", "Please send it."),
            ("请勿迟到。", "Please arrive late."),
            ("下午5点开会。", "Meet at 5am."),
            ("上午9点开会。", "Meet at 9PM."),
            ("下午5点开会。", "Meet at 05:00."),
            ("下午5点开会。", "Meet at 5 in the morning."),
            ("零下5度。", "5 degrees."),
            ("请发送12份文件。", "Please send 999 documents."),
            ("请不要发给客户。", "Please send it to the customer."),
            ("明天上午3点开会。", "Meet at 3 PM tomorrow."),
            ("请回复客户。", "Do not reply to the client."),
            ("总价是120元。", "The total is $120."),
        ]:
            with (
                self.subTest(src=src),
                patch.object(language, "infer", return_value=dst),
            ):
                self.assertFalse(language.translate(src, lambda: False))

    def test_valid_translation(self):
        for src, dst in [
            ("开放时间早上9点至下午5点。", "Open from 09:00 to 17:00."),
            ("明天下午5点半开会。", "Meet at 5:30 PM tomorrow."),
            ("下午5点开会。", "Meet at 5pm."),
            (
                "明天下午3点开会，请勿迟到。",
                "Meeting is scheduled for 3 PM tomorrow. Please be on time.",
            ),
            ("我下午3点开会。", "I am meeting at 15:00."),
            ("下午三点半出门。", "Leave at 3:30 PM."),
            ("今天零下五度。", "It is minus five degrees today."),
            ("气温是零下5度。", "The temperature is minus five degrees."),
            ("画展时间上午9点至下午5点。", "The art exhibition runs from 9:00 AM to 5:00 PM."),
            ("请不要发给客户。", "Please don't send it to the client."),
            ("明天下午3点开会。", "Meet at 3 PM tomorrow."),
            ("请准备1,000份。", "Prepare 1000 copies."),
            ("请写3份。", "Please write three copies."),
        ]:
            with (
                self.subTest(src=src),
                patch.object(language, "infer", return_value=dst),
            ):
                self.assertEqual(language.translate(src, lambda: False), dst)

    def test_incomplete_translation_is_not_retried(self):
        with patch.object(language, "translate", return_value="") as infer:
            live = language.LiveEnglish(threading.Event())
            try:
                live.update("明天早上开会")
                self.assertEqual(live.finish("明天早上开会"), "")
                self.assertEqual(infer.call_count, 1)
            finally:
                live.close()

    def test_stop_when_polish_skipped(self):
        s = Session(False)

        def skip_after_output(*_):
            s.skip.set()
            return "润色稿"

        def fake():
            s.cap.buffer.extend(bytes(32000))
            s.stop.set()

        s.cap.thread = threading.Thread(target=fake)
        with (
            patch.object(speech, "polish", side_effect=skip_after_output),
            patch.object(speech, "Recognizer") as r,
        ):
            r.return_value.partial.return_value = "听写原文"
            self.assertEqual(s.run(lambda *args: None)[2], "听写原文")

    def test_stale_number_draft(self):
        live = language.LiveEnglish(threading.Event())
        try:
            with patch.object(
                language, "translate", return_value="Meet at 3 PM tomorrow."
            ):
                live.update("明天下午3点开会")
                live.job.result()
                self.assertEqual(live.update("明天下午4点开会"), "")
        finally:
            live.close()

    def test_stale_sign_draft(self):
        live = language.LiveEnglish(threading.Event())
        try:
            with patch.object(language, "translate", return_value="It is 20 degrees"):
                live.update("现在气温是20度")
                live.job.result()
                self.assertEqual(live.update("现在气温是-20度"), "")
        finally:
            live.close()


class Storage(unittest.TestCase):
    def test_noexec_helper(self):
        if os.name == "nt":
            self.skipTest("POSIX only")
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(assets, "valid", return_value=True),
        ):
            p = Path(d) / assets.EXE
            p.write_bytes(b"not executable")
            with patch.object(assets, "ENGINE", p):
                self.assertIn(assets.EXE, assets.missing())


if __name__ == "__main__":
    unittest.main()
