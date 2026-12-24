# -*- mode: python ; coding: utf-8 -*-
import sys, os
from pathlib import Path
from PyInstaller.utils.hooks import collect_dynamic_libs, collect_data_files
project=Path(SPECPATH)
win=sys.platform=='win32'
mac=sys.platform=='darwin'
engine=project/'build/native/bin'/('ting-llm.exe' if win else 'ting-llm')
native=[(str(engine),'.')]
if mac:native.append((str(engine.with_name('ting-macos.dylib')),'.'))
native+=collect_dynamic_libs('sherpa_onnx')
# The Linux wheels use private, hashed ALSA library names.
for lib in Path(sys.prefix).glob('lib/python*/site-packages/sherpa_onnx.libs/*.so*'):
    native.append((str(lib),'sherpa_onnx.libs'))
data=[]
a=Analysis(['app.py'],pathex=[str(project)],binaries=native,datas=data,
           hiddenimports=['sherpa_onnx.lib._sherpa_onnx','_cffi_backend'],
           excludes=['tkinter','IPython','matplotlib','pytest','PyQt6','readline'],noarchive=False)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name='TingDesk',debug=False,
        strip=False,upx=False,console=not (mac or win),
        icon=str(project/'tools/app.ico') if win else None)
coll=COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name='TingDesk')
if mac:
    app=BUNDLE(coll,name='TingDesk.app',icon=str(project/'tools/app.icns'),
       bundle_identifier='local.tingdesk.desktop',
       info_plist={'NSMicrophoneUsageDescription':'TingDesk uses your microphone for offline speech recognition when you start dictation.',
                   'NSHighResolutionCapable':True,'CFBundleShortVersionString':'1.3.0',
                   'CFBundleVersion':'1.3.0'})
