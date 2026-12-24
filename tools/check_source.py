"""Reject unexpected files in the Git index before publishing a source snapshot."""

import re
import subprocess
from pathlib import PurePosixPath

REQUIRED = {
    "LICENSE",
    "PRIVACY.md",
    "NOTICE.md",
    "README.md",
    "README.zh-CN.md",
    "TESTED.md",
    "LGPL.md",
    "SOURCES.sha256",
    "licenses/LGPL-2.1",
    "licenses/LGPL-3",
    "licenses/GPL-3",
    "licenses/whisper.txt",
    "licenses/FunASR-model.txt",
    "licenses/Qwen.txt",
    "licenses/onnxruntime-ThirdPartyNotices.txt",
}
IMAGES = {
    "tools/app.ico": b"\x00\x00\x01\x00",
    "tools/app.icns": b"icns",
    **{
        "tools/" + f + ".png": b"\x89PNG\r\n\x1a\n"
        for f in ("app", "bar", "icons", "preview")
    },
}
TEXT = {
    ".py",
    ".sh",
    ".md",
    ".cpp",
    ".mm",
    ".spec",
    ".txt",
    ".yml",
    ".cmd",
    ".command",
    ".sha256",
}
SECRET = re.compile(
    rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[a-zA-Z0-9_]{50,}"
)


def allowed(name, data):
    path = PurePosixPath(name)
    if any(
        p.lower()
        in {"models", "dist", "vendor", "build", ".env", "work", "outputs", ".git"}
        for p in path.parts
    ):
        return False
    if len(data) > 4 * 1024 * 1024 or SECRET.search(data):
        return False
    if name in IMAGES:
        return data.startswith(IMAGES[name])
    if (
        path.suffix not in TEXT
        and name
        not in {".gitignore", "LICENSE", "licenses/Apache-2.0", "licenses/LGPL-2.1"}
        and not (name.startswith("licenses/") and not path.suffix)
    ):
        return False
    return b"\x00" not in data and not data.startswith(
        (b"RIFF", b"fLaC", b"OggS", b"GGUF", b"ID3", b"PK\x03\x04")
    )


def main():
    names = set()
    entries = subprocess.check_output(["git", "ls-files", "--stage", "-z"])
    for row in entries.split(b"\0"):
        if not row:
            continue
        meta, raw = row.split(b"\t", 1)
        mode, oid, stage = meta.split()
        name = raw.decode("utf8")
        if mode not in {b"100644", b"100755"} or stage != b"0":
            raise SystemExit(f"Unexpected index entry: {name}")
        size = int(subprocess.check_output(["git", "cat-file", "-s", oid.decode()]))
        if size > 4 * 1024 * 1024:
            raise SystemExit(f"Oversized source entry: {name}")
        data = subprocess.check_output(["git", "cat-file", "blob", oid.decode()])
        if not allowed(name, data):
            raise SystemExit(f"Review unexpected source file: {name}")
        names.add(name)
    if REQUIRED - names:
        raise SystemExit(f"Missing release files: {sorted(REQUIRED - names)}")
    print(f"Checked {len(names)} indexed source and notice files.")


if __name__ == "__main__":
    main()
