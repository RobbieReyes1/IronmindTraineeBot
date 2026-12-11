@echo off
chcp 65001 >nul
REM จำลองแชต onboarding โดยไม่ต้องต่อ LINE
cd /d "%~dp0"
call .venv\Scripts\activate
python test_onboarding.py
pause
