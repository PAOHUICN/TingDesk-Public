# Library replacement and source availability

TingDesk uses replaceable shared libraries. Qt, PySide6 and Shiboken are used under [LGPL v3](licenses/LGPL-3) together with [GPL v3](licenses/GPL-3). The Linux speech wheel includes ALSA under [LGPL v2.1](licenses/LGPL-2.1). These licenses permit modification and replacement under their terms. TingDesk imposes no restriction on reverse engineering for debugging modifications to these libraries.

## Find and replace a library

1. Quit TingDesk, including its tray process. Keep a copy of the working build. In the directory containing `RUNTIME.json`, look up the library under `runtime_sha256` and any associated links. On Linux and Windows, look inside `_internal/PySide6`, `_internal/shiboken6` and the speech wheel's library directories. On macOS inspect `TingDesk.app/Contents/Frameworks`. Keep relative links intact.
2. Build an ABI-compatible replacement for your operating system, architecture and Python version. Preserve the filename, SONAME or install name, required exports and plugin layout. The ALSA file can have a hashed filename. Use the same name for your replacement. Replace the file in a writable copy or install the rebuilt packages in a build environment and run `python tools/build.py` there. Re-sign a modified macOS bundle as appropriate for your own machine.
3. Run `--self-test`, open the bar and test your changes. The runtime inventory is informational. It does not enforce a library signature or block modified libraries. The weights have independent integrity checks. If you need a different ABI, rebuild the application and bindings together. Source build details are in [README](README.md) and `TingDesk.spec`.

## Sources for the reviewed Linux configuration

Use the filenames in [SOURCES.sha256](SOURCES.sha256) to retrieve the listed upstream sources. The repository includes checksums. The upstream archives are separate from the application source.

- [Qt 6.12.1 modules](https://download.qt.io/archive/qt/6.12/6.12.1/submodules/) include qtbase, qtimageformats, qtsvg, qtwayland and qttranslations. Retain each module's licenses, third-party notices, patches and build files.
- [Qt for Python 6.12.1](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/) provides pyside-setup including Shiboken.
- [ALSA lib 1.2.12](https://www.alsa-project.org/files/pub/lib/alsa-lib-1.2.12.tar.bz2) supplies the upstream ALSA source. Examine the speech wheel's build recipe for downstream changes.
- With the project source available, run `python tools/lgpl_sources.py DIRECTORY` to retrieve and verify these archives. Add `--check-only` for offline verification.
- For a matching entry in `debian_sources`, enable the corresponding distribution's source indexes and run `apt-get source 'package=version'` using the exact `source` value. Use the matching distribution archive if a version has rotated out. Other libraries require their own upstream and packaging records.

## Before distributing binaries

The included workflow tests builds without publishing them. An upstream tarball alone may omit distribution patches, wheel build options, third-party components or installation information. Check the inventory against the binaries on each platform. Identify all linked modules and embedded dependencies, including Qt plugins and system libraries copied by the bundler. Resolve missing notices, source packages and platform-specific terms.

Provide the applicable license texts, copyright notices and corresponding sources, including all changes, packaging recipes and necessary installation information. For downloads, make the matching materials available to recipients alongside the binaries and keep them available as required. Verify recipients can install and run modified libraries. Preserve the same rights in any downstream terms. Review [Qt's LGPL guidance](https://www.qt.io/development/open-source-lgpl-obligations) and the license texts before release. This guide and the checksums do not certify any binary for redistribution.

## 中文摘要

程序允许按许可替换共享库，并允许为调试库修改进行逆向工程。请先退出程序，按 `RUNTIME.json` 查找动态库，替换为 ABI 兼容版本后自检。对外分发时，需逐个平台核对实际二进制、补丁、打包脚本及第三方声明，向接收者提供对应源码和必要的安装资料。上游源码校验表只覆盖列出的组件。
