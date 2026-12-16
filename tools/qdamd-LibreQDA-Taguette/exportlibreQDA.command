#!/bin/sh
# exportlibreQDA — lanceur macOS
# Double-clic : un Terminal s'ouvre, puis une fenêtre demande l'export SQLite (.sqlite3).
# Premier lancement bloqué par macOS : clic droit (ou Ctrl-clic) sur ce fichier > Ouvrir.
DIR=$(cd "$(dirname "$0")" && pwd)
if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
  exec python3 "$DIR/exportlibreQDA.py" "$@"
fi
echo
echo "Python 3.8 ou plus récent est introuvable sur ce Mac."
echo "Installez-le depuis https://www.python.org/downloads/macos/ puis relancez."
echo
printf "Appuyez sur Entrée pour fermer cette fenêtre."
read _
