#!/bin/sh
# Linux : ./qdamd-refi.sh projet.qda.md   (ou .qdpx, .qdc, arbre.md)
# Sans fichier, une fenêtre demande le projet (paquet python3-tk nécessaire).
ICI=$(cd "$(dirname "$0")" && pwd)
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 est introuvable (sudo apt install python3, ou équivalent)."
  exit 1
fi
exec python3 "$ICI/qdamd_refi.py" --sans-pause "$@"
