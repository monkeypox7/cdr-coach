@echo off
rem Live mode on a Windows PC: the app listens on this computer only (127.0.0.1:8501). Tailscale Funnel is the only way in
rem from outside, and the sign-in page stays on. See docs/DEPLOY-PC.md.
cd /d "%~dp0..\ui_next"
"..\.venv\Scripts\python.exe" -m streamlit run app.py --server.headless true --server.address 127.0.0.1 --server.port 8501 --server.runOnSave false
