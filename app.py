import os
import sys
from pathlib import Path

from tingdesk.assets import DATA, ENGINE, default_asr, fetch, missing


def selftest():
    from tingdesk.language import polish, translate
    from tingdesk.speech import DEMO_TEXT, Recognizer

    faults = missing(True)
    if faults:
        raise RuntimeError("Missing or invalid: " + ", ".join(faults))
    rec = Recognizer()
    if rec.rec.create_stream() is None:
        raise RuntimeError("Cannot initialize the speech engine.")
    en = translate(DEMO_TEXT, lambda: False)
    if not en or "blue" not in en.lower() or "window" not in en.lower():
        raise RuntimeError("English check failed")
    original = "你帮我看一下这个这个文档然后发给小王。"
    clean = polish(original, lambda: False)
    if "小王" not in clean or "这个这个" in clean:
        raise RuntimeError("Polish check failed")
    return dict(asr=default_asr(), asr_check="initialized only", en=en, zh=clean)


def run():
    args = sys.argv[1:]
    commands = {
        "--zh",
        "--en",
        "--cancel",
        "--insert",
        "--tray",
        "--demo",
        "--check",
        "--fetch",
        "--self-test",
    }
    report_path = None
    if (
        len(args) == 3
        and args[:2] == ["--self-test", "--report"]
        and args[2]
        and not args[2].startswith("--")
    ):
        report_path = Path(args[2])
        args = args[:1]
    if args and (len(args) != 1 or args[0] not in commands):
        if sys.stderr:
            print(
                "Usage: TingDesk [--zh|--en|--cancel|--insert|--tray|--demo|--check|--fetch|--self-test [--report FILE]]",
                file=sys.stderr,
            )
        return 2
    command = args[0][2:] if args else "show"
    try:
        default_asr()
    except ValueError as exc:
        if sys.stderr:
            print(exc, file=sys.stderr)
        return 2
    if command == "self-test":
        import json

        try:
            report = selftest()
        except Exception as exc:
            report = {"error": str(exc)}
        line = json.dumps(report, ensure_ascii=True)
        if report_path is not None:
            try:
                report_path.write_text(line, encoding="utf8")
            except OSError as exc:
                if sys.stderr:
                    print(exc, file=sys.stderr)
                return 2
        if sys.stdout:
            print(line)
        return int("error" in report)
    if command == "fetch":
        try:
            fetch()
        except (OSError, RuntimeError, ValueError) as exc:
            if sys.stderr:
                print(exc, file=sys.stderr)
            return 1
        return 0
    if command == "check":
        bad = missing(True)
        if sys.stdout:
            print(
                "Speech:",
                default_asr(),
                "Models:",
                DATA,
                "Engine:",
                ENGINE,
                "Invalid:",
                bad,
            )
        return int(bool(bad))
    if sys.platform.startswith("linux") and os.getenv("DISPLAY"):
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
    from tingdesk.desktop import start

    return start(command)


if __name__ == "__main__":
    sys.exit(run())
