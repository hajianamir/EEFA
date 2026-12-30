@echo off
setlocal
cd /d "%~dp0"
echo [EEFA] Stopping EEFA processes on ports 3000 and 8000...
for %%P in (3000 8000) do (
  for /f "tokens=5" %%a in ('netstat -ano ^| findstr LISTENING ^| findstr ":%%P "') do (
    echo Stopping PID %%a on port %%P
    taskkill /F /PID %%a >nul 2>&1
  )
)
echo [%date% %time%] EEFA stopped via stop.bat >> logs\bootstrap.log 2>nul
echo [EEFA] Stopped. Database and data files are preserved.
endlocal
