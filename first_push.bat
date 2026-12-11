@echo off
chcp 65001 >nul
REM Push ครั้งแรกขึ้น GitHub repo IronmindTraineeBot (รันครั้งเดียว)
cd /d "%~dp0"
if exist .git (
  echo This folder is already a git repo. Use push_update.bat instead.
  pause
  exit /b
)
git init
git branch -M main
git add -A
git ls-files --cached | findstr /i /r "token\.env$" >nul
if not errorlevel 1 (
  echo STOP: token.env would be uploaded. Aborting.
  pause
  exit /b 1
)
git status --short
git commit -m "Onboarding v1"
git remote add origin https://github.com/RobbieReyes1/IronmindTraineeBot.git
git push -u origin main
if errorlevel 1 (
  echo.
  echo Push failed - see the error above.
) else (
  echo.
  echo Pushed to GitHub!
)
pause
