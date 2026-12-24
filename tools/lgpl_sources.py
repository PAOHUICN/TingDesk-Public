"""Fetch library source archives separately from models and application files."""

import argparse
import hashlib
import shutil
import tempfile
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SERVERS = {
    "qt": "https://download.qt.io/archive/qt/6.12/6.12.1/submodules/",
    "pyside-setup": "https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/",
    "alsa-lib": "https://www.alsa-project.org/files/pub/lib/",
}


def verify(path, digest):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {path.name}")


def prepare(directory, offline):
    if not offline:
        directory.mkdir(exist_ok=True, parents=True)
    for line in (BASE / "SOURCES.sha256").read_text(encoding="ascii").splitlines():
        digest, name = line.split()
        server = next(
            (url for prefix, url in SERVERS.items() if name.startswith(prefix)), None
        )
        if not server or Path(name).name != name:
            raise ValueError(f"Bad source name: {name}")
        target = directory / name
        if target.is_symlink():
            raise ValueError(f"Unexpected symlink: {name}")
        if not offline and not target.exists():
            with tempfile.TemporaryDirectory(dir=directory) as tmp:
                archive = Path(tmp) / name
                with (
                    urllib.request.urlopen(server + name, timeout=120) as data,
                    archive.open("xb") as output,
                ):
                    shutil.copyfileobj(data, output)
                verify(archive, digest)
                archive.replace(target)
        verify(target, digest)
        print("Verified", name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    try:
        prepare(args.directory, args.check_only)
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc))
