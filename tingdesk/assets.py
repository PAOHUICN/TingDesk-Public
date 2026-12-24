"""Sidecar models are the same on all platforms. Never download during dictation."""

import hashlib
import os
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
ROOT = (
    Path(sys.executable).resolve().parent
    if FROZEN
    else Path(__file__).resolve().parents[1]
)
if sys.platform == "darwin" and ROOT.name == "MacOS" and ROOT.parent.name == "Contents":
    ROOT = ROOT.parents[2]
EXE = "ting-llm.exe" if os.name == "nt" else "ting-llm"
ENGINE = Path(sys._MEIPASS) / EXE if FROZEN else ROOT / "build/native/bin" / EXE
DATA = Path(os.getenv("TINGDESK_MODELS") or ROOT / "models").expanduser().resolve()
if (
    not os.getenv("TINGDESK_MODELS")
    and FROZEN
    and not DATA.exists()
    and (ROOT.parent / "models/q.gguf").exists()
):
    DATA = ROOT.parent / "models"
SENSE = "csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/resolve/2365baeacb507f821a0c8120fcee3d484dba7a07/"
WHISPER = "csukuangfj/sherpa-onnx-whisper-base/resolve/bb53ee204431c90d314c1cc08d28d23e5b7927cc/"
SPEECH = {
    "whisper": ("base-encoder.int8.onnx", "base-decoder.int8.onnx", "base-tokens.txt"),
    "sensevoice": ("model.int8.onnx", "tokens.txt"),
}
FILES = {
    "base-encoder.int8.onnx": (
        WHISPER + "base-encoder.int8.onnx",
        29120534,
        "0b8fb1304b6109976038efff5ace81720e00386f3ff6b54ee8c75291ca0a1e11",
    ),
    "base-decoder.int8.onnx": (
        WHISPER + "base-decoder.int8.onnx",
        130672026,
        "9759d217388a01b3a4c7c15533201067b48ae819c4daafc8624e64b9409dc02d",
    ),
    "base-tokens.txt": (
        WHISPER + "base-tokens.txt",
        816730,
        "b34b360dbb493e781e479794586d661700670d65564001f23024971d1f2fa126",
    ),
    "model.int8.onnx": (
        SENSE + "model.int8.onnx",
        239233841,
        "c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51",
    ),
    "tokens.txt": (
        SENSE + "tokens.txt",
        315894,
        "f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc",
    ),
    "q.gguf": (
        "Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf",
        1117320736,
        "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
    ),
}


def default_asr():
    name = os.getenv("TINGDESK_ASR")
    if name is None:
        choice = ROOT / "speech-engine.txt"
        name = (
            choice.read_text(encoding="utf8").strip()
            if FROZEN and choice.is_file()
            else "whisper"
        )
    if name not in SPEECH:
        raise ValueError("Choose whisper or sensevoice for TINGDESK_ASR.")
    return name


def required(backend=None):
    if backend is None:
        backend = default_asr()
    return (*SPEECH[backend], "q.gguf")


def valid(path, full=True):
    _, size, digest = FILES[path.name]
    if not path.is_file() or path.stat().st_size != size:
        return False
    if not full:
        return True
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == digest


def verify_once(*names):
    """Check large weights off the GUI thread before first use and when changed."""
    for name in names:
        p = DATA / name
        stat = p.stat()
        key = (p, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino)
        if key not in _verified:
            if not valid(p):
                raise RuntimeError("Model verification failed. Reinstall " + name)
            _verified.add(key)


_verified = set()


def missing(full=False, *, backend=None, text_only=False):
    selected = ("q.gguf",) if text_only else required(backend)
    names = [n for n in selected if not valid(DATA / n, full)]
    if not ENGINE.is_file() or not os.access(ENGINE, os.X_OK):
        names.append(EXE)
    return names


def fetch(*, directory=None, names=None, check_only=False, endpoint=None):
    """Shared by the desktop --fetch command, build system and standalone CLI."""
    from .download import ensure

    ensure(
        Path(directory) if directory is not None else DATA,
        list(required() if names is None else names),
        check_only,
        endpoint,
    )
