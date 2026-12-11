@echo off
chcp 65001 >nul
REM Commit all changes and push to GitHub -> Vercel deploys automatically
cd /d "%~dp0"
git config core.fileMode false
git add -A
git status --short
set /p MSG=Commit message: 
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
