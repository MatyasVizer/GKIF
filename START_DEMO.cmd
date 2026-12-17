@echo off
setlocal
cd /d "%~dp0"
python --version
if errorlevel 1 (
  echo Python 3.11 or newer is required. Install an approved Python distribution and add it to PATH.
  pause
  exit /b 1
)
python examples\prepare_review_demo.py --state .gkif-adaptive-demo
if errorlevel 1 (
  echo Demo failed. Inspect the error above.
  pause
  exit /b 1
)
python gkif_server.py workbench --state .gkif-adaptive-demo --kb examples\adaptive_kb
endlocal
