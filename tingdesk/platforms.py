import ctypes
import os
import socket
import sys
import tempfile

from .assets import ENGINE

LINUX = sys.platform.startswith("linux")
MAC = sys.platform == "darwin"
MOD = "Win" if LINUX else ("⌃⌥" if MAC else "Ctrl + Alt")
KEYS = [MOD + " + " + s for s in ("H", "J", "Shift + H", "Shift + J")]


def insertable(text):
    """Do not send control keys, including Enter or Tab, from edited text."""
    return bool(text.strip()) and all(
        ord(c) >= 32 and not 127 <= ord(c) <= 159 and c not in "\u2028\u2029"
        for c in text
    )


def bridge(data):
    try:
        runtime = os.environ["XDG_RUNTIME_DIR"]
        with (
            tempfile.TemporaryDirectory(dir=runtime) as d,
            socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s,
        ):
            s.settimeout(0.35)
            s.bind(d + "/client")
            s.connect(runtime + "/local-voice-fcitx.sock")
            s.send(data)
            return s.recv(96)
    except (KeyError, OSError):
        return b"none"


class Desktop:
    def __init__(self, trigger):
        self.failed = 0
        self.mac = None
        if MAC:
            self.mac = ctypes.CDLL(str(ENGINE.with_name("ting-macos.dylib")))
            self.cb = ctypes.CFUNCTYPE(None, ctypes.c_int)(trigger)
            self.mac.td_insert.argtypes = [ctypes.c_char_p]
            self.failed = self.mac.td_start(self.cb)
        elif not LINUX:
            from . import windows

            self.win = windows
            self.keys = windows.Hotkeys(trigger)
            self.failed = self.keys.failed

    def close(self):
        if self.mac:
            self.mac.td_stop()
        if hasattr(self, "keys"):
            self.keys.close()

    def focus(self):
        if LINUX:
            token = bridge(b"focus")
            if token == b"private":
                return "private"
            return token if token.startswith(b"id") else None
        if MAC:
            return {-1: "private", 0: None, 1: True}[self.mac.td_capture()]
        return self.win.focused()

    def draft(self, target, text):
        if LINUX and isinstance(target, bytes):
            return bridge(b"pv" + target[2:] + text.encode())

    def commit(self, target, text):
        if not target or target == "private" or not insertable(text):
            return False
        if LINUX:
            packet = target + text.encode()
            return len(packet) < 8192 and bridge(packet) == b"ok"
        if MAC:
            return self.mac.td_insert(text.encode("utf8")) == 1
        return self.win.insert(target, text)
