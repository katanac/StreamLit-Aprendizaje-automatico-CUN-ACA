@echo off
cd /d "%~dp0"
set PY=python
if exist ".venv\Scripts\python.exe" set PY=.venv\Scripts\python.exe
if exist "venv\Scripts\python.exe" set PY=venv\Scripts\python.exe
"%PY%" -c "import streamlit, plotly" 2>nul || "%PY%" -m pip install -r requirements.txt -r requirements_dashboard.txt
"%PY%" -m streamlit run app_dashboard.py --theme.base dark --theme.primaryColor "#8b5cf6" --theme.backgroundColor "#050a18" --theme.secondaryBackgroundColor "#0c142a"
pause
