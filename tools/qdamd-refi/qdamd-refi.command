#!/bin/sh
# macOS : double-cliquez sur ce fichier ; une fenêtre demande le projet à convertir
# (.qda.md, arbre.md, .qdpx ou .qdc). Le résultat est écrit à côté du fichier choisi.
ICI=$(cd "$(dirname "$0")" && pwd)
if command -v python3 >/dev/null 2>&1; then
  python3 "$ICI/qdamd_refi.py" --sans-pause "$@"
else
  echo "Python 3 est introuvable. Installez-le depuis https://www.python.org/downloads/"
fi
echo
printf "Appuyez sur Entrée pour fermer… "
read _rien
