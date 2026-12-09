"""Pruebas HTTP del inicio de sesión. No necesitan MySQL: usan SQLite en memoria.

Ejecutar con: py pruebas.py
"""
import json
import sqlite3
import threading
import urllib.error
import urllib.request
from contextlib import closing

from auth import crear_hash
from server import make_server

QUERY = '''SELECT u.id_usuario, u.usuario, u.password_hash, u.activo, r.nombre AS rol
FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol WHERE u.usuario = ?'''
CLAVE = 'solo-para-pruebas'
MENSAJE = 'No fue posible iniciar sesión. Verifica tus datos de acceso e inténtalo nuevamente.'

db = sqlite3.connect(':memory:', check_same_thread=False)
db.row_factory = sqlite3.Row
db.executescript('''
CREATE TABLE roles (id_rol INTEGER PRIMARY KEY, nombre TEXT);
CREATE TABLE usuarios (id_usuario INTEGER PRIMARY KEY, id_rol INT, usuario TEXT, nombre TEXT, password_hash TEXT, activo INT);
INSERT INTO roles VALUES (1, 'Gerente'), (2, 'Inventario');
''')
for id_rol, usuario, activo in [(1, 'gerente', 1), (2, 'inventario', 1), (1, 'inactivo', 0)]:
    db.execute('INSERT INTO usuarios (id_rol, usuario, nombre, password_hash, activo) VALUES (?, ?, ?, ?, ?)',
               (id_rol, usuario, usuario, crear_hash(CLAVE), activo))


def find_user(usuario):
    fila = db.execute(QUERY, (usuario,)).fetchone()
    return dict(fila) if fila else None


server = make_server(find_user, port=0)  # Puerto 0: el sistema elige uno libre.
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

server.shutdown()
print(f'Resultado: {sum(resultados)} de {len(resultados)} pruebas satisfactorias.')
raise SystemExit(0 if all(resultados) else 1)
