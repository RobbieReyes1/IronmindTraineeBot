@echo off
chcp 65001 >nul
REM ติดตั้งครั้งแรก: สร้าง .venv และลง package
cd /d "%~dp0"
python -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist token.env copy token.env.example token.env
echo.
echo Done! Open token.env and fill in LINE token / secret
pause
