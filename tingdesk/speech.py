"""CPU speech recognition. Audio is held in memory for the current utterance only."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import wave

from .assets import DATA, SPEECH, default_asr, verify_once
from .language import LiveEnglish, polish, translate

RATE = 16000
LIMIT = 60


class Capture:
    def __init__(self, stop, example=None):
        self.stop = stop
        self.example = example
        self.buffer = bytearray()
        self.failure = None
        self.proc = None
        self.thread = threading.Thread(target=self.run, daemon=True)

    def run(self):
        try:
            if self.stop.is_set():
                return
            if self.example:
                with wave.open(str(self.example)) as f:
                    if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (
                        16000,
                        1,
                        2,
                    ):
                        raise ValueError("Use a 16 kHz mono PCM16 WAV sample.")
                    if not 0 < f.getnframes() <= LIMIT * RATE:
                        raise ValueError("Choose a nonempty WAV up to 60 seconds.")
                    while not self.stop.is_set() and (chunk := f.readframes(1600)):
                        self.buffer.extend(chunk)
                        self.stop.wait(0.1)
                    if (
                        not self.stop.is_set()
                        and len(self.buffer) != f.getnframes() * 2
                    ):
                        raise ValueError("Truncated WAV file.")
            elif sys.platform.startswith("linux") and shutil.which("parecord"):
                env = os.environ.copy()
                if "LD_LIBRARY_PATH_ORIG" in env:
                    env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
                elif getattr(sys, "frozen", False):
                    env.pop("LD_LIBRARY_PATH", None)
                with subprocess.Popen(
                    [
                        "parecord",
                        "--raw",
                        "--rate=16000",
                        "--format=s16le",
                        "--channels=1",
                        "--latency-msec=60",
                        "--client-name=TingDesk",
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    env=env,
                ) as p:
                    self.proc = p
                    try:
                        while (
                            not self.stop.is_set()
                            and len(self.buffer) < LIMIT * RATE * 2
                        ):
                            part = p.stdout.read(3200)
                            if not part:
                                if not self.stop.is_set():
                                    self.failure = (
                                        "Audio interrupted. No text inserted."
                                    )
                                break
                            self.buffer.extend(part)
                    finally:
                        self._stop_process(p)
                        self.proc = None
            else:
                import numpy as np
                import sounddevice as sd

                sr = int(sd.query_devices(kind="input")["default_samplerate"])
                n = round(sr / 10)
                x = np.arange(1600) * sr / RATE
                xp = np.arange(n)

                def callback(audio, frames, timing, status):
                    if self.stop.is_set():
                        raise sd.CallbackStop
                    if status.input_overflow or frames != n:
                        self.failure = "Audio dropped. Check your device and try again."
                        self.stop.set()
                        raise sd.CallbackAbort
                    self.buffer.extend(
                        np.interp(x, xp, audio[:, 0]).astype("<i2").tobytes()
                    )
                    if len(self.buffer) >= LIMIT * RATE * 2:
                        self.stop.set()
                        raise sd.CallbackStop

                if self.stop.is_set():
                    return
                with sd.InputStream(
                    samplerate=sr,
                    channels=1,
                    dtype="int16",
                    blocksize=n,
                    callback=callback,
                ) as mic:
                    while not self.stop.wait(0.1):
                        if not mic.active:
                            self.failure = "Audio interrupted. No text inserted."
                            break
        except Exception as exc:
            self.failure = str(exc)[:150]
        finally:
            self.stop.set()

    def _stop_process(self, p):
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=0.45)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(timeout=0.6)

    def close(self):
        self.stop.set()
        p = self.proc
        if p is not None:
            self._stop_process(p)
        self.thread.join(1.2)
        if self.thread.is_alive():
            self.failure = "The microphone did not stop in time."


def open_backend(backend):
    """Only load the explicitly selected, hash-verified local backend."""
    verify_once(*SPEECH[backend])
    import sherpa_onnx

    files = [str(DATA / n) for n in SPEECH[backend]]
    if backend == "whisper":
        return sherpa_onnx.OfflineRecognizer.from_whisper(
            *files, language="zh", task="transcribe", num_threads=4
        )
    if backend == "sensevoice":
        return sherpa_onnx.OfflineRecognizer.from_sense_voice(
            *files, num_threads=4, use_itn=True
        )
    raise ValueError("Unknown speech engine")


class Recognizer:
    def __init__(self, backend=None):
        self.rec = open_backend(backend or default_asr())
        self.prefix = ""
        self.offset = 0

    def decode(self, x):
        import numpy as np

        if len(x) < 4800 or np.max(np.abs(x)) < 0.003:
            return ""
        # Isolated device clicks can give SenseVoice a spurious word.
        frames = x[: len(x) // 320 * 320].reshape(-1, 320)
        voiced = (frames * frames).mean(axis=1) > 0.001**2
        active = np.flatnonzero(
            np.convolve(voiced.astype("int8"), np.ones(5, dtype="int8"), "same") >= 3
        )
        if not len(active):
            return ""
        # Keep short pauses intact. Very long silent edges change recognition.
        start = max(0, (int(active[0]) - 35) * 320)
        end = min(len(x), (int(active[-1]) + 26) * 320)
        x = x[start:end]
        stream = self.rec.create_stream()
        stream.accept_waveform(RATE, x)
        self.rec.decode_stream(stream)
        s = " ".join(stream.result.text.split())
        return s if any(c.isalnum() for c in s) else ""

    def partial(self, data, n):
        import numpy as np

        part = (
            np.frombuffer(bytes(data[self.offset * 2 : n * 2]), dtype="<i2").astype(
                "float32"
            )
            / 32768
        )
        while len(part) >= RATE * 12:
            # Prefer a real pause, even one just outside the usual 7-11s range.
            blocks = part[: 115 * 1600].reshape(-1, 1600)
            energy = (blocks * blocks).mean(axis=1)
            quiet = energy < 0.001**2
            edges = np.flatnonzero(np.diff(np.r_[False, quiet, False])).reshape(-1, 2)
            cut = 0
            for left, right in reversed(edges):
                left = max(20, int(left))
                if right - left >= 5:
                    cut = (left + int(right)) * 800
                    break
            if not cut:
                cut = RATE * 7 + int(np.argmin(energy[70:110])) * 1600 + 800
            self.prefix += self.decode(part[:cut])
            part = part[cut:]
            self.offset += cut
        return self.prefix + self.decode(part)


DEMO_TEXT = "窗台上有一本蓝色的笔记本。"


class TextDemo:
    """Translate a fixed sentence. No recording, file selection or ASR."""

    english = True
    cap = None

    def __init__(self):
        self.cancel = threading.Event()

    def action(self, key):
        if key == "cancel":
            self.cancel.set()

    def run(self, update):
        if self.cancel.is_set():
            return ("cancel", "", "")
        text = translate(DEMO_TEXT, self.cancel.is_set)
        return ("en" if text else "failed", DEMO_TEXT, text or DEMO_TEXT)


class Session:
    def __init__(self, english, example=None, *, backend=None):
        self.backend = backend
        self.english = english
        self.stop = threading.Event()
        self.cancel = threading.Event()
        self.skip = threading.Event()
        self.cap = Capture(self.stop, example)

    def action(self, key):
        if key == "cancel":
            self.cancel.set()
        elif not self.stop.is_set() and key == "en":
            self.english = True
        elif self.stop.is_set() and key == "zh" and not self.english:
            self.skip.set()
        self.stop.set()

    def run(self, update):
        if self.cancel.is_set():
            return ("cancel", "", "")
        translator = LiveEnglish(self.cancel)
        result = ""
        draft = ""
        last = 0
        timer = threading.Timer(LIMIT, self.stop.set)
        timer.daemon = True
        timer.start()
        self.cap.thread.start()
        try:
            try:
                r = Recognizer(self.backend)
                while not self.cancel.is_set():
                    final = self.stop.is_set()
                    if final:
                        self.cap.close()
                    n = len(self.cap.buffer) // 2
                    if n - last < 8000 and not final:
                        self.stop.wait(0.065)
                        continue
                    if self.cap.failure:
                        break
                    if n != last:
                        result = r.partial(self.cap.buffer, n)
                        last = n
                    if final:
                        break
                    is_english = self.english
                    draft = translator.update(result) if is_english else result
                    if not self.stop.is_set():
                        update("en" if is_english else "zh", result, draft, n // RATE)
                    self.stop.wait(0.12)
            finally:
                timer.cancel()
                self.cap.close()
            if self.cancel.is_set():
                return ("cancel", "", "")
            if self.cap.example and (self.cap.failure or not last):
                raise RuntimeError(self.cap.failure or "No audio in WAV file.")
            if self.cap.failure or not last:
                raise RuntimeError(
                    "Check microphone access and your default input device. "
                    + (self.cap.failure or "")
                )
            if not result and self.cap.example:
                raise RuntimeError("No speech detected in this WAV.")
            if not result:
                raise RuntimeError(
                    "No speech detected. Move closer to the microphone and try again."
                )
            update(
                "translating" if self.english else "polishing",
                result,
                (translator.draft if translator.draft_src == result else "")
                if self.english
                else result,
                last // RATE,
            )
            if self.english:
                answer = translator.finish(result)
            else:
                answer = polish(
                    result, lambda: self.cancel.is_set() or self.skip.is_set()
                )
            if self.cancel.is_set():
                return ("cancel", "", "")
            if not self.english and self.skip.is_set():
                answer = result
            if not answer:
                return ("failed", result, result)
            return ("en" if self.english else "zh", result, answer)
        finally:
            translator.close()
            self.cap.buffer.clear()
