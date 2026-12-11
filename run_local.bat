@echo off
chcp 65001 >nul
REM รันบอทบนเครื่อง (ต้องมี token.env) แล้วเปิด cloudflared อีกหน้าต่าง
cd /d "%~dp0"
call .venv\Scripts\activate
uvicorn bot:app --port 8000 --reload
pause
