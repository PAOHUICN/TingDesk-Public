"""Build native engine, optionally freeze a desktop bundle on this operating system."""

import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
import tarfile
from pathlib import Path

base = Path(__file__).resolve().parents[1]
os.chdir(base)
sys.path.insert(0, str(base))
from tingdesk import assets
from tools.runtime_inventory import inventory


def run(*args, **kwargs):
    print("+", *map(str, args), flush=True)
    sp.run(list(map(str, args)), check=True, **kwargs)


def main():
    os.environ["PATH"] = (
        str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")
    )
    if "--skip-models" not in sys.argv:
        try:
            assets.fetch()
        except (OSError, RuntimeError, ValueError) as exc:
            raise SystemExit(
                f"Model setup failed. {exc}\nRetry the build or run python download-models.py first."
            ) from exc
    src = base / "vendor/llama-b8681.tar.gz"
    args = ["cmake", "-S", "native", "-B", "build/native", "-DCMAKE_BUILD_TYPE=Release"]
    if os.name == "nt":
        args += ["-G", "Visual Studio 17 2022", "-A", "x64"]
    else:
        args += ["-G", "Ninja"]
    if src.exists():
        with src.open("rb") as f:
            if (
                hashlib.file_digest(f, "sha256").hexdigest()
                != "aa2006c262a3fc43c5a7d214663224ea99a9e7470811f6a24c877d72fb69026a"
            ):
                raise ValueError("llama.cpp hash")
        dest = base / "build/dependency"
        dest.mkdir(parents=True, exist_ok=True)
        with tarfile.open(src) as a:
            a.extractall(dest, filter="data")
        args += ["-DFETCHCONTENT_SOURCE_DIR_LLAMA=" + str(dest / "llama.cpp-b8681")]
    run(*args)
    run(
        "cmake",
        "--build",
        "build/native",
        "--target",
        "ting-llm",
        "--config",
        "Release",
        "--parallel",
        os.environ.get("BUILD_JOBS", "4"),
    )
    if "--source-only" in sys.argv:
        return
    run(sys.executable, "-m", "unittest", "discover", "-s", "tests")
    run(sys.executable, "-m", "PyInstaller", "-y", "TingDesk.spec")
    mac = sys.platform == "darwin"
    if mac:
        exe = base / "dist/TingDesk.app/Contents/MacOS/TingDesk"
        data = base / "dist/models"
    else:
        exe = (
            base / "dist/TingDesk" / ("TingDesk.exe" if os.name == "nt" else "TingDesk")
        )
        data = exe.parent / "models"
    docs = base / "dist" if mac else exe.parent
    (docs / "speech-engine.txt").write_text(
        assets.default_asr() + "\n", encoding="utf8"
    )
    selected = assets.required() if "--skip-models" not in sys.argv else ()
    if data.is_symlink() or (
        data.exists()
        and any(
            path.name not in selected or path.is_symlink() or not path.is_file()
            for path in data.iterdir()
        )
    ):
        raise RuntimeError(
            f"Move the previous model directory out of the build first: {data}"
        )
    if selected:
        data.mkdir(exist_ok=True)
        for n in selected:
            if not assets.valid(data / n):
                shutil.copy2(assets.DATA / n, data / n)
        report = base / "build/check.json"
        report.unlink(missing_ok=True)
        run(
            exe,
            "--self-test",
            "--report",
            report,
            env={
                k: v
                for k, v in os.environ.items()
                if k not in {"TINGDESK_MODELS", "TINGDESK_ASR"}
            },
        )
        result = json.loads(report.read_text(encoding="utf8"))
        if "error" in result:
            raise RuntimeError(result["error"])
    shutil.copytree("licenses", docs / "licenses", dirs_exist_ok=True)
    (docs / "tools").mkdir(exist_ok=True)
    for screenshot in ("bar.png", "icons.png", "preview.png"):
        shutil.copy2(base / "tools" / screenshot, docs / "tools" / screenshot)
    for file in [
        "README.md",
        "README.zh-CN.md",
        "NOTICE.md",
        "TESTED.md",
        "LICENSE",
        "PRIVACY.md",
        "LGPL.md",
        "SOURCES.sha256",
    ]:
        shutil.copy2(file, docs / file)
    inventory(docs, selected)
    print("Built:", exe)


if __name__ == "__main__":
    main()
