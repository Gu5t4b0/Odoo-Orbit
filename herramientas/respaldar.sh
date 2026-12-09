#!/bin/sh
# Guarda una copia de la base de datos en la carpeta respaldos.
# Uso: docker compose exec db sh /herramientas/respaldar.sh
set -e
ARCHIVO="odoo_orbit_$(date +%Y%m%d_%H%M%S).sql"
MYSQL_PWD="$MYSQL_PASSWORD" mysqldump --single-transaction --no-tablespaces \
    -u "$MYSQL_USER" odoo_orbit > "/respaldos/$ARCHIVO"
echo "Respaldo creado: respaldos/$ARCHIVO"
