"""Servidor web de Odoo Orbit.

Rutas: /api/login, /api/logout, /api/session, /api/datos, /api/usuarios, /api/salud
y los archivos de web/. La configuración se toma de variables de entorno.
"""
import json
import os
import secrets
import threading
import time
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from auth import authenticate, usuario_valido, validar_cuenta
from datos import datos_para

CARPETA = Path(__file__).parent
WEB = CARPETA / 'web'
VERSION = (CARPETA / 'VERSION').read_text(encoding='utf-8').strip()
HOST = os.environ.get('ORBIT_HOST', '127.0.0.1')
PUERTO = int(os.environ.get('ORBIT_PORT', '8000'))
# Con HTTPS, la cookie de sesión solo viaja cifrada.
COOKIE = 'Path=/; HttpOnly; SameSite=Strict' + ('; Secure' if os.environ.get('ORBIT_HTTPS') == '1' else '')
ARCHIVOS = {
    '/': ('index.html', 'text/html; charset=utf-8'),
    '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
    '/estilos.css': ('estilos.css', 'text/css; charset=utf-8'),
}
DURACION = 1800  # La sesión dura 30 minutos.
MAX_INTENTOS = 5  # Fallos seguidos antes de bloquear el acceso.
BLOQUEO = 300  # El bloqueo dura 5 minutos.
BORRAR_COOKIE = f'orbit=; {COOKIE}; Max-Age=0'


def make_server(repositorio, host=HOST, port=PUERTO):
    sessions = {}  # token -> (momento en que vence, datos del usuario)
    fallos = {}  # usuario -> (fallos seguidos, momento en que se olvidan)
    candado = threading.Lock()

    def bloqueado(usuario):
        cantidad, vence = fallos.get(usuario, (0, 0))
        return cantidad >= MAX_INTENTOS and time.monotonic() < vence

    def registrar_fallo(usuario):
        with candado:
            ahora = time.monotonic()
            for nombre in [n for n, (_, vence) in fallos.items() if vence < ahora]:
                del fallos[nombre]  # Se olvidan los fallos antiguos.
            fallos[usuario] = (fallos.get(usuario, (0, 0))[0] + 1, ahora + BLOQUEO)

    def cerrar_sesiones(usuario):
        for token, (_, user) in list(sessions.items()):
            if user['usuario'].lower() == usuario.lower():
                sessions.pop(token, None)

    class Handler(BaseHTTPRequestHandler):
        def send(self, status, body, content_type, cookie=None):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            if cookie:
                self.send_header('Set-Cookie', cookie)
            self.end_headers()
            self.wfile.write(body)

        def reply(self, status, data, cookie=None):
            body = json.dumps(data, ensure_ascii=False).encode()
            self.send(status, body, 'application/json; charset=utf-8', cookie)

        def token(self):
            try:
                cookie = SimpleCookie(self.headers.get('Cookie', '')).get('orbit')
            except CookieError:
                return None
            return cookie.value if cookie else None

        def current_user(self):
            vence, user = sessions.get(self.token(), (0, None))
            if vence < time.monotonic():
                sessions.pop(self.token(), None)
                return None
            return user

        def es_admin(self):
            user = self.current_user()
            if not user:
                self.reply(401, {'error': 'No hay sesión activa.'})
            elif user['rol'] != 'Administrador':
                self.reply(403, {'error': 'Tu rol no tiene permiso.'})
            else:
                return user

        def sin_base(self, error):
            self.log_error('Error al consultar la base de datos: %s', type(error).__name__)
            return self.reply(503, {'error': 'No se pudo consultar la base de datos'})

        def do_GET(self):
            if self.path == '/api/salud':
                try:
                    repositorio.disponible()
                    return self.reply(200, {'estado': 'ok', 'version': VERSION})
                except Exception as error:
                    return self.sin_base(error)
            if self.path == '/api/usuarios':
                return self.usuarios() if self.es_admin() else None
            if self.path == '/api/session':
                user = self.current_user()
                return self.reply(200, user) if user else self.reply(401, {'error': 'No hay sesión activa.'})
            if self.path == '/api/datos':
                user = self.current_user()
                return self.reply(200, datos_para(user['rol'])) if user else self.reply(401, {'error': 'No hay sesión activa.'})
            if self.path in ARCHIVOS:
                nombre, tipo = ARCHIVOS[self.path]
                return self.send(200, (WEB / nombre).read_bytes(), tipo)
            return self.reply(404, {'error': 'No encontrado'})

        def do_POST(self):
            # Solo se aceptan datos JSON pequeños.
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 4096 or self.headers.get_content_type() != 'application/json':
                    raise ValueError()
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError()
            except ValueError:
                self.close_connection = True
                return self.reply(400, {'error': 'Solicitud inválida'})
            if self.path == '/api/logout':
                sessions.pop(self.token(), None)
                return self.reply(200, {'ok': True}, BORRAR_COOKIE)
            if self.path == '/api/login':
                return self.login(payload)
            if self.path == '/api/usuarios':
                return self.guardar_usuario(payload)
            return self.reply(404, {'error': 'No encontrado'})

        def usuarios(self):
            try:
                return self.reply(200, {'usuarios': repositorio.listar()})
            except Exception as error:
                return self.sin_base(error)

        def guardar_usuario(self, payload):
            admin = self.es_admin()
            if not admin:
                return
            usuario, nombre, rol = (payload.get(campo) for campo in ('usuario', 'nombre', 'rol'))
            try:
                if payload.get('accion') == 'crear':
                    repositorio.crear(usuario, nombre, rol, payload.get('password'))
                else:
                    validar_cuenta(usuario, nombre, rol)
                    activo = payload.get('activo') is True
                    propia = usuario.lower() == admin['usuario'].lower()
                    if propia and (not activo or rol != 'Administrador'):
                        raise ValueError('No puedes dar de baja ni cambiar el rol de tu propia cuenta.')
                    repositorio.actualizar(usuario, nombre, rol, activo)
                    if not propia:
                        cerrar_sesiones(usuario)  # El cambio aplica de inmediato.
            except ValueError as error:
                return self.reply(400, {'error': str(error)})
            except Exception as error:
                return self.sin_base(error)
            return self.usuarios()

        def login(self, payload):
            usuario = payload.get('usuario')
            clave = usuario.lower() if usuario_valido(usuario) else None
            if bloqueado(clave):
                return self.reply(429, {'error': 'Demasiados intentos. Espera 5 minutos e inténtalo nuevamente.'})
            try:
                user = authenticate(repositorio.find_user, usuario, payload.get('password'))
            except Exception as error:
                return self.sin_base(error)
            if not user:
                if clave:
                    registrar_fallo(clave)
                return self.reply(401, {'error': 'No fue posible iniciar sesión. Verifica tus datos de acceso e inténtalo nuevamente.'})
            fallos.pop(clave, None)
            sessions.pop(self.token(), None)
            token = secrets.token_urlsafe(32)
            sessions[token] = (time.monotonic() + DURACION, user)
            return self.reply(200, user, f'orbit={token}; {COOKIE}; Max-Age={DURACION}')

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == '__main__':
    from database import Repositorio, connect_factory
    server = make_server(Repositorio(connect_factory()))
    print(f'Odoo Orbit {VERSION} en http://{HOST}:{PUERTO}. Ctrl+C para terminar.')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
