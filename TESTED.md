# TingDesk 1.3.0 verification

## Linux

Test host: Ubuntu 26.04.1 LTS x86_64, CPython 3.14.4, Qt for Python 6.12.1. Tests used a local CPU build. No microphone, third-party demo clip or personal recording was used in this run.

| Check | Observed result |
| --- | --- |
| `python -m unittest discover -s tests` | 97 tests passed at each Qt scale factor 1, 1.25, 1.5 and 2. Includes mock-based recognition, cancellation, insertion, privacy, file validation, downloader and source checks. |
| Speech backends | Whisper Base and optional SenseVoiceSmall each passed weight verification, recognizer initialization and stream creation. No speech accuracy or latency measurement. |
| Qwen2.5 | The written sentence “窗台上有一本蓝色的笔记本。” translated to “There is a blue notebook on the windowsill.” The separate Chinese polish test removed a repeated word and retained the recipient. |
| `python tests/ui_smoke.py` | The offscreen bar displayed the text demo and allowed comparison and clearing. |
| PyInstaller on Linux | The default build included the three Whisper files and Qwen. The packaged self-test passed with local files. This host uses `parecord` for microphone capture. PortAudio was unavailable during the build. |
| `bash tests/linux-e2e.sh --text` | On an isolated Xvfb desktop with Fcitx5, the text demo left the field untouched until an explicit insert command. The result appeared once at the caret. Clipboard contents stayed unchanged. The bridge declined insertion into a password field in this test app. |
| Source preparation | The seven upstream library archives listed in `SOURCES.sha256` passed offline verification. See [library notes](LGPL.md) for the limits of this check. |

## Reproduce

Activate the project environment and run the commands in [the build guide](README.md). For the desktop test, build the Fcitx5 bridge first. The Linux test also expects Xvfb, xauth, D-Bus, Fcitx5 and the system Python with PyQt6 and a compatible Fcitx5 input module. The test uses a temporary home directory.

`python tools/check_source.py` checks the Git index for unexpected files and missing notices. Run it from the root of a Git checkout. `python tools/lgpl_sources.py DIRECTORY --check-only` checks the library sources in an existing directory. These checks do not establish ownership, license clearance or the absence of all sensitive information.

## Limits

Windows and macOS build scripts are provided but were not run on those operating systems. Live speech, microphone handling on this host, actual Mandarin transcription accuracy, Wayland application compatibility, OS-wide shortcut conflicts and signed distribution remain unverified for this version. The isolated insertion test covers a Qt text field.

For a speech check, choose **Test local WAV…** and select an authorized, short, 16 kHz mono PCM16 Mandarin WAV. The optional audio-driven Linux tests use `TINGDESK_TEST_WAV`, a local absolute path, and a PulseAudio-compatible virtual input. Use a short utterance suitable for both Chinese and English tests. Keep private files outside the source tree.

## 中文摘要

在 Ubuntu 上以四种界面缩放分别运行 97 项自动化测试，全部通过。两种语音引擎能初始化，千问实际完成了文字翻译和润色。隔离桌面测试验证了 Fcitx5 手动写入、剪贴板保持不变和测试密码框拦截。本轮未启用麦克风、未使用录音，未验证真实识别准确度、实际桌面快捷键或 Windows 和 macOS 实机表现。
