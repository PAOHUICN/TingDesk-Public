# TingDesk 1.3.0 · third-party notices

The [MIT license](LICENSE) covers the original TingDesk code, scripts, documentation and original project artwork. Third-party names, models, runtimes, fonts supplied by the OS, converted assets and license texts remain subject to their respective terms. The project is independent of the organizations below. No endorsement or trademark permission is claimed.

The Git snapshot contains application source and notices. Models are separate downloads. A local build copies the selected speech engine and Qwen. No demonstration recording or voice profile is required.

## Model credits

| Asset | Source and attribution | Terms and handling |
| --- | --- | --- |
| Whisper Base multilingual, default | [OpenAI Whisper](https://github.com/openai/whisper#license), © 2022 OpenAI. [INT8 ONNX conversion and token file by csukuangfj](https://huggingface.co/csukuangfj/sherpa-onnx-whisper-base/tree/bb53ee204431c90d314c1cc08d28d23e5b7927cc) | [Upstream MIT notice](licenses/whisper.txt). Files are used as published by the converter. Review the conversion repository when redistributing. |
| Qwen2.5-1.5B-Instruct-GGUF, Q4_K_M | [Qwen team, Alibaba Cloud](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) and [ModelScope](https://modelscope.cn/models/Qwen/Qwen2.5-1.5B-Instruct-GGUF) | [Apache 2.0](licenses/Qwen.txt). The downloaded file is renamed to `q.gguf` without changing its contents. |
| SenseVoiceSmall, optional | Alibaba Group, [FunAudioLLM / FunASR](https://huggingface.co/FunAudioLLM/SenseVoiceSmall). [INT8 conversion and vocabulary by csukuangfj](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tree/2365baeacb507f821a0c8120fcee3d484dba7a07) | [FunASR Model Open Source License Agreement](licenses/FunASR-model.txt), [upstream](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE). Review before opting in. No confirmation of commercial authorization has been obtained. Only `model.int8.onnx` and `tokens.txt` are requested. |

`tingdesk/assets.py` pins the file sizes, SHA-256 hashes and Hugging Face revisions. `tingdesk/download.py` lists the extra Qwen endpoint. Selection, installation and integrity checks are documented in the [README](README.md#model-downloads).

## Code and runtime

| Component | License and source |
| --- | --- |
| llama.cpp and ggml, statically linked into the local text helper | [b8681](https://github.com/ggml-org/llama.cpp/tree/b8681), [MIT](licenses/llama.cpp.txt). See `native/CMakeLists.txt` for build options and the archive hash. |
| sherpa-onnx and sherpa-onnx-core 2.0.4 | [k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [Apache 2.0](licenses/sherpa-onnx/licenses/LICENSE) |
| ONNX Runtime, 1.28.2 in the reviewed Linux build | [Microsoft](https://github.com/microsoft/onnxruntime/tree/v1.28.2), [MIT](licenses/onnxruntime.txt) and [third-party notices](licenses/onnxruntime-ThirdPartyNotices.txt) |
| Qt, PySide6 Essentials and Shiboken 6.12.1 | [Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html), [LGPL 3](licenses/LGPL-3), [GPL 3](licenses/GPL-3), [source and replacement guide](LGPL.md). See the individual modules for embedded third-party notices. |
| ALSA lib 1.2.12 in the Linux speech wheel | ALSA project, Jaroslav Kysela and contributors. [LGPL 2.1](licenses/LGPL-2.1), [source](https://www.alsa-project.org/files/pub/lib/alsa-lib-1.2.12.tar.bz2). The [Ubuntu notice](licenses/linux-libraries/libasound2t64.txt) also documents system packaging. |
| Python and scientific runtime | [CPython](licenses/python.txt), [NumPy and bundled libraries](licenses/numpy/licenses/LICENSE.txt), [ICU](licenses/ICU-73.txt), [CFFI](licenses/cffi/licenses/LICENSE), [pycparser](licenses/pycparser/licenses/LICENSE) |
| Audio I/O | [python-sounddevice](licenses/sounddevice/licenses/LICENSE), [PortAudio](licenses/portaudio.txt). Linux can run the host's `parecord`. |
| Packaging and desktop integration | [PyInstaller and bootloader exception](licenses/pyinstaller/licenses/COPYING.txt). The optional Linux bridge builds against [Fcitx5](https://github.com/fcitx/fcitx5) supplied by the host. Linux system notices are under `licenses/linux-libraries/`. |

A frozen build writes `RUNTIME.json` with file hashes, build package versions and matching Debian source packages where available. Wheel-supplied SPDX records are copied into `licenses/wheel-inventories/` when available. Each record describes its original wheel, which may contain more components than the frozen build. Build tools, host libraries and wheel contents differ between systems. Before sharing a binary, check the actual inventory, third-party notices, source availability and the [distribution checklist](LGPL.md).

## 中文摘要

MIT 许可只适用于本项目原创材料。模型、运行库及其第三方组件保留各自许可。默认使用 Whisper Base 和 Qwen2.5，SenseVoiceSmall 仅供手动选择，未确认其商用授权。源码仓库没有模型权重或演示录音。对外分发编译包前，请按实际平台核实许可、署名、对应源码及动态库替换条件。
