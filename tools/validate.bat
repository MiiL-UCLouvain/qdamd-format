@echo off
rem Drag a .qda.md file or a project folder onto this file to validate it.
rem SPDX-License-Identifier: EUPL-1.2
chcp 65001 >nul
title qda.md validator
if "%~1"=="" (
  echo Drag a .qda.md file or a qda.md project folder onto validate.bat.
  echo.
  pause
  exit /b 2
)
set "PY=python"
where py >/dev/null 2>/dev/null && set "PY=py -3"
%PY% "%~dp0validate.py" check "%~1"
echo.
pause
