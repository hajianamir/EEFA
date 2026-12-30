\---

name: eefa-windows

description: Produces the one-click Windows bootstrap (start.bat, stop.bat) that installs all prerequisites, builds the app, and launches EEFA end-to-end on a clean Windows 10/11 machine.

\---



\# EEFA Windows Delivery



\## Purpose

Deliver a frictionless first-run experience on Windows: double-click `start.bat` and

EEFA installs its prerequisites and launches.



\## Files to produce

\- `start.bat` (root) — full bootstrap + launch

\- `stop.bat` (root) — clean shutdown

\- `scripts/install/` — helper PowerShell scripts (silent installs, checksums)

\- `logs/bootstrap.log` — created at runtime



\## start.bat responsibilities (order matters)

1\. \*\*Elevation check\*\* — prompt for UAC elevation if needed.

2\. \*\*Python 3.11+\*\* — detect, otherwise install silently (official installer, verify checksum).

3\. \*\*Node.js LTS\*\* — detect, otherwise install silently.

4\. \*\*PostgreSQL\*\* — detect, otherwise silent install; if unattended install fails,

&#x20;  fall back to \*\*embedded SQLite\*\* and record the decision in `logs/bootstrap.log`

&#x20;  and in the UI settings page.

5\. \*\*Backend deps\*\* — create venv, `pip install -r requirements.lock` (pinned).

6\. \*\*Frontend deps\*\* — `npm ci` from `package-lock.json` (pinned).

7\. \*\*Build\*\* — `npm run build`.

8\. \*\*Migrations\*\* — `alembic upgrade head`.

9\. \*\*Launch\*\* — start backend (uvicorn) and frontend (node or next start) as detached

&#x20;  background processes; record PIDs in `logs/pids.json`.

10\. \*\*Open browser\*\* — `start http://localhost:3000`.

11\. \*\*Error handling\*\* — on any failure, print clear English message + remediation steps

&#x20;   and write details to `logs/bootstrap.log`.



\## stop.bat responsibilities

\- Read `logs/pids.json`, terminate both processes, and verify ports are free.

\- Never kill unrelated processes.



\## Verification (acceptance)

\- Test on a \*\*clean Windows 10/11 VM\*\* (or simulated clean state with PowerShell)

\- Confirm `start.bat` completes end-to-end without user intervention

\- Confirm the browser opens to a working UI

\- Confirm `stop.bat` shuts everything down cleanly

\- Confirm `logs/bootstrap.log` contains all steps



\## Acceptance criteria

\- `start.bat` and `stop.bat` exist, are executable, and pass clean-VM verification

\- Fallback path to SQLite is documented in `README.md` and in the UI

\- All installers come from official sources with checksum verification



\## Output artifacts

\- `start.bat`, `stop.bat`

\- `scripts/install/\*.ps1`

\- `logs/bootstrap.log` (runtime)

```



