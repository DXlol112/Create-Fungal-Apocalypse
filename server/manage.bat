@echo off
setlocal DisableDelayedExpansion
set "launcher=python.exe"
where.exe /q python.exe || set "launcher=py.exe -3"
%launcher% "%~dp0manage.py" %*
exit /b %errorlevel%
