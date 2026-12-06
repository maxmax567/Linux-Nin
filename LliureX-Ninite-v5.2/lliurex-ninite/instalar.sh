#!/bin/bash
# Lanzador de LliureX Ninite - doble clic en LliureX
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
  python3 lliurex-ninite.py "$@"
else
  echo "Necesitas python3. Instalalo desde LliureX Store."
  read -p "Pulsa Enter para salir..."
fi
