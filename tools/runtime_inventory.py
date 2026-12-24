"""Describe the actual local build without storing user or absolute paths."""

import hashlib
import json
import platform
import shutil
import subprocess
import sys
import sysconfig
from importlib import metadata
from pathlib import Path

PACKAGES = {
    "PySide6-Essentials": "LGPL-3",
    "shiboken6": "LGPL-3",
    "sherpa-onnx": "sherpa-onnx/licenses/LICENSE",
    "sherpa-onnx-core": "sherpa-onnx/licenses/LICENSE",
    "sounddevice": "sounddevice/licenses/LICENSE",
    "numpy": "numpy/licenses/LICENSE.txt",
    "cffi": "cffi/licenses/LICENSE",
    "pycparser": "pycparser/licenses/LICENSE",
    "pyinstaller": "pyinstaller/licenses/COPYING.txt",
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def linux_sources(root, hashes):
    """Identify bundled Debian/Ubuntu libraries only when bytes match the host."""
    arch = sysconfig.get_config_var("MULTIARCH")
    if not arch or not shutil.which("dpkg-query"):
        return {}
    lookup = {}
    for rel, sha in hashes.items():
        lib = root / rel
        if lib.parent.name != "_internal" or ".so" not in lib.name:
            continue
        path = Path("/usr/lib", arch, lib.name)
        if path.is_file() and digest(path) == sha:
            lookup[str(path.resolve())] = rel
    if not lookup:
        return {}
    owners = subprocess.run(
        ["dpkg-query", "-S", *lookup], capture_output=True, text=True
    )
    result = {}
    for line in owners.stdout.splitlines():
        owner, _, path = line.partition(": ")
        if path not in lookup:
            continue
        package = owner.split(":")[0]
        version = subprocess.check_output(
            ["dpkg-query", "-W", "-f=" + "${source:Package}=${source:Version}", owner],
            text=True,
        )
        notice = f"licenses/linux-libraries/{package}.txt"
        original = Path("/usr/share/doc", package, "copyright")
        if original.is_file():
            shutil.copyfile(original, root / notice)
        result[lookup[path]] = {
            "package": package,
            "source": version,
            "notice": notice if (root / notice).exists() else None,
        }
    return result


def inventory(root, selected):
    from tingdesk import assets

    mac = sys.platform == "darwin"
    items = (
        [root / "TingDesk.app"]
        if mac
        else [
            root / "_internal",
            root / ("TingDesk.exe" if sys.platform == "win32" else "TingDesk"),
        ]
    )
    items += [root / "models", root / "speech-engine.txt"]
    hashes = {}
    links = {}
    for item in items:
        for path in item.rglob("*") if item.is_dir() else [item]:
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                if not path.resolve(strict=True).is_relative_to(root.resolve()):
                    raise RuntimeError(f"External runtime link: {rel}")
                links[rel] = path.resolve().relative_to(root.resolve()).as_posix()
            elif path.is_file():
                hashes[rel] = digest(path)
    for name in selected:
        if hashes.get("models/" + name) != assets.FILES[name][2]:
            raise RuntimeError(f"Model changed during packaging: {name}")
    installed = {}
    for pkg, notice in PACKAGES.items():
        try:
            version = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            continue
        installed[pkg] = {"version": version, "notice": "licenses/" + notice}
        for entry in metadata.files(pkg) or ():
            if "sboms" in entry.parts and entry.name.endswith(".spdx.json"):
                dest = root / "licenses" / "wheel-inventories" / pkg / entry.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(entry.locate(), dest)
                installed[pkg].setdefault("wheel_inventory", []).append(
                    dest.relative_to(root).as_posix()
                )
    data = {
        "platform": sys.platform,
        "arch": platform.machine(),
        "python": platform.python_version(),
        "speech": assets.default_asr(),
        "model_files": selected,
        "native_dependency": "ggml-org/llama.cpp b8681",
        "build_environment": installed,
        "debian_sources": linux_sources(root, hashes)
        if sys.platform.startswith("linux")
        else {},
        "runtime_sha256": hashes,
        "links": links,
    }
    (root / "RUNTIME.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf8"
    )
