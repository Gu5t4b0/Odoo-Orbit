"""Pruebas HTTP de Odoo Orbit. No necesitan MySQL: usan SQLite en memoria.

Ejecutar con: py pruebas.py
"""
import json
import sqlite3
import threading
import urllib.error
import urllib.request
from contextlib import closing

from auth import crear_hash, validar_cuenta, validar_password
from server import VERSION, make_server

CLAVE = 'solo-para-pruebas'
MENSAJE = 'No fue posible iniciar sesión. Verifica tus datos de acceso e inténtalo nuevamente.'

db = sqlite3.connect(':memory:', check_same_thread=False)
db.row_factory = sqlite3.Row
db.execute('CREATE TABLE usuarios (usuario TEXT PRIMARY KEY, nombre TEXT, rol TEXT, password_hash TEXT, activo INT)')


class RepositorioPrueba:
    """Sustituye a database.Repositorio para no depender de MySQL."""

    def disponible(self):
        db.execute('SELECT 1')

    def find_user(self, usuario):
        fila = db.execute('SELECT * FROM usuarios WHERE usuario = ?', (usuario,)).fetchone()
        return dict(fila) if fila else None

    def listar(self):
        return [dict(fila) for fila in db.execute('SELECT usuario, nombre, rol, activo FROM usuarios')]

    def crear(self, usuario, nombre, rol, password):
        validar_cuenta(usuario, nombre, rol)
        validar_password(password)
        try:
            db.execute('INSERT INTO usuarios VALUES (?, ?, ?, ?, 1)', (usuario, nombre, rol, crear_hash(password)))
        except sqlite3.IntegrityError as error:
            raise ValueError('Ese usuario ya existe.') from error

    def actualizar(self, usuario, nombre, rol, activo):
        db.execute('UPDATE usuarios SET nombre = ?, rol = ?, activo = ? WHERE usuario = ?', (nombre, rol, activo, usuario))


repositorio = RepositorioPrueba()
for usuario, rol in [('gerente', 'Gerente'), ('inventario', 'Inventario'), ('inactivo', 'Gerente'), ('admin', 'Administrador')]:
    repositorio.crear(usuario, usuario, rol, CLAVE)
repositorio.actualizar('inactivo', 'inactivo', 'Gerente', 0)

server = make_server(repositorio, host='127.0.0.1', port=0)  # Puerto 0: el sistema elige uno libre.
URL = f'http://127.0.0.1:{server.server_port}'
threading.Thread(target=server.serve_forever, daemon=True).start()


def pedir(ruta, datos=None, cookie=''):
    cuerpo = None if datos is None else json.dumps(datos).encode()
    solicitud = urllib.request.Request(URL + ruta, cuerpo, {'Content-Type': 'application/json', 'Cookie': cookie})
    try:
        respuesta = urllib.request.urlopen(solicitud, timeout=10)
    except urllib.error.HTTPError as error:
        respuesta = error
    with closing(respuesta):
        return respuesta.status, json.loads(respuesta.read()), (respuesta.headers.get('Set-Cookie') or '').split(';')[0]


def entrar(usuario, password=CLAVE):
    return pedir('/api/login', {'usuario': usuario, 'password': password})


def comprobar(nombre, condicion):
    print(f'{nombre.split()[0]} {"OK" if condicion else "FALLA"} | {nombre.split(" ", 1)[1]}')
    resultados.append(condicion)


resultados = []

estado, datos, cookie = entrar('gerente')
sesion = pedir('/api/session', cookie=cookie)
comprobar('P01 credenciales válidas: HTTP 200; sesión y vistas de Gerente',
          estado == 200 and sesion[0] == 200 and sesion[1]['vistas'] == ['Inicio', 'Ventas', 'Clientes', 'Inventario', 'Reportes'])

estado, datos, _ = entrar('gerente', 'equivocada')
comprobar('P02 contraseña incorrecta: HTTP 401 y mensaje nuevo', estado == 401 and datos['error'] == MENSAJE)

inactiva, inexistente = entrar('inactivo'), entrar('nadie')
comprobar('P03 cuenta inactiva o inexistente: HTTP 401 con el mismo mensaje',
          inactiva[:2] == inexistente[:2] == (401, {'error': MENSAJE}))

estado, datos, cookie_inventario = entrar('inventario')
comprobar('P04 Inventario: únicamente Inicio e Inventario', estado == 200 and datos['vistas'] == ['Inicio', 'Inventario'])

pedir('/api/logout', {}, cookie)
comprobar('P05 cierre de sesión: HTTP 401 al consultar sesión', pedir('/api/session', cookie=cookie)[0] == 401)

comprobar('P06 entrada SQL maliciosa rechazada: HTTP 401', entrar("' OR '1'='1' -- ")[0] == 401)

comprobar('P07 datos vacíos o incompletos: HTTP 401',
          entrar('', '')[0] == 401 and pedir('/api/login', {'usuario': 'gerente'})[0] == 401)

codigos = [entrar('inventario', f'equivocada-{i}')[0] for i in range(6)]
comprobar('P08 bloqueo tras cinco fallos: HTTP 429, aun con la contraseña correcta',
          codigos == [401] * 5 + [429] and entrar('inventario')[0] == 429)

comprobar('P09 datos sin sesión: HTTP 401', pedir('/api/datos')[0] == 401)

todo = pedir('/api/datos', cookie=entrar('gerente')[2])[1]
comprobar('P10 datos por rol: Gerente recibe todo e Inventario solo existencias',
          all(todo.values()) and [n for n, filas in pedir('/api/datos', cookie=cookie_inventario)[1].items() if filas] == ['inventario'])

admin, gerente = entrar('admin')[2], entrar('gerente')[2]
comprobar('P11 usuarios: HTTP 401 sin sesión y 403 si no es Administrador',
          pedir('/api/usuarios')[0] == 401 and pedir('/api/usuarios', cookie=gerente)[0] == 403)

nueva = {'accion': 'crear', 'usuario': 'nueva', 'nombre': 'Cuenta nueva', 'rol': 'Ventas', 'password': CLAVE}
alta, repetida, corta = (pedir('/api/usuarios', {**nueva, **cambio}, admin)[0]
                         for cambio in ({}, {}, {'usuario': 'otra', 'password': ' ' * 12}))
estado, _, sesion_nueva = entrar('nueva')
comprobar('P12 alta de usuario: puede entrar; se rechazan duplicados y contraseñas inválidas',
          (alta, repetida, corta, estado) == (200, 400, 400, 200))

baja = pedir('/api/usuarios', {**nueva, 'accion': 'actualizar', 'activo': False}, admin)[0]
comprobar('P13 baja de usuario: se cierra su sesión y ya no puede entrar',
          baja == 200 and pedir('/api/session', cookie=sesion_nueva)[0] == 401 and entrar('nueva')[0] == 401)

propia = {'accion': 'actualizar', 'usuario': 'admin', 'nombre': 'admin', 'rol': 'Administrador', 'activo': False}
comprobar('P14 el administrador no puede dar de baja su propia cuenta: HTTP 400',
          pedir('/api/usuarios', propia, admin)[0] == 400 and pedir('/api/session', cookie=admin)[0] == 200)

comprobar('P15 estado del sistema: HTTP 200 y versión correcta', pedir('/api/salud')[:2] == (200, {'estado': 'ok', 'version': VERSION}))

server.shutdown()
print(f'Resultado: {sum(resultados)} de {len(resultados)} pruebas satisfactorias.')
raise SystemExit(0 if all(resultados) else 1)
