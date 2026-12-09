"""Comprueba un despliegue de Odoo Orbit desde fuera, como lo haría un usuario.

Uso: python herramientas/verificar.py https://localhost:8443 usuario_administrador
La contraseña se toma de la variable ORBIT_CLAVE.
"""
import json
import os
import secrets
import ssl
import sys
import urllib.error
import urllib.request

URL, ADMIN = sys.argv[1], sys.argv[2]
CLAVE = os.environ['ORBIT_CLAVE']
SIN_VALIDAR = ssl._create_unverified_context()  # El certificado de prueba no está firmado por una autoridad.


def pedir(ruta, datos=None, cookie=''):
    cuerpo = None if datos is None else json.dumps(datos).encode()
    solicitud = urllib.request.Request(URL + ruta, cuerpo, {'Content-Type': 'application/json', 'Cookie': cookie})
    try:
        respuesta = urllib.request.urlopen(solicitud, timeout=15, context=SIN_VALIDAR)
    except urllib.error.HTTPError as error:
        respuesta = error
    with respuesta:
        contenido = respuesta.read().decode()
        es_json = 'json' in respuesta.headers['Content-Type']
        return respuesta.status, json.loads(contenido) if es_json else contenido, respuesta.headers.get('Set-Cookie') or ''


def comprobar(texto, condicion):
    print(('OK    ' if condicion else 'FALLA ') + texto)
    if not condicion:
        raise SystemExit(1)


estado, salud, _ = pedir('/api/salud')
comprobar(f'Aplicación y base de datos disponibles, versión {salud.get("version")}', estado == 200)
comprobar('La página de acceso responde por HTTPS', pedir('/')[0] == 200)
comprobar('Los datos no se entregan sin sesión', pedir('/api/datos')[0] == 401)

estado, datos, cookie = pedir('/api/login', {'usuario': ADMIN, 'password': CLAVE})
comprobar('El administrador inicia sesión y la cookie solo viaja cifrada', estado == 200 and 'Secure' in cookie)
cookie = cookie.split(';')[0]

nombre, clave = 'prueba_' + secrets.token_hex(4), secrets.token_urlsafe(16)
cuenta = {'accion': 'crear', 'usuario': nombre, 'nombre': 'Cuenta de verificación', 'rol': 'Ventas', 'password': clave}
comprobar('Se registra una cuenta en MySQL', pedir('/api/usuarios', cuenta, cookie)[0] == 200)
comprobar('La cuenta nueva puede entrar', pedir('/api/login', {'usuario': nombre, 'password': clave})[0] == 200)
baja = {**cuenta, 'accion': 'actualizar', 'activo': False}
comprobar('La cuenta se da de baja', pedir('/api/usuarios', baja, cookie)[0] == 200)
comprobar('La cuenta dada de baja ya no entra', pedir('/api/login', {'usuario': nombre, 'password': clave})[0] == 401)
print('Despliegue verificado.')
