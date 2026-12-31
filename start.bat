@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"
if not exist logs mkdir logs
set LOG=logs\bootstrap.log
echo [%date% %time%] EEFA bootstrap started > "%LOG%"

rem ---------- 1. Python 3.12+ ----------
py -3.12 --version >nul 2>&1 && set PYCMD=py -3.12
if not defined PYCMD py -3 --version >nul 2>&1 && set PYCMD=py -3
if not defined PYCMD python --version >nul 2>&1 && set PYCMD=python
if not defined PYCMD (
  echo [EEFA] Python not found - installing Python 3.12 via winget... 
  echo [%date% %time%] Installing Python 3.12 via winget >> "%LOG%"
  winget install --id Python.Python.3.12 -e --silent --accept-package-agreements --accept-source-agreements
  if errorlevel 1 (
    echo [EEFA] ERROR: Python installation failed. Install Python 3.12+ manually from https://www.python.org/downloads/ then re-run start.bat.
    echo [%date% %time%] ERROR Python install failed >> "%LOG%"
    pause & exit /b 1
  )
  set PYCMD=py -3.12
)
for /f "tokens=*" %%v in ('%PYCMD% --version 2^>^&1') do echo [EEFA] %%v
echo [%date% %time%] Python OK: !PYCMD! >> "%LOG%"
rem Enforce the pyproject floor (requires-python >=3.11) with a clear message
%PYCMD% -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if errorlevel 1 (
  echo [EEFA] ERROR: Python 3.11+ is required ^(see backend\pyproject.toml^). Install Python 3.12 from https://www.python.org/downloads/ then re-run start.bat.
  echo [%date% %time%] ERROR Python version below 3.11 >> "%LOG%"
  pause & exit /b 1
)

rem ---------- 2. Node.js LTS ----------
node --version >nul 2>&1 || (
  echo [EEFA] Node.js not found - installing Node.js LTS via winget...
  echo [%date% %time%] Installing Node.js LTS via winget >> "%LOG%"
  winget install --id OpenJS.NodeJS.LTS -e --silent --accept-package-agreements --accept-source-agreements
  if errorlevel 1 (
    echo [EEFA] ERROR: Node.js installation failed. Install Node.js LTS manually from https://nodejs.org then re-run start.bat.
    pause & exit /b 1
  )
  call :refreshpath
)
for /f "tokens=*" %%v in ('node --version 2^>^&1') do echo [EEFA] Node %%v

rem ---------- 3. PostgreSQL or embedded SQLite fallback ----------
where psql >nul 2>&1 && set PSQL=1
if not defined PSQL (
  echo [EEFA] PostgreSQL not detected - using embedded SQLite fallback ^(backend\eefa.db^). This is fully functional for single-machine use; see docs\ARCHITECTURE.md to point EEFA_DB at PostgreSQL.
  echo [%date% %time%] PostgreSQL absent - SQLite fallback selected >> "%LOG%"
)

rem ---------- 4. Python venv + pinned dependencies ----------
if not exist .venv (
  echo [EEFA] Creating Python virtual environment...
  %PYCMD% -m venv .venv
  if errorlevel 1 (echo [EEFA] ERROR: venv creation failed. & pause & exit /b 1)
)
call .venv\Scripts\activate.bat
echo [%date% %time%] Installing backend dependencies from requirements.lock >> "%LOG%"
python -m pip install -q --upgrade pip >> "%LOG%" 2>&1
python -m pip install -q -r backend\requirements.lock >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [EEFA] ERROR: backend dependency installation failed - see logs\bootstrap.log for details.
  pause & exit /b 1
)

rem ---------- 5. Frontend dependencies + build ----------
echo [%date% %time%] Installing frontend dependencies >> "%LOG%"
pushd frontend
call npm install >> "..\%LOG%" 2>&1
if errorlevel 1 (echo [EEFA] ERROR: frontend install failed - see logs\bootstrap.log & popd & pause & exit /b 1)
popd
echo [%date% %time%] Building frontend >> "%LOG%"
pushd frontend
call npm run build >> "..\%LOG%" 2>&1
if errorlevel 1 (echo [EEFA] ERROR: frontend build failed - see logs\bootstrap.log & popd & pause & exit /b 1)
popd

rem ---------- 6. Launch backend + frontend ----------
echo [EEFA] Starting EEFA backend on http://localhost:8000 ...
start "EEFA Backend" /min cmd /c "cd /d %~dp0backend && ..\.venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 >> ..\logs\backend.log 2>&1"
echo [EEFA] Starting EEFA frontend on http://localhost:3000 ...
start "EEFA Frontend" /min cmd /c "cd /d %~dp0frontend && npm run start >> ..\logs\frontend.log 2>&1"
timeout /t 6 /nobreak >nul
echo [%date% %time%] Servers started >> "%LOG%"

rem ---------- 7. Open browser ----------
start http://localhost:3000
echo [EEFA] EEFA is running: http://localhost:3000  (API docs: http://localhost:8000/docs)
echo [EEFA] Close with stop.bat. Logs: logs\bootstrap.log, logs\backend.log, logs\frontend.log
endlocal
