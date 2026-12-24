"""Register only our four shortcuts. Do not read other keyboard events."""

import ctypes as c
import os
import threading
from ctypes import wintypes as w

u = c.WinDLL("user32", use_last_error=True)
k = c.WinDLL("kernel32")


class GUI(c.Structure):
    _fields_ = (
        [("cbSize", w.DWORD), ("flags", w.DWORD)]
        + [(n, w.HWND) for n in ("active", "focus", "capture", "menu", "move", "caret")]
        + [("rect", w.RECT)]
    )


class Keyboard(c.Structure):
    _fields_ = [
        ("vk", w.WORD),
        ("scan", w.WORD),
        ("flags", w.DWORD),
        ("time", w.DWORD),
        ("extra", c.c_size_t),
    ]


class Mouse(c.Structure):
    _fields_ = [
        ("dx", w.LONG),
        ("dy", w.LONG),
        ("data", w.DWORD),
        ("flags", w.DWORD),
        ("time", w.DWORD),
        ("extra", c.c_size_t),
    ]


class Payload(c.Union):
    _fields_ = [("keyboard", Keyboard), ("mouse", Mouse)]


class Input(c.Structure):
    _fields_ = [("type", w.DWORD), ("data", Payload)]


u.GetWindowLongW.argtypes = [w.HWND, c.c_int]
u.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, c.c_int]
u.GetGUIThreadInfo.argtypes = [w.DWORD, c.POINTER(GUI)]
u.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
u.SendInput.argtypes = [w.UINT, c.POINTER(Input), c.c_int]
u.SendInput.restype = w.UINT


def focused():
    gui = GUI()
    gui.cbSize = c.sizeof(gui)
    if not u.GetGUIThreadInfo(0, c.byref(gui)) or not gui.focus:
        return None
    pid = w.DWORD()
    if (
        not u.GetWindowThreadProcessId(gui.focus, c.byref(pid))
        or pid.value == os.getpid()
    ):
        return None
    name = c.create_unicode_buffer(256)
    u.GetClassNameW(gui.focus, name, 256)
    if "edit" in name.value.lower() and u.GetWindowLongW(gui.focus, -16) & 0x20:
        return "private"
    return (gui.active, gui.focus)


def insert(target, text):
    if not isinstance(target, tuple) or target != focused():
        return False
    if any(u.GetAsyncKeyState(key) & 0x8000 for key in (16, 17, 18, 91, 92)):
        return False
    raw = text.encode("utf-16le")
    events = (Input * len(raw))()
    for i in range(0, len(raw), 2):
        for j in (0, 1):
            events[i + j].type = 1
            events[i + j].data.keyboard = Keyboard(
                0, raw[i] + 256 * raw[i + 1], 4 + 2 * j, 0, 0
            )
    return u.SendInput(len(events), events, c.sizeof(Input)) == len(events)


class Hotkeys:
    def __init__(self, cb):
        self.ready = threading.Event()
        self.failed = 0
        self.t = threading.Thread(target=self.run, args=(cb,), daemon=True)
        self.t.start()
        self.ready.wait(2)

    def run(self, cb):
        self.tid = k.GetCurrentThreadId()
        registered = []
        for i, key in enumerate("HJHJ"):
            if u.RegisterHotKey(None, 100 + i, 0x4003 | (4 if i >= 2 else 0), ord(key)):
                registered.append(100 + i)
            else:
                self.failed |= 1 << i
        self.ready.set()
        msg = w.MSG()
        while u.GetMessageW(c.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x312 and msg.wParam in registered:
                cb(msg.wParam - 100)
        for key in registered:
            u.UnregisterHotKey(None, key)

    def close(self):
        if hasattr(self, "tid"):
            u.PostThreadMessageW(self.tid, 0x12, 0, 0)
        self.t.join(1)
