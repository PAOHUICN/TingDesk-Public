@echo off
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
py -3.12 -m venv .venv || goto failed
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.txt || goto failed
.venv\Scripts\python.exe tools\build.py %* || goto failed
echo Built: dist\TingDesk\TingDesk.exe
exit /b 0
:failed
echo Build failed. Ensure Python 3.12 x64 and Visual Studio 2022 C++ Build Tools are installed.
pause
exit /b 1
