"""Optional Linux desktop test. Start only through linux-e2e.sh."""

import os
import shutil
import subprocess as sp
import tempfile
import time
from contextlib import contextmanager, nullcontext
from pathlib import Path

from PyQt6.QtWidgets import QApplication, QLineEdit, QVBoxLayout, QWidget


@contextmanager
def virtual_input():
    def pa(*args):
        return sp.check_output(["pactl", *args], text=True, timeout=8).strip()

    def defaults():
        return pa("get-default-source"), pa("get-default-sink")

    name = "tdtest" + str(os.getpid())
    before = defaults()
    mod = pa(
        "load-module",
        "module-null-sink",
        "sink_name=" + name,
        "channels=1",
        "rate=16000",
        "sink_properties=device.description=TingDesk_QA priority.session=1",
    )
    try:
        wait(lambda: name + ".monitor" in pa("list", "short", "sources"), 4)
        assert before == defaults()
        with tempfile.TemporaryDirectory() as td:
            script = Path(td) / "parecord"
            script.write_text(
                '#!/bin/sh\necho start >> "$XDG_RUNTIME_DIR/starts"\nexec /usr/bin/parecord --device='
                + name
                + '.monitor "$@"\n'
            )
            script.chmod(0o755)
            env = dict(
                os.environ,
                PATH=td + ":" + os.environ["PATH"],
                PULSE_SOURCE=name + ".monitor",
            )
            assert shutil.which("parecord", path=env["PATH"]) == str(script)
            yield env, name
    finally:
        pa("unload-module", mod)
        assert before == defaults()


def wait(condition, limit):
    start = time.monotonic()
    while True:
        app.processEvents()
        if condition():
            return
        if time.monotonic() - start > limit:
            raise TimeoutError(str(condition))
        time.sleep(0.025)


def pause(seconds):
    until = time.monotonic() + seconds
    wait(lambda: time.monotonic() >= until, seconds + 1)


class Field(QLineEdit):
    preview = ""

    def inputMethodEvent(self, event):
        self.preview = event.preeditString()
        if self.preview:
            drafts.append(self.preview)
        if event.commitString():
            commits.append(event.commitString())
        super().inputMethodEvent(event)


def action(arg):
    assert proc.poll() is None
    sp.run(["bash", "start-linux.sh", arg], env=env, timeout=6, check=True)


def recordings():
    marker = Path(os.environ["XDG_RUNTIME_DIR"]) / "starts"
    return len(marker.read_text().splitlines()) if marker.exists() else 0


@contextmanager
def utterance(arg):
    count = recordings()
    assert first.hasFocus()
    if callable(arg):
        arg()
    else:
        action(arg)
    wait(lambda: recordings() == count + 1, 5)
    pause(0.35)
    player = sp.Popen(["paplay", "--device=" + name, os.environ["TINGDESK_TEST_WAV"]])
    try:
        yield
        wait(lambda: player.poll() is not None, 10)
        assert player.returncode == 0
    finally:
        if player.poll() is None:
            player.terminate()
        player.wait()


def test_text():
    app.clipboard().setText("unchanged")
    first.setText("[]")
    first.setCursorPosition(1)
    action("--demo")
    pause(4)
    assert not drafts and not commits and first.text() == "[]"
    for _ in range(12):
        action("--insert")
        pause(0.65)
        if commits:
            break
    assert len(commits) == 1 and first.text() == "[" + commits[0] + "]"
    assert "blue" in commits[0].lower() and "window" in commits[0].lower()
    assert app.clipboard().text() == "unchanged"
    print(
        "PASS text-only demo, manual insert at caret, clipboard unchanged", flush=True
    )
    second.setEchoMode(QLineEdit.EchoMode.Password)
    second.setFocus()
    wait(second.hasFocus, 3)
    pause(0.5)
    action("--insert")
    pause(0.5)
    assert not second.text() and len(commits) == 1
    print("PASS protected field refused", flush=True)


def test_buttons():
    """Drive only our isolated, unscaled Xvfb session with a window manager."""

    def xd(*args):
        return sp.check_output(
            ["xdotool", *map(str, args)], text=True, timeout=4
        ).strip()

    def click(x, y):
        xd("mousemove", x, y, "click", 1)
        pause(0.35)

    def bar(x, y, expected_height):
        window = xd("search", "--onlyvisible", "--name", "^TingDesk$").splitlines()[0]
        geometry = xd("getwindowgeometry", "--shell", window)
        area = dict(line.split("=") for line in geometry.splitlines())
        assert int(area["HEIGHT"]) == expected_height, geometry
        click(int(area["X"]) + x, int(area["Y"]) + y)

    def focus(field):
        pt = field.mapToGlobal(field.rect().center())
        click(pt.x(), pt.y())
        assert field.hasFocus()

    compact = os.environ.get("TEST_BAR") == "icons"
    left, right, expand = (34, 62, 113) if compact else (54, 135, 211)
    app.clipboard().setText("unchanged")
    focus(first)
    first.setText("[]")
    first.setCursorPosition(1)
    with utterance(lambda: bar(left, 18, 38)):
        wait(lambda: bool(first.preview), 8)
    pause(0.65)
    bar(left, 18, 38)
    wait(lambda: len(commits) == 1, 16)
    assert first.hasFocus() and first.text() == "[" + commits[0] + "]"
    assert any("一" <= c <= "鿿" for c in commits[0])
    print("PASS button dictation at caret", flush=True)

    bar(expand, 18, 38)
    bar(60, 44, 122)
    assert not first.hasFocus()
    xd("key", "ctrl+a")
    xd("type", "edited message")
    pause(0.25)
    focus(second)
    bar(198, 16, 122)
    wait(lambda: len(commits) == 2, 4)
    assert second.hasFocus() and second.text() == "edited message"
    assert app.clipboard().text() == "unchanged"
    print("PASS edit and Insert into second field without clipboard", flush=True)

    focus(first)
    first.clear()
    action("--insert")
    wait(lambda: len(commits) == 3, 4)
    assert first.text() == "edited message"
    print("PASS insert last edited result", flush=True)

    first.clear()
    with utterance(lambda: bar(right, 18, 38)):
        pass
    pause(0.65)
    bar(right, 18, 38)
    wait(lambda: len(commits) == 4, 18)
    assert (
        first.hasFocus()
        and any(c.isalpha() for c in first.text())
        and first.text().isascii()
    )
    assert app.clipboard().text() == "unchanged"
    print("PASS button translation at caret", flush=True)

    second.clear()
    second.setEchoMode(QLineEdit.EchoMode.Password)
    focus(second)
    action("--insert")
    pause(0.5)
    assert not second.text() and len(commits) == 4
    print("PASS no insertion into a protected field", flush=True)


if __name__ == "__main__":
    if (
        os.environ.get("QT_IM_MODULE") != "fcitx"
        or not str(Path.home()).endswith("/home")
        or not Path(os.environ["XDG_RUNTIME_DIR"], "loader.log").exists()
    ):
        raise SystemExit("Use bash tests/linux-e2e.sh")
    app = QApplication([])
    win = QWidget()
    layout = QVBoxLayout(win)
    first, second = Field(), Field()
    layout.addWidget(first)
    layout.addWidget(second)
    win.resize(540, 160)
    drafts = []
    commits = []
    text_only = os.getenv("TEST_TEXT")
    with nullcontext((os.environ.copy(), None)) if text_only else virtual_input() as (
        env,
        name,
    ):
        proc = sp.Popen(["bash", "start-linux.sh", "--tray"], env=env)
        try:
            pause(1.7)
            win.show()
            win.raise_()
            win.activateWindow()
            first.setFocus()
            wait(first.hasFocus, 3)
            pause(0.6)
            if text_only:
                test_text()
                raise SystemExit(0)
            if os.getenv("TEST_BAR"):
                test_buttons()
                raise SystemExit(0)
            with utterance("--zh"):
                wait(lambda: bool(first.preview), 8)
            pause(0.65)
            action("--en")
            wait(lambda: len(commits) >= 1, 16)
            assert first.text().isascii() and any(c.isalpha() for c in first.text())
            print("PASS Chinese to English", flush=True)
            with utterance("--zh"):
                wait(lambda: bool(first.preview), 8)
                action("--cancel")
                wait(lambda: not first.preview, 6)
            pause(0.6)
            assert len(commits) == 1
            print("PASS cancel and clear preedit", flush=True)
            drafts.clear()
            with utterance("--en"):
                pass
            wait(lambda: any(t.isascii() and len(t) > 7 for t in drafts), 12)
            action("--en")
            wait(lambda: len(commits) >= 2, 16)
            assert commits[1].isascii() and any(c.isalpha() for c in commits[1])
            print("PASS live English preview and commit", flush=True)
            with utterance("--zh"):
                pass
            pause(0.6)
            action("--zh")
            wait(lambda: len(commits) >= 3, 16)
            assert any("一" <= c <= "鿿" for c in commits[2])
            print("PASS Chinese commit", flush=True)
            with utterance("--zh"):
                wait(lambda: bool(first.preview), 8)
                second.setFocus()
                wait(second.hasFocus, 3)
                wait(lambda: not first.preview, 4)
            pause(0.6)
            action("--zh")
            pause(6)
            assert proc.poll() is None and len(commits) == 3
            assert (
                not second.text()
                and not second.preview
                and first.text() == "".join(commits)
            )
            print("PASS no output to another field", flush=True)
        finally:
            proc.terminate()
            proc.wait(timeout=6)
