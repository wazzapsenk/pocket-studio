@echo off
rem Pocket Studio CLI for PowerShell/cmd (the extensionless "studio" next to this file is for bash).
rem Runs a real Python (not the Microsoft Store stub); with none, installs Python 3.13 once via winget.
setlocal
set PYTHONIOENCODING=utf-8
call :pick && goto run
winget install -e --id Python.Python.3.13 --silent --custom PrependPath=1 --accept-package-agreements --accept-source-agreements >nul 2>&1
call :pick && goto run
echo Python could not be installed. Install Python 3 from python.org/downloads and try again.
exit /b 1

:run
%PY% "%~dp0..\scripts\studio.py" %*
exit /b %errorlevel%

:pick
rem PATH is not refreshed after a winget install: py.exe (C:\Windows) or the per-user install path still work.
py -3 -c "import sys" >nul 2>&1 && (set "PY=py -3" & exit /b 0)
python -c "import sys" >nul 2>&1 && (set "PY=python" & exit /b 0)
"%LOCALAPPDATA%\Programs\Python\Python313\python.exe" -c "import sys" >nul 2>&1 && (set PY="%LOCALAPPDATA%\Programs\Python\Python313\python.exe" & exit /b 0)
exit /b 1
