"""Launchers, relocation, and desktop integration under an isolated profile."""

import os
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app


class CLI(unittest.TestCase):
    def test_insert_command_routes_only_to_the_desktop(self):
        with (
            patch.object(sys, "argv", ["app", "--insert"]),
            patch.dict(os.environ),
            patch("tingdesk.desktop.start", return_value=0) as launch,
        ):
            self.assertEqual(app.run(), 0)
        launch.assert_called_once_with("insert")

    def test_bad_args_cannot_start_or_write(self):
        for args in (
            ["--zh", "--cancel"],
            ["--en", "--zh"],
            ["--report"],
            ["--self-test", "--report"],
            ["--typo"],
            ["--en", "--report", "anyfile"],
        ):
            with (
                self.subTest(args=args),
                patch.object(sys, "argv", ["app", *args]),
                patch("tingdesk.desktop.start", return_value=0) as launch,
                patch("app.selftest", return_value={}) as test,
            ):
                self.assertEqual(app.run(), 2)
                launch.assert_not_called()
                test.assert_not_called()

    def test_no_console_selftest(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "结果.json"
            with (
                patch.object(
                    sys, "argv", ["app", "--self-test", "--report", str(report)]
                ),
                patch.object(sys, "stdout", None),
                patch("app.selftest", return_value={"en": "English"}),
            ):
                self.assertEqual(app.run(), 0)
            self.assertIn("English", report.read_text())


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux desktop only")
class Shipping(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "新 目录"
        (self.root / "linux").mkdir(parents=True)
        base = Path(__file__).resolve().parents[1]
        for name in ("start-linux.sh", "linux/integrate.sh"):
            shutil.copy2(base / name, self.root / name)
        self.env = dict(
            os.environ,
            XDG_DATA_HOME=tmp.name + "/data",
            XDG_CONFIG_HOME=tmp.name + "/conf",
        )
        for name in ("TINGDESK_EXE", "DBUS_SESSION_BUS_ADDRESS"):
            self.env.pop(name, None)
        self.apps = Path(tmp.name) / "data/applications"
        self.auto = Path(tmp.name) / "conf/autostart/tingdesk.desktop"
        self.installed = self.root / "linux-x86_64/TingDesk"
        self.built = self.root / "dist/TingDesk/TingDesk"
        for name, bin in [("old", self.installed), ("new", self.built)]:
            bin.parent.mkdir(parents=True)
            (bin.parent / "_internal").mkdir()
            (bin.parent / "_internal/ting-llm").touch(mode=0o755)
            bin.write_text("#!/bin/sh\necho " + name + ' "$@"\n')
            bin.chmod(0o755)

    def shell(self, *args, check=True):
        return sp.run(
            ["bash", *args],
            cwd=self.root,
            env=self.env,
            check=check,
            text=True,
            capture_output=True,
        )

    def test_prefer_rebuilt(self):
        self.assertEqual(
            self.shell("start-linux.sh", "--check").stdout.strip(), "new --check"
        )
        self.built.unlink()
        self.installed.chmod(0o644)
        self.assertEqual(
            self.shell("start-linux.sh", "--check").stdout.strip(), "old --check"
        )

    def test_invalid_override_fails(self):
        self.env["TINGDESK_EXE"] = str(self.root / "absent")
        self.assertNotEqual(self.shell("linux/integrate.sh", check=False).returncode, 0)
        self.assertFalse(self.apps.exists())

    def test_refresh_autostart_and_remove(self):
        self.env["TINGDESK_EXE"] = str(self.installed)
        self.shell("linux/integrate.sh", "--autostart")
        self.assertIn(str(self.installed), self.auto.read_text())
        self.env.pop("TINGDESK_EXE")
        self.shell("linux/integrate.sh")
        self.assertIn(str(self.built), self.auto.read_text())
        self.assertIn(
            str(self.built), (self.apps / "tingdesk-main.desktop").read_text()
        )
        self.assertTrue(
            (self.apps.parent / "kglobalaccel/tingdesk-zh.desktop").is_symlink()
        )
        personal = self.apps / "tingdesk-en.desktop"
        personal.write_text("personal")
        self.shell("linux/integrate.sh", "--remove")
        self.assertFalse(self.auto.exists())
        self.assertFalse(
            (self.apps.parent / "kglobalaccel/tingdesk-zh.desktop").is_symlink()
        )
        self.assertEqual(personal.read_text(), "personal")

    def test_existing_localvoice(self):
        keys = self.apps.parent / "kglobalaccel"
        keys.mkdir(parents=True)
        (keys / "localvoice-toggle.desktop").write_text("keep")
        self.shell("linux/integrate.sh")
        self.assertFalse((keys / "tingdesk-zh.desktop").is_symlink())
        self.assertEqual((keys / "localvoice-toggle.desktop").read_text(), "keep")
