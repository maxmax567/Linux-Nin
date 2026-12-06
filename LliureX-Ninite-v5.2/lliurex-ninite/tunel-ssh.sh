#!/bin/bash
# Túnel SSH para enrutar por otra IP (tu casa / VPS) - sin sudo
# Uso:
#   1. Edita TU_USUARIO y TU_IP abajo, o pásalos: ./tunel-ssh.sh usuario@tu-ip
#   2. ./tunel-ssh.sh
#   3. En otra terminal: python3 lliurex-ninite.py --proxy socks5h://127.0.0.1:1080
#      o en la app: botón "Proxy / Otra IP" -> socks5h://127.0.0.1:1080
# Mientras este terminal esté abierto, todo va por la otra IP.
# Cierra con Ctrl+C para volver a IP directa.
DEST="${1:-usuario@TU_IP_O_VPS}"
echo "Creando túnel SOCKS en 127.0.0.1:1080 por $DEST ..."
echo "En la app usa proxy: socks5h://127.0.0.1:1080"
ssh -D 1080 -N -C "$DEST"
