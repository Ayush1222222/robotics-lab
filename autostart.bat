@echo off
REM One-time: makes the robotics lab start (minimized) every time you log in, and starts it now.
REM No admin rights needed. To undo: delete robotics-lab.bat from the Startup folder
REM (Win+R, type shell:startup, Enter).
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
(
  echo @echo off
  echo start "robotics-lab" /min "%~dp0run-lab.bat"
) > "%STARTUP%\robotics-lab.bat"
start "robotics-lab" /min "%~dp0run-lab.bat"
echo.
echo Robotics lab is running (minimized window) and will auto-start at every login.
echo Check progress anytime: D:\Robotics-Notes\STATUS.md
echo Videos appear in:       D:\Robotics-Notes\videos
pause
