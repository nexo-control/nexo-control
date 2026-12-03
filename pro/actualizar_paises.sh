#!/bin/sh
# Descarga la base de países de DB-IP del mes (IP to Country Lite, CC BY 4.0) y la cambia de una vez.
# El servidor la vuelve a abrir solo cuando ve que ha cambiado. Va en cron una vez al mes.
set -e
DESTINO="${PRO_DATOS:-/var/lib/nexo-pro}/paises.mmdb"
MES=$(date +%Y-%m)
TMP=$(mktemp)
if ! curl -fsSL "https://download.db-ip.com/free/dbip-country-lite-$MES.mmdb.gz" -o "$TMP.gz"; then
  MES=$(date -d "$(date +%Y-%m-01) -1 month" +%Y-%m)  # a principio de mes aún puede no estar la nueva
  curl -fsSL "https://download.db-ip.com/free/dbip-country-lite-$MES.mmdb.gz" -o "$TMP.gz"
fi
gunzip -c "$TMP.gz" > "$TMP"
[ "$(stat -c %s "$TMP")" -gt 1000000 ] || { echo "base de países demasiado pequeña: no se cambia"; exit 1; }
chmod 644 "$TMP"
mv "$TMP" "$DESTINO"
rm -f "$TMP.gz"
echo "base de países $MES puesta"
