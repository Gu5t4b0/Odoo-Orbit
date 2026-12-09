#!/bin/sh
# Crea un certificado de prueba la primera vez. En producción se sustituye por uno válido.
set -e
cd /etc/nginx/certificado
if [ ! -f orbit.key ]; then
    openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj "/CN=localhost" \
        -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" -keyout orbit.key -out orbit.crt
fi
