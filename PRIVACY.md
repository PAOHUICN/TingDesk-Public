# TingDesk privacy guide

Version 1.3.0 · [中文说明](#中文说明)

## When data leaves the bar

- Dictate and Translate capture the default microphone after a button, keyboard shortcut or local command starts a session. The limit is 60 seconds. Done finishes the session. Cancel discards the attempt. Starting in the tray by itself does not open the microphone.
- **Auto-insert is on by default.** On Linux with the Fcitx5 bridge, the input method and destination can see drafts before you finish. The final text goes to the focused application. On Windows and macOS, the app attempts to type the final text through system APIs. Focus and protected-field detection vary by application. Avoid password fields, terminals and sensitive forms.
- Turn off **Auto-insert** before recording to review locally. **Insert** targets the field you select. **Copy** puts the displayed text on the system clipboard. Clipboard managers, input methods, accessibility tools, screen capture, cloud sync and destination apps can retain or transmit data independently. Cancel or Clear cannot recall text already shared.
- **Try text translation** uses a fixed written sentence. **Test local WAV…** reads a file you select and have permission to process. Both keep results in the panel until you choose Insert or Copy. The file chooser or OS may remember recent paths. The original file stays where you put it.

## On this device

Recognition, polishing and translation run locally. The audio buffer and current result are held in process memory. TingDesk has no recording archive, transcript database, voice enrollment, in-app analytics or cloud inference. The native text engine receives text over a local process pipe. The desktop instance also accepts commands via local IPC. Other programs in your desktop session may be able to start dictation or request insertion. Use a trusted account and lock it when away.

Clear the last result with the trash button, start another session or quit. Hiding the bar leaves the result available. These actions do not guarantee secure erasure of memory, OS swap or crash dumps. Clear your clipboard history separately. The app remembers Auto-insert and Icons only in Qt settings for TingDesk. Engine selection from the menu lasts for the session. The model files, session lock, optional desktop entries and installed plugin are separate from your speech. To remove integration, follow the [Linux instructions](README.md#linux-desktop-integration). Quit before removing the app, its models or its preferences.

## Network and testing

Build tools may contact Python package services, GitHub, Hugging Face, ModelScope, configured mirrors and their download servers. A model request reveals normal connection metadata such as the IP address and requested model to those services. The downloader does not send your recordings or results. Select only trusted mirrors. Set `HF_HUB_OFFLINE=1` to prevent model downloads. This does not block other build dependencies. Normal dictation requires no network or account. `--self-test --report FILE` writes only synthetic test results or diagnostic errors to a path you specify. Review any diagnostics for local paths before sharing.

Grant microphone access only if needed and macOS Accessibility only for insertion. Obtain permission from people you record. For a privacy issue, contact the maintainer through your repository or distribution channel with a minimal description. Omit real recordings and sensitive text.

## 中文说明

- 点击听写、翻译、使用快捷键或收到本地启动指令后才会开始录音，每次最长 60 秒。托盘待机不会录音。同一桌面会话里的程序可能发送控制指令。
- 默认开启自动写入。Linux 的 Fcitx5 可能在结束前将草稿提供给输入框。敏感内容请先关闭 **Auto-insert**，避免在密码框、终端等位置使用。选中文字演示或本地 WAV 测试不会开麦或自动写入，文件选择器可能记住路径。
- 语音和文字在本机处理。程序不保存录音、音色或听写历史。隐藏听写条仍会保留本次结果，可用垃圾桶清空或退出。系统、剪贴板、输入法和目标应用可能另行留存或同步内容。取消不能撤回已共享的文字。
- 程序记住自动写入和纯图标选项。安装依赖和下载模型需要访问外部服务，对方可看到 IP 地址、请求的模型等信息。请只处理已获许可的录音。通过获得本软件的渠道联系维护者时，请勿附带私人录音或敏感文本。
