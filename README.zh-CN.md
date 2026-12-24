# 听写台 TingDesk 1.3.0

[English](README.md) · 简体中文

中文实时听写、自动润色、说中文输出英文。语音识别默认使用 Whisper Base，文本由 Qwen2.5 1.5B 在本机 CPU 处理。单次最长 60 秒。第一次试用时，点「… → Try text translation」可翻译内置原创文字。要测试识别，请点「… → Test local WAV…」并选择有权使用的 16 kHz、单声道、PCM16 WAV 文件，长度不超过 60 秒。两种测试均不开麦，不自动写入外部输入框。

![听写条](tools/bar.png)

## 使用迷你听写条

界面已改为英文。听写条默认置顶，大小为 232 × 38 个逻辑像素。拖动左侧六个点可以移动，双击可回到屏幕底部居中位置。勾选「… → Icons only」可缩为 132 × 38 的纯图标模式。

![纯图标听写条](tools/icons.png)

1. 将光标放进文档或聊天输入框。Linux 需要启用下文的 Fcitx5 语音桥。
2. 点 **Dictate**（麦克风）开始中文听写，或点 **Translate**（翻译图标）说中文、输出英文。保持原输入框的焦点。
3. 点 **Done**（红色方块）完成，点 **×** 取消。润色时点 **Skip** 会保留原话。默认勾选 **Auto-insert**，完成后直接写到光标处，不占用剪贴板，也不会按回车。取消勾选可先核对再写入。两个菜单选项都会记住。
4. 点向上箭头展开上次结果，点 **Original** 查看原文，点 **Result** 返回结果。点击文字即可编辑。点一下目标输入框，再点听写条上的 **Insert**，可写入正在查看的版本。遇到多行文字、制表符或不兼容的输入框，请用双页图标复制。
5. 切换输入框、自动写入失败或翻译失败时，在结果区核对保留的文字。点向下箭头收起并保留编辑，点垃圾桶或开始下一轮听写会清空上一段。空闲时点减号可隐藏到托盘或最小化，点「… → Quit TingDesk」退出。

![中文文字翻译结果](tools/preview.png)

## 从源码开始

准备好所在平台的 Python 和 C++ 构建工具后，在项目根目录选择一条命令即可。**正常构建会下载缺少的模型、校验、打包并完成语音引擎初始化、文字翻译和润色自检。** 已通过 SHA-256 校验的模型直接复用。无需注册模型账号或配置 API 密钥。

| 平台 | 一步构建 | 只准备模型，可选 |
| --- | --- | --- |
| Linux | `bash build.sh` | `bash download-models.sh` |
| Windows x64 | 双击 `build-windows.cmd` | 双击 `download-models.cmd` |
| macOS | `bash build-mac.command` | `bash download-models.sh` |

### 模型下载与离线复用

单独准备模型只需 Python 3.12 至 3.14 的标准库，无需先安装图形界面或编译器。Linux 和 macOS 可将以下命令中的 `python` 换成 `python3`，Windows 可换成 `py -3.12`。

```bash
python download-models.py                     # 默认准备 Whisper 和千问
python download-models.py --model whisper     # 只下载 Whisper
python download-models.py --model qwen        # 仅润色和中译英模型
python download-models.py --model sensevoice  # 可选，使用前请先阅读许可
python download-models.py --check-only        # 只做本地完整性检查
```

| 文件 | 用途 | 默认来源 |
| --- | --- | --- |
| `models/q.gguf` | Qwen2.5 1.5B Instruct，Q4_K_M 量化。负责中文润色、中文转英文 | [魔搭 Qwen 仓库](https://modelscope.cn/models/Qwen/Qwen2.5-1.5B-Instruct-GGUF)，备用源为 Hugging Face |
| `base-encoder.int8.onnx`、`base-decoder.int8.onnx` 和 `base-tokens.txt` | 默认 Whisper Base 中文语音识别 | Hugging Face 的固定版本 |
| `model.int8.onnx` 和 `tokens.txt` | 可选 SenseVoiceSmall 中文语音识别 | Hugging Face 的固定版本 |

打包时只复制所选语音引擎和千问。默认共约 1.28 GB，不含录音。使用可选引擎前请阅读 [SenseVoice 模型条款](licenses/FunASR-model.txt)，本项目未确认其商用授权。Linux 可用 `TINGDESK_ASR=sensevoice bash build.sh` 构建该版本。启动时可用环境变量 `TINGDESK_ASR` 覆盖打包时记录在 `speech-engine.txt` 中的选择，取值为 `whisper` 或 `sensevoice`。

若已安装两套语音模型，点「… → Speech engine」可切换本次会话的引擎，程序不会自行下载。已编译的程序请按 `--check` 显示的目录放入模型。例如，Linux 源码构建后可执行 `python download-models.py --model sensevoice --dir dist/TingDesk/models`。重新构建可能覆盖生成目录，请将个人资料放在其他位置。

下载中断后重新运行原命令会尝试续传。服务器不支持续传时从头下载该文件。网络异常会重试。每份文件必须符合固定长度和 SHA-256，校验通过后才会替换原文件。已有的异常文件会保留为 `.bak` 或带编号的备份。请避免同时运行两个指向同一目录的下载任务。

- 模型默认存放在项目的 `models/`，不会提交到 Git。可把整个目录复制给另一台电脑，在同一位置放好后运行 `python download-models.py --check-only`。校验失败会返回非零退出码。
- 用 `--dir` 临时指定下载目录。若需构建和启动也使用该目录，请将 `TINGDESK_MODELS` 设为该目录的绝对路径。
- 若需使用可信的 Hugging Face 兼容镜像，可设置 `HF_ENDPOINT` 或给下载脚本传入 `--endpoint` 和 HTTPS 根地址。指定后只请求该站提供的模型地址，校验标准不变。
- 设置 `HF_HUB_OFFLINE=1` 后，模型准备步骤只做本地校验。源码构建仍需准备 Python 依赖、工具链和 llama.cpp 源码。普通听写、润色和翻译均在本地运行，不会触发模型下载。

## 版本升级


退出旧的 TingDesk，解压到一个新目录，先运行自检。旧包可保留用于回退。若曾在旧目录安装桌面集成，请在新目录重新执行集成脚本。它会更新自己创建的菜单、插件路径和已有登录项。检查无误再移走旧目录。早期 localvoice 语音服务不受本次升级影响。

## 先选你的系统

| 平台 | 完整包解压后的第一步 | 已验证范围 |
| --- | --- | --- |
| Linux x86_64 | 在解压目录运行 `bash start-linux.sh`，点击「… → Try text translation」 | Ubuntu 26.04.1、KDE Wayland、Fcitx 5.1.19，隔离桌面文字写入测试 |
| Windows x64 | 安装 Python 3.12 x64 和 Visual Studio 2022 C++ 构建工具，双击 `build-windows.cmd` | 提供源代码和本机构建脚本，未在 Windows 实机编译或试用 |
| macOS 14 及以上 | 准备 Python 3.12 和 Xcode 命令行工具，运行 `bash build-mac.command` | 提供源代码和本机构建脚本，未在 Mac 实机编译或试用 |

完整包只包含 Linux 预编译程序。请将整个 ZIP 解压到可写入、可执行的本地文件夹，避免在压缩包中直接启动。模型可供三平台复用。源码精简包不含模型、Linux 二进制及 llama.cpp 源码归档，会在构建时下载并校验。两种包构建时都需要安装 Python 依赖。若要离线部署到多台相似设备，在同平台联网构建一次，再复制下文列出的完整成品目录。

建议至少 8 GB 内存，编译时预留 8 GB 可用空间。x86_64 构建面向支持 AVX2、FMA、F16C 的 CPU。Apple 芯片请使用原生 arm64 的 Python 和工具链。Windows ARM 和 32 位系统没有对应构建方案。

## 听写操作

先把光标放进目标文档。按下并松开快捷键，再开始说话。不要持续按住。听写时保持光标在原输入位置，结束后检查最终结果。点击听写条上的按钮也可直接写入。关闭「Auto-insert」后，结果会留在听写台内。

| 操作 | Linux KDE 集成后 | Windows | macOS |
| --- | --- | --- | --- |
| 开始中文听写，再按一次润色并完成 | Win + H | Ctrl + Alt + H | Control + Option + H |
| 说中文、输入英文，再按一次完成 | Win + J | Ctrl + Alt + J | Control + Option + J |
| 取消，不提交 | Win + Shift + H 或 J | Ctrl + Alt + Shift + H 或 J | Control + Option + Shift + H 或 J |

- 已用 H 开始，想临时改成英文，录音过程中按同组 J。中文润色开始后，再按 H 可跳过润色。
- 浮窗会显示中文和阶段性英文译文，英文可能比语音晚几秒。输入框支持程度因应用而异。只有 Linux Fcitx5 版本能在外部输入框中反复更新草稿，Windows 和 macOS 设计为浮窗预览、完成后一次写入。
- 可用「Original」对照结果，也可编辑、复制或清空。翻译失败时仅保留中文，不把中文误填进英文输入框。若输入位置发生变化，可核对内容后再指定输入框，点「Insert」写入。部分富文本编辑器可能不接受系统发送的文字。
- 界面每次只保留最近一段结果，开始新听写会清空上一段。系统托盘可用时，关闭主窗口会保留后台入口，退出请用托盘菜单。程序空闲时不录音，识别和润色模型按需加载，处理结束后释放。按键注册和主窗口可留在后台。
- 文本处理有数字、英文名称、部分否定词和相似度检查，仍可能听错、漏词或误译。金额、日期、专名及否定句请复核。应用本身不保存录音文件和听写历史，也不自动发送消息。操作系统剪贴板历史、目标软件和输入法可能另行保存内容。请勿在密码框或敏感字段中使用。

## Linux 快速部署

在稳定的目录中执行，不要用 root 运行桌面程序。

```bash
bash start-linux.sh --check
bash start-linux.sh --self-test
bash start-linux.sh
```

`--check` 核对当前所选模型的 SHA-256 并检查推理程序。`--self-test` 初始化语音识别引擎、翻译内置文字并测试中文去重润色。它不会打开麦克风，也不验证实际语音识别率。

本次 Linux 预编译版未内置 PortAudio，本机推荐安装并使用 `pulseaudio-utils`。Linux 录音优先使用 `parecord`，支持有 PulseAudio 兼容服务的 PipeWire。若缺少它，请在 Debian 或 Ubuntu 安装 `pulseaudio-utils`，也可安装 `libportaudio2` 作为备用。精简桌面可能还需要 `libxcb-cursor0`、`libxkbcommon-x11-0`、`libegl1` 和中文字体。较早的 glibc、不同 CPU 或 Qt 不兼容时请在目标系统重新构建。

### 菜单、快捷键及开机登录

在新电脑选好 Fcitx5 作为系统输入法后，先试用主窗口。要启用桌面集成，请从软件包根目录运行下列命令中的一种，再注销并重新登录。

```bash
bash linux/integrate.sh
# 或者在添加集成的同时启用登录后驻留托盘
bash linux/integrate.sh --autostart
```

脚本只在当前账户创建菜单、KDE 快捷键和可用的 Fcitx5 扩展配置，指向解压目录。没有 Fcitx5 时仍可在窗口中听写和复制。原电脑上先前安装的 localvoice 插件和快捷键会保留，避免重复录音。若显示旧版占用，请先用新版按钮试用。只有准备切换时，才在系统快捷键设置中解除旧绑定并将下表命令绑定到新版。不要同时启动两套听写。

其他 Linux 桌面可在键盘设置中自行添加以下命令，把路径换成实际绝对路径。即使没有托盘，仍可用主窗口。

| 参数 | 作用 |
| --- | --- |
| `/path/to/TingDesk/linux-x86_64/TingDesk --zh` | 中文开始或结束 |
| `/path/to/TingDesk/linux-x86_64/TingDesk --en` | 中译英开始或结束 |
| `/path/to/TingDesk/linux-x86_64/TingDesk --cancel` | 取消 |
| `/path/to/TingDesk/linux-x86_64/TingDesk --insert` | 将运行中实例的当前结果插入已选输入框 |
| `/path/to/TingDesk/linux-x86_64/TingDesk --tray` | 登录后启动，不录音 |

若要移除桌面集成，先在托盘退出，再执行 `bash linux/integrate.sh --remove`，重新登录后即可移动或删除目录。只删除带本包标记的配置，不删除原有 localvoice。重新编译后，启动脚本和集成脚本优先使用完整的本机构建目录。也可通过 `TINGDESK_EXE="$PWD/dist/TingDesk/TingDesk" bash linux/integrate.sh` 指向新版本。Fcitx5 ABI 不匹配或使用精简包时，请先执行下方插件编译步骤。

## 在目标平台构建

建议使用 64 位 CPython 3.12。在已安装 Python 3.12、3.13 或 3.14 的环境里也可手动调用 `tools/build.py`。各平台独立构建，不能把 Linux 可执行文件改后缀当成 Windows 或 Mac 应用。重新构建会更新 build/ 和 dist/，请勿将个人文件保存在生成目录中。

### Windows 11 x64

1. 安装 CPython 3.12 x64，保留 Python Launcher。安装 Visual Studio 2022 Build Tools，选中「使用 C++ 的桌面开发」、MSVC v143 和 Windows SDK。建议解压到较短路径，例如 `C:\TingDesk`。
2. 双击 `build-windows.cmd`，也可在 PowerShell 运行 `.\build-windows.cmd`。若系统没有 py 启动器，可以直接用 Python 3.12 建立虚拟环境，按下方手工构建步骤执行。
3. 构建成功后启动 `dist\TingDesk\TingDesk.exe`。部署时复制整个 `dist\TingDesk`，其中包含模型、动态库和推理程序。若提示缺少运行库，请安装 Microsoft Visual C++ 2015–2022 x64 Redistributable。
4. 在系统隐私设置中允许桌面应用使用麦克风。先用记事本测试快捷键。普通应用不能保证向提权窗口、游戏或自绘输入框写入，遇到问题请手动复制。要登录后启用，可将程序快捷方式放入 `shell:startup`，在目标路径后加空格和 `--tray`。移除该快捷方式即可取消。

### macOS

1. 安装 Xcode 命令行工具和 Python 3.12。在终端进入解压目录，运行 `bash build-mac.command`。首次构建需要联网获取 Python 依赖。
2. 成品是 `dist/TingDesk.app` 和与其同级的 `dist/models/`。复制或移动时将二者放在同一目录，同时保留 speech-engine.txt、文档和许可文件。只移动 .app 会找不到模型。建议本机编译后启动。
3. 首次听写要允许麦克风。需要自动写入时，在「系统设置 → 隐私与安全性 → 辅助功能」中允许 TingDesk，重新打开应用。未授权时可在应用中复制结果。若某个控件不支持写入选中文本，也请手动复制。全局快捷键请先在「文本编辑」中测试，若与其他功能冲突，可使用窗口按钮。
4. 登录启动可在系统的「登录项」中添加应用。构建脚本没有使用开发者证书签名或 Apple 公证，跨机器分发需要自行签名并完成相应验证。

### Linux 源码构建

准备 Python 3.12–3.14、venv、C/C++ 编译工具和桌面运行依赖。以 Ubuntu 为例，基础开发包为 `build-essential python3-venv python3-pip`。请在项目目录执行以下命令。

```bash
bash build.sh
dist/TingDesk/TingDesk --self-test
dist/TingDesk/TingDesk
```

复制部署时连同 `dist/TingDesk/`、`linux/`、`tools/app.png` 一起保留相对目录。若要编译 Fcitx5 插件，另需 `pkg-config libfcitx5core-dev libfcitx5config-dev libfcitx5utils-dev libxkbcommon-dev`，推荐 5.1 系列。执行 `bash linux/build-fcitx.sh` 后运行集成脚本。不同发行版包名及 ABI 可能不同。

### 手工构建与自动化

在激活的虚拟环境执行。Windows 使用 Visual Studio 2022，其他平台使用 Ninja。模型下载发生在构建、运行下载脚本或调用 `--fetch` 时。

```bash
python -m pip install --only-binary=:all: -r requirements-build.txt
python tools/build.py
python -m unittest discover -s tests
python tests/ui_smoke.py
```

- `python tools/build.py --source-only` 编译推理程序后停止，可用 `python app.py` 运行。使用 `--skip-models` 可跳过模型复制和自检，需设置 `TINGDESK_MODELS` 或自行部署模型。可设置环境变量 `BUILD_JOBS=2` 减少编译内存占用。
- `python app.py --fetch` 下载或校验模型。也可把完整包的 models 放在项目根目录，或指定 `TINGDESK_MODELS` 为绝对目录。若模型校验失败，下载成功后原文件会先保留为 .bak。构建时会校验 vendor 中的 llama.cpp 归档，精简包则由 CMake 取回固定版本。
- `.github/workflows/build.yml` 提供手动触发的 GitHub Actions 三平台构建。源码已忽略大模型、vendor 及本地构建产物。工作流只检查源码和构建结果，不上传模型、录音或编译包。
- `dist/` 内 PyInstaller 导出的应用可用 `--self-test --report 文件路径` 写入自检报告。自检只使用固定文字并初始化语音引擎。Windows GUI 程序不依赖控制台输出，查看报告即可。

单元与界面回归用例可在已装依赖的源码目录运行，命令为 `python -m unittest discover -s tests -v`。无需启动真实录音。`python tests/ui_smoke.py` 需要源码构建出的推理程序和模型。

## 维护与排错

| 位置 | 用途 |
| --- | --- |
| tingdesk/speech.py | 默认麦克风、音频缓冲、流式草稿、停止和取消 |
| tingdesk/language.py | 中文润色、中译英、超时和文本检查 |
| tingdesk/desktop.py、compact.py | 迷你听写条、实时浮窗、托盘、原文对照和单实例命令 |
| tingdesk/platforms.py、windows.py | Fcitx5 通信、Windows 快捷键与文字写入 |
| native/ | llama.cpp 本地推理助手、macOS 热键和辅助功能桥 |
| linux/ | Fcitx5 插件源码、KDE 集成及卸载脚本 |
| tingdesk/download.py | 模型来源、断点续传、校验、重试和离线检查 |
| tingdesk/assets.py | 固定模型路径、长度和 SHA-256 |

本机预编译目录保留 `linux-x86_64/models/` 或同级 `models/`。请保持目录结构，运行 `bash start-linux.sh --check` 检查。若出现 GLIBC 或 GLIBCXX 版本错误，请在目标系统从源码构建。长句可分段输入，以减少预览延迟。

请阅读[隐私说明](PRIVACY.md)、[项目许可](LICENSE)、[第三方声明](NOTICE.md)、[动态库替换与源码说明](LGPL.md)和[测试范围](TESTED.md)。构建时生成 `RUNTIME.json` 记录实际文件校验值和组件版本。
