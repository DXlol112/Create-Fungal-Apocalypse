@echo off
setlocal DisableDelayedExpansion
for %%P in ("py.exe -3" "python.exe") do (
  set "launcher=%%~P"
  %%~P -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1 && goto run
)
echo Python 3.11+ is required. 1>&2
exit /b 1
:run
%launcher% "%~dp0manage.py" %*
exit /b %errorlevel%
