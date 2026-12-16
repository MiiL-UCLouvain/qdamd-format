@echo off
chcp 65001 >nul
rem Windows : glissez un projet .qda.md, un arbre.md, un .qdpx ou un .qdc sur ce fichier.
rem Double-clic : une fenetre demande le fichier.
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0qdamd_refi.py" --sans-pause %*
) else (
  python "%~dp0qdamd_refi.py" --sans-pause %*
)
echo.
pause
