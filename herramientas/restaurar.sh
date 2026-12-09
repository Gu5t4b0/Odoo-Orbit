#!/bin/sh
# Recupera la base de datos desde un respaldo.
# Uso: docker compose exec db sh /herramientas/restaurar.sh odoo_orbit_FECHA.sql
set -e
test -f "/respaldos/$1" || { echo "No existe respaldos/$1"; exit 1; }
MYSQL_PWD="$MYSQL_PASSWORD" mysql -u "$MYSQL_USER" odoo_orbit < "/respaldos/$1"
echo "Base de datos recuperada desde respaldos/$1"
