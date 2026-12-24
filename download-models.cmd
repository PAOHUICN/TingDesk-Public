@echo off
setlocal
set PYTHONUTF8=1
if exist "%~dp0.venv\Scripts\python.exe" (
  "%~dp0.venv\Scripts\python.exe" "%~dp0download-models.py" %*
) else (
  where py >nul 2>&1
  if errorlevel 1 (
    python "%~dp0download-models.py" %*
  ) else (
    py -3 "%~dp0download-models.py" %*
  )
)
if errorlevel 1 (
  if not defined CI pause
  exit /b 1
)
exit /b 0
