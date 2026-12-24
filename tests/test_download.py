"""Exercise the shared installer with a tiny, deterministic fake repository."""

import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tingdesk import assets, download


class Response(io.BytesIO):
    def __init__(self, data, start=None, total=None, claimed=None):
        super().__init__(data)
        self.status = 200 if start is None else 206
        self.headers = {
            "Content-Length": str(len(data) if claimed is None else claimed)
        }
        if start is not None:
            self.headers["Content-Range"] = (
                f"bytes {start}-{start + len(data) - 1}/{total}"
            )


class Download(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dest = Path(temp.name) / "模型 目录"
        self.q = self.dest / "q.gguf"
        self.part = self.dest / "q.gguf.part"
        self.data = b"1234567890"
        self.files = {
            n: ("models/" + n, len(self.data), hashlib.sha256(self.data).hexdigest())
            for n in assets.FILES
        }
        self.enterContext(patch.object(assets, "FILES", self.files))
        self.enterContext(patch.object(assets, "DATA", self.dest))
        self.enterContext(
            patch.dict(
                download.os.environ,
                {
                    "HF_ENDPOINT": "https://example.org",
                    "HF_HUB_OFFLINE": "",
                    "TINGDESK_ASR": "whisper",
                },
            )
        )
        self.enterContext(patch.object(download.time, "sleep"))
        self.open = self.enterContext(patch.object(download.urllib.request, "urlopen"))

    def test_build_default_downloads_all_then_reuses(self):
        self.open.side_effect = lambda *a, **kw: Response(self.data)
        assets.fetch()
        self.assertEqual(self.open.call_count, 4)
        assets.fetch()
        self.assertEqual(self.open.call_count, 4)
        self.assertTrue(all(assets.valid(self.dest / n) for n in assets.required()))
        self.assertFalse((self.dest / "model.int8.onnx").exists())

    def test_interruption_resumes_from_exact_offset(self):
        self.open.side_effect = [
            Response(self.data[:4], claimed=10),
            Response(self.data[4:], 4, 10),
        ]
        assets.fetch(names=["q.gguf"])
        request = self.open.call_args.args[0]
        self.assertEqual(request.get_header("Range"), "bytes=4-")
        self.assertEqual(self.q.read_bytes(), self.data)
        self.assertFalse(self.part.exists())

    def test_previous_run_partial_and_ignored_range(self):
        self.dest.mkdir()
        self.part.write_bytes(self.data[:4])
        self.open.return_value = Response(self.data)
        assets.fetch(names=["q.gguf"])
        self.assertEqual(self.q.read_bytes(), self.data)

    def test_wrong_content_range_is_rejected(self):
        self.dest.mkdir()
        self.part.write_bytes(self.data[:4])
        self.open.side_effect = lambda *a, **kw: Response(self.data[3:], 3, 10)
        with self.assertRaises(RuntimeError):
            assets.fetch(names=["q.gguf"])
        self.assertEqual(self.part.read_bytes(), self.data[:4])
        self.assertFalse(self.q.exists())

    def test_hash_failure_keeps_existing_file(self):
        self.dest.mkdir()
        self.q.write_bytes(b"existing")
        self.open.side_effect = lambda *a, **kw: Response(b"0123456789")
        with self.assertRaisesRegex(RuntimeError, "SHA-256"):
            assets.fetch(names=["q.gguf"])
        self.assertEqual(self.q.read_bytes(), b"existing")
        self.assertFalse(self.part.exists())

    def test_offline_never_opens_network(self):
        with self.assertRaises(RuntimeError):
            assets.fetch(check_only=True)
        with (
            patch.dict(download.os.environ, {"HF_HUB_OFFLINE": "1"}),
            self.assertRaises(RuntimeError),
        ):
            assets.fetch()
        self.open.assert_not_called()
        self.assertFalse(self.dest.exists())

    def test_backup_is_not_overwritten(self):
        self.dest.mkdir()
        self.q.write_bytes(b"old")
        backup = self.dest / "q.gguf.bak"
        backup.write_bytes(b"older")
        self.open.return_value = Response(self.data)
        assets.fetch(names=["q.gguf"])
        self.assertEqual(self.q.read_bytes(), self.data)
        self.assertEqual(backup.read_bytes(), b"older")
        self.assertEqual((self.dest / "q.gguf.bak.1").read_bytes(), b"old")

    def test_only_requested_model_and_custom_host(self):
        self.open.return_value = Response(self.data)
        with patch.object(
            download.sys,
            "argv",
            ["fetch", "--model", "qwen", "--endpoint", "https://example.org/"],
        ):
            self.assertEqual(download.main(), 0)
        self.assertEqual(self.open.call_count, 1)
        self.assertEqual(
            self.open.call_args.args[0].full_url, "https://example.org/models/q.gguf"
        )
        self.assertFalse((self.dest / "tokens.txt").exists())

    def test_insecure_endpoint_invalid(self):
        with self.assertRaises(ValueError):
            assets.fetch(endpoint="http://example.org/")
        self.open.assert_not_called()

    def test_optional_engine_downloads_only_model_and_vocabulary(self):
        self.open.side_effect = lambda *a, **kw: Response(self.data)
        with patch.object(download.sys, "argv", ["fetch", "--model", "sensevoice"]):
            self.assertEqual(download.main(), 0)
        self.assertEqual(
            {p.name for p in self.dest.iterdir()}, set(assets.SPEECH["sensevoice"])
        )
        self.assertEqual(self.open.call_count, 2)
        for call in self.open.call_args_list:
            self.assertNotIn(".tar", call.args[0].full_url)

    def test_qwen_fallback_after_failure(self):
        with patch.dict(download.os.environ, {"HF_ENDPOINT": ""}):
            self.open.side_effect = [TimeoutError(), Response(self.data)]
            assets.fetch(names=["q.gguf"])
        urls = [item.args[0].full_url for item in self.open.call_args_list]
        self.assertEqual(urls[0], download.QWEN_URL)
        self.assertEqual(urls[1], "https://huggingface.co/models/q.gguf")
        self.assertTrue(assets.valid(self.q))

    def test_wrong_engine_fails_before_network(self):
        with patch.dict(download.os.environ, {"TINGDESK_ASR": "unknown"}):
            with self.assertRaises(ValueError):
                assets.fetch()
        self.open.assert_not_called()

    def test_explicit_sensevoice_build_excludes_whisper(self):
        self.open.side_effect = lambda *a, **kw: Response(self.data)
        with patch.dict(download.os.environ, {"TINGDESK_ASR": "sensevoice"}):
            assets.fetch()
        self.assertEqual(
            {p.name for p in self.dest.iterdir()}, set(assets.required("sensevoice"))
        )
