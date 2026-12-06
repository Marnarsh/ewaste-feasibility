@echo off
cd /d "%~dp0"
set "EWASTE_ALLOW_EDITS=1"
if not exist ".venv\Scripts\python.exe" (
  echo Run the setup commands in README.md first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run dashboard.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
