"""Offline release and privacy checks. No microphone or audio fixture."""

import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tingdesk import assets, speech


class Review(unittest.TestCase):
    def test_engine_selection_and_pins(self):
        for name in ("whisper", "sensevoice"):
            with self.subTest(name=name):
                sherpa = Mock()
                with (
                    patch.dict(sys.modules, {"sherpa_onnx": sherpa}),
                    patch.object(speech, "verify_once") as verify,
                ):
                    speech.open_backend(name)
                verify.assert_called_once_with(*assets.SPEECH[name])
                rec = sherpa.OfflineRecognizer
                if name == "whisper":
                    rec.from_sense_voice.assert_not_called()
                    self.assertEqual(
                        rec.from_whisper.call_args.kwargs["language"], "zh"
                    )
                else:
                    rec.from_whisper.assert_not_called()
                    rec.from_sense_voice.assert_called_once()

    def test_selection_failure_does_not_fall_back(self):
        with patch.object(
            speech, "verify_once", side_effect=RuntimeError("damaged")
        ) as verify:
            with self.assertRaises(RuntimeError):
                speech.open_backend("whisper")
        verify.assert_called_once_with(*assets.SPEECH["whisper"])

    def test_defaults_and_frozen_selection(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(assets, "ROOT", Path(d)),
            patch.object(assets, "FROZEN", True),
            patch.dict(os.environ),
        ):
            os.environ.pop("TINGDESK_ASR", None)
            self.assertEqual(assets.default_asr(), "whisper")
            (Path(d) / "speech-engine.txt").write_text("sensevoice\n")
            self.assertEqual(assets.default_asr(), "sensevoice")
            os.environ["TINGDESK_ASR"] = "whisper"
            self.assertEqual(assets.default_asr(), "whisper")

    def test_invalid_or_overlong_wav_never_opens_mic(self):
        for length in (0, speech.LIMIT * speech.RATE + 1):
            src = Mock()
            src.getframerate.return_value = speech.RATE
            src.getnchannels.return_value = 1
            src.getsampwidth.return_value = 2
            src.getnframes.return_value = length
            cap = speech.Capture(threading.Event(), Path("test-local.wav"))
            with (
                patch.object(speech.wave, "open") as opened,
                patch.object(speech.subprocess, "Popen") as proc,
            ):
                opened.return_value.__enter__.return_value = src
                cap.run()
                proc.assert_not_called()
            self.assertTrue(cap.stop.is_set())
            self.assertIn("60 seconds", cap.failure)
            src.readframes.assert_not_called()

    def test_demo_translates_only_fixed_text(self):
        demo = speech.TextDemo()
        with (
            patch.object(speech, "translate", return_value="OK") as translate,
            patch.object(speech, "Recognizer") as recognizer,
        ):
            self.assertEqual(demo.run(Mock()), ("en", speech.DEMO_TEXT, "OK"))
            self.assertEqual(translate.call_args.args[0], speech.DEMO_TEXT)
            recognizer.assert_not_called()
            demo.action("cancel")
            self.assertEqual(demo.run(Mock())[0], "cancel")
            self.assertEqual(translate.call_count, 1)


class Publication(unittest.TestCase):
    def test_reject_private_and_binary_files(self):
        from tools.check_source import allowed

        for path in (
            "clip.WAV",
            "saved.bundle",
            "client.key",
            ".env",
            "models/tokens.txt",
            "engine.onnx",
            "backup.zip",
            "lib.so",
        ):
            self.assertFalse(allowed(path, b"example"), path)
        for raw in (
            b"RIFF....WAVE",
            b"GGUF",
            b"-----BEGIN RSA " + b"PRIVATE KEY-----",
            b"ghp_" + b"x" * 36,
        ):
            self.assertFalse(allowed("notes.txt", raw))
        self.assertTrue(allowed("README.md", b"Documentation"))
        self.assertTrue(allowed("licenses/LGPL-2.1", b"License text"))

    def test_offline_source_check_rejects_wrong_bytes(self):
        from tools import lgpl_sources

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(lgpl_sources.urllib.request, "urlopen") as request,
        ):
            name = (
                (lgpl_sources.BASE / "SOURCES.sha256")
                .read_text()
                .splitlines()[0]
                .split()[1]
            )
            (Path(tmp) / name).write_bytes(b"damaged")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                lgpl_sources.prepare(Path(tmp), True)
            request.assert_not_called()

    def test_package_selection_is_exclusive(self):
        for engine in assets.SPEECH:
            other = "whisper" if engine == "sensevoice" else "sensevoice"
            self.assertIn("q.gguf", assets.required(engine))
            self.assertFalse(set(assets.required(engine)) & set(assets.SPEECH[other]))
