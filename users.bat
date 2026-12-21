@echo off
rem Who may sign in: users.bat add NAME | passwd NAME | remove NAME | list
cd /d "%~dp0"
".venv\Scripts\python.exe" app\manage_users.py %*
