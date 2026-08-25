@echo off
cd /d %~dp0
if not exist .venv (
  py -m venv .venv
)
call .venv\Scripts\activate
python -m pip install -r requirements.txt
set TKD_COOKIE_SECURE=0
python reset_admin_password.py
pause
