@echo off
cd /d "%~dp0ui_next"
"..\.venv\Scripts\python.exe" -m streamlit run app.py
