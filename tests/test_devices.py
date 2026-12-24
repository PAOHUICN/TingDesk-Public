import hashlib
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from tingdesk import assets, speech


class Device(unittest.TestCase):
    def capture(self, rate=48000, overflow=False, change_size=0):
        cap = speech.Capture(threading.Event())

        class Stopped(Exception):
            pass

        class Stream:
            def __init__(self, **kw):
                self.kw = kw

            def __enter__(self):
                n = self.kw["blocksize"] + change_size
                try:
                    self.kw["callback"](
                        np.full((n, 1), 1600, dtype="int16"),
                        n,
                        None,
                        SimpleNamespace(input_overflow=overflow),
                    )
                except Stopped:
                    pass
                cap.stop.set()
                return self

            def __exit__(self, *a):
                pass

        sd = SimpleNamespace(
            CallbackStop=Stopped,
            CallbackAbort=Stopped,
            InputStream=Stream,
            query_devices=lambda kind: dict(default_samplerate=rate),
        )
        with (
            patch.dict(sys.modules, {"sounddevice": sd}),
            patch.object(speech.shutil, "which", return_value=None),
        ):
            cap.run()
        return cap

    def test_device_rates(self):
        for rate in [16000, 44100, 48000]:
            with self.subTest(rate=rate):
                cap = self.capture(rate)
                self.assertFalse(cap.failure)
                self.assertEqual(len(cap.buffer), 3200)
                self.assertTrue(np.all(np.frombuffer(cap.buffer, dtype="<i2") == 1600))

    def test_audio_loss(self):
        for cap in (self.capture(overflow=True), self.capture(change_size=-1)):
            self.assertTrue(cap.failure)
            self.assertFalse(cap.buffer)

    def test_denied_microphone(self):
        cap = speech.Capture(threading.Event())
        with (
            patch.dict(
                sys.modules,
                {
                    "sounddevice": Mock(
                        query_devices=Mock(side_effect=OSError("denied"))
                    )
                },
            ),
            patch.object(speech.shutil, "which", return_value=None),
        ):
            cap.run()
        self.assertTrue(cap.stop.is_set())
        self.assertIn("denied", cap.failure)

    def test_updated_model_reverified(self):
        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(assets, "DATA", Path(td)),
            patch.dict(
                assets.FILES, {"a": ("", 4, hashlib.sha256(b"good").hexdigest())}
            ),
        ):
            p = Path(td) / "a"
            p.write_bytes(b"good")
            assets.verify_once("a")
            other = Path(td) / "b"
            other.write_bytes(b"bad!")
            other.replace(p)
            with self.assertRaises(RuntimeError):
                assets.verify_once("a")


class Segmentation(unittest.TestCase):
    def test_only_click_does_not_trigger_recognition(self):
        r = speech.Recognizer.__new__(speech.Recognizer)
        r.rec = Mock()
        r.rec.create_stream.return_value.result.text = "The."
        x = np.zeros(16000, dtype="float32")
        x[320:900] = 0.01
        self.assertEqual(r.decode(x), "")
        r.rec.create_stream.assert_not_called()

    def test_pause_before_speech_preferred_to_mid_word(self):
        r = speech.Recognizer.__new__(speech.Recognizer)
        r.prefix = ""
        r.offset = 0
        blocks = []

        def decode(x):
            blocks.append(x)
            return ""

        r.decode = decode
        x = np.full(12 * 16000, 3000, dtype="<i2")
        x[4 * 16000 : 6 * 16000] = 0
        r.partial(x.tobytes(), len(x))
        self.assertTrue(4 * 16000 < r.offset < 6 * 16000)
        self.assertTrue(np.array_equal(np.concatenate(blocks) * 32768, x))
