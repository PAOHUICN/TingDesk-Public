"""Install only pinned, verified model files. This module uses the standard library."""

import argparse
import hashlib
import http.client
import os
import re
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from . import assets

DEFAULT_ENDPOINT = "https://huggingface.co"
CHUNK = 1024 * 1024
TRIES = 3
QWEN_URL = "https://modelscope.cn/models/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/master/qwen2.5-1.5b-instruct-q4_k_m.gguf"


def source(endpoint):
    base = (endpoint or os.environ.get("HF_ENDPOINT") or DEFAULT_ENDPOINT).rstrip("/")
    parts = urlsplit(base)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or parts.query
        or parts.fragment
    ):
        raise ValueError(
            "Use an HTTPS server root without credentials or query parameters."
        )
    return base


def receive(url, part, expected):
    offset = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": "TingDesk/1.3.0", "Accept-Encoding": "identity"}
    if offset:
        headers["Range"] = f"bytes={offset}-"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=90) as response:
        if response.status == 206:
            result = re.fullmatch(
                r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", "")
            )
            if not result:
                raise ValueError("Invalid download range response.")
            start, end, total = map(int, result.groups())
            if start != offset or total != expected or not start <= end < expected:
                raise ValueError("Unexpected offset or file size.")
            limit = end + 1
        elif response.status == 200:
            # Some hosts ignore Range. Never append an entire file to a prefix.
            offset = 0
            limit = expected
        else:
            raise ValueError("Unexpected download response.")
        size = response.headers.get("Content-Length")
        if size is not None and int(size) != limit - offset:
            raise ValueError("Response length does not match the model.")
        last = -1
        with part.open("ab" if offset else "wb") as output:
            while block := response.read(CHUNK):
                if offset + len(block) > limit:
                    raise ValueError("Download exceeds expected size.")
                output.write(block)
                offset += len(block)
                stage = offset * 20 // expected
                if stage != last:
                    last = stage
                    print(
                        f"  {100 * offset / expected:5.1f}%  {offset / 1e6:.1f} / {expected / 1e6:.1f} MB",
                        flush=True,
                    )
        if offset != limit:
            raise ConnectionError("Download interrupted. Progress saved.")


def install(part, target):
    backup = None
    if target.exists():
        backup = target.with_name(target.name + ".bak")
        i = 0
        while backup.exists() or backup.is_symlink():
            i += 1
            backup = target.with_name(f"{target.name}.bak.{i}")
        target.rename(backup)
    try:
        part.replace(target)
    except OSError:
        if backup and not target.exists():
            backup.rename(target)
        raise


def transfer(urls, part, size, digest, attempts=TRIES):
    if part.is_symlink():
        raise ValueError("Check symbolic links in the model directory before retrying.")
    for attempt in range(1, attempts + 1):
        url = urls[(attempt - 1) % len(urls)]
        print(
            f"Downloading {part.name.removesuffix('.part')}  ·  {urlsplit(url).hostname}",
            flush=True,
        )
        try:
            if part.exists() and part.stat().st_size > size:
                part.unlink()
            while not part.exists() or part.stat().st_size < size:
                receive(url, part, size)

            with part.open("rb") as f:
                actual = hashlib.file_digest(f, "sha256").hexdigest()
            if actual != digest or part.stat().st_size != size:
                part.unlink()
                raise ValueError("SHA-256 mismatch. Removed corrupt temporary file.")
            break
        except (OSError, http.client.HTTPException, ValueError) as exc:
            if attempt == attempts:
                raise RuntimeError(
                    f"{part.name} download failed. Check your network, disk space and HF_ENDPOINT, then retry. {exc}"
                ) from exc
            print(f"  Attempt {attempt} failed. Retrying. {exc}", flush=True)
            time.sleep(2**attempt)


def fetch_one(base, target, auto):
    relative, size, digest = assets.FILES[target.name]
    urls = [base + "/" + relative]
    if auto and target.name == "q.gguf":
        urls.insert(0, QWEN_URL)
    part = target.with_name(target.name + ".part")
    transfer(urls, part, size, digest)
    install(part, target)
    print("Verified", target.name, flush=True)


def ensure(directory, names, check_only=False, endpoint=None):
    offline = check_only or os.getenv("HF_HUB_OFFLINE", "").lower() in (
        "on",
        "yes",
        "true",
        "1",
    )
    missing = []
    for name in names:
        if assets.valid(directory / name):
            print("Verified, skipping", name, flush=True)
        else:
            missing.append(name)
    if offline and missing:
        raise RuntimeError(
            "Missing or invalid: " + ", ".join(missing) + ". Offline check only."
        )
    if missing:
        base = source(endpoint)
        directory.mkdir(parents=True, exist_ok=True)
        auto = not (endpoint or os.getenv("HF_ENDPOINT"))
        for name in missing:
            target = directory / name
            if target.is_symlink() or (target.exists() and not target.is_file()):
                raise ValueError(
                    f"Check {name}. Refusing to replace a link or directory."
                )
        for name in missing:
            fetch_one(base, directory / name, auto)
    print("Selected models verified in", directory, flush=True)


def main():
    parser = argparse.ArgumentParser(
        description="Download and verify TingDesk models for speech recognition, polishing and translation."
    )
    parser.add_argument(
        "--model",
        choices=("all", "qwen", *assets.SPEECH),
        default="all",
        help="all = Qwen plus the selected engine (default Whisper). SenseVoice is optional.",
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=assets.DATA,
        help="Destination (default: models or TINGDESK_MODELS)",
    )
    parser.add_argument(
        "--check-only", action="store_true", help="Check local files offline"
    )
    parser.add_argument(
        "--endpoint",
        help="Override the default sources with an HTTPS Hugging Face mirror",
    )
    args = parser.parse_args()
    try:
        if args.model == "all":
            names = assets.required()
        elif args.model == "qwen":
            names = ("q.gguf",)
        else:
            names = assets.SPEECH[args.model]
        assets.fetch(
            directory=args.dir.expanduser().resolve(),
            names=names,
            check_only=args.check_only,
            endpoint=args.endpoint,
        )
    except (ValueError, RuntimeError, OSError) as exc:
        print("Download failed.", exc, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Paused. Run again to resume.", file=sys.stderr)
        return 130
    return 0
