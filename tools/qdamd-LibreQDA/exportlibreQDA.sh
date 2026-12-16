#!/bin/sh
# exportlibreQDA — lanceur Linux
#   ./exportlibreQDA.sh projet.sqlite3 [corpus.txt] [options]
#   ./exportlibreQDA.sh            (sans argument : fenêtre de choix du fichier)
DIR=$(cd "$(dirname "$0")" && pwd)
for PY in python3 python; do
  if command -v "$PY" >/dev/null 2>&1 && "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
    exec "$PY" "$DIR/exportlibreQDA.py" "$@"
  fi
done
echo "Python 3.8 ou plus récent est introuvable. Installez-le (par exemple : sudo apt install python3 python3-tk)." >&2
exit 1
