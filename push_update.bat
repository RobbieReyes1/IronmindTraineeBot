@echo off
chcp 65001 >nul
REM Commit + push ขึ้น GitHub -> Vercel deploy อัตโนมัติ
REM ข้อความ commit อ่านจาก commit_msg.txt (Claude เขียนให้ทุกครั้งที่แก้โค้ด)
cd /d "%~dp0"
git config core.fileMode false
git add -A
git status --short
set "MSG=update"
if exist commit_msg.txt set /p MSG=<commit_msg.txt
echo.
echo Commit message: %MSG%
git commit -m "%MSG%"
git push origin main
if errorlevel 1 (
  echo.
  echo Push failed - see the error above.
) else (
  echo.
  echo Pushed! Vercel will deploy in about 1 minute.
)
pause
