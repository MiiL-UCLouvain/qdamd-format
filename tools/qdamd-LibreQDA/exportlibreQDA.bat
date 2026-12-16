@echo off
chcp 65001 >nul
rem exportlibreQDA : deposez sur ce fichier l'export SQLite du projet LibreQDA (.sqlite3),
rem et pour un corpus Iramuteq le .txt d'origine. Double-clic : fenetre de choix.
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0exportlibreQDA.py" %*
  goto :eof
)
where python >nul 2>nul
if %errorlevel%==0 (
  python "%~dp0exportlibreQDA.py" %*
  goto :eof
)
echo.
echo Python 3 est introuvable sur cet ordinateur.
echo Installez-le depuis https://www.python.org/downloads/windows/
echo en cochant la case "Add python.exe to PATH", puis relancez.
echo.
pause
