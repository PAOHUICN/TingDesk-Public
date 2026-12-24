# TingDesk

English · [简体中文](README.zh-CN.md) · Version 1.3.0

**Speak Mandarin and get polished Chinese or an English translation in your document.** TingDesk shows a live draft while you speak. Start from the bar or a keyboard shortcut. TingDesk can insert the final text at the cursor without using the clipboard.

TingDesk removes repeated words and smooths out spoken Chinese. Speech recognition, editing, and translation run on your CPU. Once the models are installed, you can work offline without an account or API key. Each recording lasts up to 60 seconds.

| Mode | Example input | Example output |
| --- | --- | --- |
| Chinese dictation | 你帮我看一下这个这个文档然后发给小王。 | 你帮我看看这个文档，然后发给小王。 |
| Chinese to English | 窗台上有一本蓝色的笔记本。 | There is a blue notebook on the windowsill. |

![The compact TingDesk bar with dictation, translation, menu, and minimize controls](tools/bar.png)

[Get started](#get-started) · [First recording](#first-recording) · [Keyboard shortcuts](#keyboard-shortcuts) · [Model downloads](#model-downloads) · [Troubleshooting](#troubleshooting)

## Get started

**Tested on Ubuntu 26.04.1 x86_64.** The Windows x64 and macOS build scripts still need testing on those platforms. The interface is in English. Both recording modes accept spoken Mandarin.

### Local Linux build

For a source checkout, build first using the next section. For a local prebuilt copy, keep the directory structure intact. The launcher looks for `dist/TingDesk/` or `linux-x86_64/`. From the folder containing `start-linux.sh`, run the following commands as your regular user.

```bash
bash start-linux.sh --check
bash start-linux.sh --self-test
bash start-linux.sh
```

The first command checks the model files and inference executable. The second initializes the speech engine, translates a written sentence and tests Chinese editing. It does not assess transcription accuracy. Neither opens the microphone. For live recording, install `pulseaudio-utils` on Ubuntu or Debian to provide `parecord`.

### Build from a Git checkout or source ZIP

After cloning the repository or extracting the source ZIP, open a terminal in the project root. Build on the operating system where you plan to run TingDesk. On the first run, the build script needs internet access. It creates a virtual environment, installs dependencies, downloads and verifies missing models, builds the app, and runs a self-test.

| Platform | Prerequisites | Build | Launch |
| --- | --- | --- | --- |
| Linux | Python 3.12–3.14 with `venv`, a C/C++ compiler, and `parecord` | `bash build.sh` | `bash start-linux.sh` |
| Windows 11 x64 | Python 3.12 x64 with the `py` launcher, Visual Studio 2022 Build Tools with Desktop development with C++, MSVC v143, and the Windows SDK | `.\build-windows.cmd` | `.\dist\TingDesk\TingDesk.exe` |
| macOS 14+ | Python 3.12 and Xcode Command Line Tools | `bash build-mac.command` | `open dist/TingDesk.app` |

Allow about 8 GB of free disk space for a build. We recommend at least 8 GB of RAM. The x86_64 build targets CPUs with AVX2, FMA, and F16C. On Apple silicon, use native arm64 Python and build tools.

When moving a build, copy the whole `dist/TingDesk/` directory on Linux or Windows. On macOS, keep `TingDesk.app`, `models/`, `speech-engine.txt`, documentation and licenses together. The macOS build is not signed with a Developer ID or notarized.

## First recording

The floating bar opens near the bottom of your screen. Drag the six dots to move it, or double-click them to recenter it. Choose **… → Icons only** for a narrower bar. The microphone starts dictation and the language icon starts translation.

![TingDesk with only the microphone, translation, menu and minimize icons](tools/icons.png)

1. Choose **… → Try text translation** to translate a written sentence offline without a microphone. To check transcription, choose **… → Test local WAV…** and select a recording you have permission to use (16 kHz, mono, PCM16 WAV, up to 60 seconds). Both tests keep the result in the panel until you explicitly copy or insert it.
2. Place the cursor in a compatible text field, then click **Dictate** for polished Chinese or **Translate** for English. On Linux, insertion requires the Fcitx5 voice bridge described below.
3. Speak Mandarin and keep the same field focused. Click **Done** (the red square) to finish, or **×** to cancel. During polishing, **Skip** keeps the original wording.
4. With **… → Auto-insert** enabled by default, the final text goes to the original field. If the field loses focus or insertion fails, check the result in the panel. Turn off **Auto-insert** to review each result first. TingDesk remembers both menu preferences.

![The text demo with Original, Clear, Copy and Insert controls](tools/preview.png)

### Edit and insert a result

Use the up arrow to reopen the last result. Switch between **Original** and **Result**, then click the text to edit. Click the destination field and click **Insert** on the bar. This inserts the version you are viewing, including your edits. It does not send a message or press Enter. Use the copy icon for multiple lines, tabs or unsupported fields. On Linux, you can also bind a shortcut to `bash start-linux.sh --insert` to insert the current result from a running instance.

The down arrow folds the panel without losing edits. The trash icon or starting another recording clears the last result. Click the minus sign to hide the bar in the tray or minimize it. Choose **… → Quit TingDesk** to exit.

## Keyboard shortcuts

To type into another app, place the cursor in a regular text field. Press and release a shortcut, speak, then press the same shortcut again to finish. Keep the original field focused until the text appears.

| Action | Linux with KDE integration | Windows | macOS |
| --- | --- | --- | --- |
| Start or finish Chinese dictation | `Super + H` | `Ctrl + Alt + H` | `Control + Option + H` |
| Speak Chinese, insert English | `Super + J` | `Ctrl + Alt + J` | `Control + Option + J` |
| Cancel either mode | `Super + Shift + H` | `Ctrl + Alt + Shift + H` | `Control + Option + Shift + H` |

`Super` is usually the Windows logo key. The cancel shortcut also works with `J` in place of `H`.

- **Change your mind mid-sentence.** If you started in Chinese mode, press the translation shortcut while recording to stop and translate what you just said.
- **Skip polishing.** While TingDesk is polishing Chinese, press the dictation shortcut again to keep the original transcript.
- **Review a failed translation.** If translation fails, TingDesk keeps the Chinese transcript in its window and leaves the target field untouched.

### Linux desktop integration

TingDesk works as a standalone app. The Fcitx5 plugin provides insertion and live drafts in compatible text fields. Without it, use the copy icon. KDE provides the global shortcuts.

If the local copy lacks a compatible plugin, you can build the plugin on Ubuntu or Debian with the following commands.

```bash
sudo apt install pkg-config libfcitx5core-dev libfcitx5config-dev libfcitx5utils-dev libxkbcommon-dev
bash linux/build-fcitx.sh
```

With Fcitx5 selected as your input method, run **one** of the following commands from the project root, then sign out and back in.

```bash
bash linux/integrate.sh                # Add the menu entry and KDE shortcuts
bash linux/integrate.sh --autostart    # Also launch in the tray at login
```

The installer preserves existing `localvoice` shortcuts. If those keys are already in use, try the window buttons first. On other Linux desktops, create three keyboard shortcuts that run the TingDesk executable with `--zh`, `--en`, or `--cancel`.

To remove the integration, quit TingDesk from the tray, run `bash linux/integrate.sh --remove`, then sign out and back in.

### Windows and macOS permissions

Allow microphone access for desktop apps. On macOS, also grant TingDesk **Accessibility** access under **System Settings → Privacy & Security** for text insertion, then reopen it. Both platforms use a floating preview and attempt to insert the final text once. If a field rejects the text, use the copy icon.

## Model downloads

A normal build handles downloads automatically. To prepare the models separately, run `bash download-models.sh` on Linux or macOS, or double-click `download-models.cmd` on Windows. The downloader uses only the Python standard library.

| Model | Purpose | Files under `models/` |
| --- | --- | --- |
| Whisper Base INT8 (default) | Transcribes Mandarin | `base-encoder.int8.onnx`, `base-decoder.int8.onnx`, `base-tokens.txt` |
| SenseVoiceSmall INT8 (optional) | Alternative speech engine | `model.int8.onnx`, `tokens.txt` |
| Qwen2.5 1.5B Instruct Q4_K_M | Edits Chinese and translates it into English | `q.gguf` |

A standard build includes one speech engine and Qwen, about 1.28 GB in total. No model weights or recordings are stored in this repository. TingDesk checks file sizes and SHA-256 hashes, reuses valid files, and retries interrupted transfers. Run the same command again to resume where the server supports it.

For more control, use Python 3.12–3.14. Substitute `python3` or `py -3.12` for `python` if needed.

```bash
python download-models.py                       # Whisper and Qwen by default
python download-models.py --model whisper       # Only Whisper
python download-models.py --model qwen          # Download only Qwen
python download-models.py --model sensevoice    # Optional, review its terms first
python download-models.py --check-only          # Verify local files without network access
```

Use **… → Speech engine** to switch between installed engines for this session. The menu only enables engines with the expected files. To select SenseVoice for a build, first read its [model terms](licenses/FunASR-model.txt), then set `TINGDESK_ASR=sensevoice` before building. For example, run `TINGDESK_ASR=sensevoice bash build.sh` on Linux. A frozen build records the choice in `speech-engine.txt`. The environment variable takes precedence at launch. There is no automatic fallback to another engine.

For an already built app, put optional files in the **runtime** model directory shown by `--check`. For a Linux source build, use `python download-models.py --model sensevoice --dir dist/TingDesk/models`. A rebuild may replace generated directories. Keep recordings and personal files elsewhere.

To reuse the models on another machine, copy the entire `models/` folder and run the local check. Set `TINGDESK_MODELS` to an absolute path to share a model directory across builds and runs. The `--dir` option changes the destination for a single download command.

Speech model files come from pinned Hugging Face revisions. Qwen comes from ModelScope with a pinned Hugging Face fallback. Use `HF_ENDPOINT` or `--endpoint` for a trusted Hugging Face-compatible HTTPS mirror. Setting `HF_HUB_OFFLINE=1` disables model downloads. A fresh source build may still need internet access for Python packages and llama.cpp.

## Troubleshooting

| Symptom | What to try |
| --- | --- |
| The text demo works but dictation fails | Check microphone permission and the default input device. On Linux, check that `parecord` is available and the PulseAudio-compatible service is running. |
| Text stays in TingDesk | Check **Auto-insert**. Click the text field, then **Insert**. Check Fcitx5 on Linux or Accessibility permission on macOS. Use the copy icon if needed. |
| A model is missing or damaged | Run `python download-models.py --check-only`, then `python download-models.py` to repair missing or invalid files. |
| Linux reports a GLIBC or GLIBCXX error | Build from source on the target system with `bash build.sh`. The launcher prefers the local build. |

## Privacy and accuracy

TingDesk processes audio locally. The bar retains the last result in memory. When Auto-insert is enabled, Fcitx5 can show partial text to your destination app before you finish. Other apps and clipboard managers may retain text. Turn off automatic insertion to review privately. Avoid sensitive fields. Check names, dates, amounts and negations before sending. Read the [privacy guide](PRIVACY.md) or choose **… → Privacy and licenses**.

## Tests and licenses

With the build environment active, run `python -m unittest discover -s tests -v`. After building the native engine and preparing Qwen, run `python tests/ui_smoke.py`. Linux developers with the required desktop tools can run `bash tests/linux-e2e.sh --text` for a microphone-free insertion test. The [test report](TESTED.md) lists the scope and limitations.

The [MIT license](LICENSE) covers original TingDesk materials. See [third-party notices](NOTICE.md), [source and library replacement instructions](LGPL.md) and the license files before using optional models or sharing a build. Local builds generate `RUNTIME.json`. The manual CI workflow checks the source and builds locally on its runners without publishing binary artifacts.
