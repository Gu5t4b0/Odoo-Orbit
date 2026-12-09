"""Acceso a MySQL. Al ejecutarlo directamente registra una cuenta nueva.

Los datos de conexión se toman de variables de entorno o se piden en la consola;
nunca se escriben en el código.
"""
import os
from getpass import getpass

import mysql.connector

from auth import VISTAS, crear_hash, validar_cuenta, validar_password

QUERY = '''
SELECT u.id_usuario, u.usuario, u.password_hash, u.activo,
       r.nombre AS rol
FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol
WHERE u.usuario = %s
'''


def connect_factory():
    """Pide los datos una vez y devuelve una función que abre conexiones."""
    datos = {
        'host': os.environ.get('ORBIT_DB_HOST', '127.0.0.1'),
        'port': int(os.environ.get('ORBIT_DB_PORT', '3307')),
        'database': os.environ.get('ORBIT_DB_NAME', 'odoo_orbit'),
        'user': os.environ.get('ORBIT_DB_USER') or input('Usuario MySQL [root]: ').strip() or 'root',
        'password': os.environ.get('ORBIT_DB_PASSWORD') or getpass('Contraseña MySQL: '),
        'charset': 'utf8mb4',
        'collation': 'utf8mb4_general_ci',
        'connection_timeout': 5,
    }

    def connect():
        return mysql.connector.connect(**datos)

    connect().close()  # Falla de inmediato si los datos son incorrectos.
    return connect


class Repositorio:
    """Operaciones sobre las tablas usuarios y roles."""

    def __init__(self, connect):
        self.connect = connect

    def consultar(self, sql, datos=()):
        conexion = self.connect()
        try:
            cursor = conexion.cursor(dictionary=True)
            cursor.execute(sql, datos)  # Los datos viajan separados del SQL.
            return cursor.fetchall()
        finally:
            conexion.close()

    def guardar(self, sql, datos):
        conexion = self.connect()
        try:
            conexion.cursor().execute(sql, datos)
            conexion.commit()
        finally:
            conexion.close()

    def disponible(self):
        """Falla si la base de datos no responde o no tiene las tablas."""
        self.consultar('SELECT COUNT(*) AS total FROM roles')

    def find_user(self, usuario):
        filas = self.consultar(QUERY, (usuario,))
        return filas[0] if filas else None

    def listar(self):
        filas = self.consultar('SELECT u.usuario, u.nombre, r.nombre AS rol, u.activo '
                               'FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol ORDER BY u.usuario')
        return [{**fila, 'activo': bool(fila['activo'])} for fila in filas]

    def id_rol(self, rol):
        filas = self.consultar('SELECT id_rol FROM roles WHERE nombre = %s', (rol,))
        if not filas:
            raise ValueError('El rol no está registrado en la base de datos.')
        return filas[0]['id_rol']

    def crear(self, usuario, nombre, rol, password):
        validar_cuenta(usuario, nombre, rol)
        validar_password(password)
        try:
            self.guardar('INSERT INTO usuarios (id_rol, usuario, nombre, password_hash, activo) VALUES (%s, %s, %s, %s, 1)',
                         (self.id_rol(rol), usuario, nombre.strip(), crear_hash(password)))
        except mysql.connector.IntegrityError as error:
            raise ValueError('Ese usuario ya existe.') from error

    def actualizar(self, usuario, nombre, rol, activo):
        validar_cuenta(usuario, nombre, rol)
        if not self.find_user(usuario):
            raise ValueError('Ese usuario no existe.')
        self.guardar('UPDATE usuarios SET nombre = %s, id_rol = %s, activo = %s WHERE usuario = %s',
                     (nombre.strip(), self.id_rol(rol), int(activo), usuario))


if __name__ == '__main__':
    try:
        repositorio = Repositorio(connect_factory())
        usuario = input('Nuevo usuario de Odoo Orbit: ').strip()
        nombre = input('Nombre completo: ').strip()
        rol = input(f'Rol ({", ".join(VISTAS)}): ').strip()
        password = getpass('Nueva contraseña de la aplicación (mínimo 12 caracteres): ')
        if password != getpass('Repetir contraseña: '):
            raise ValueError('Las contraseñas no coinciden.')
        repositorio.crear(usuario, nombre, rol, password)
        print('Cuenta creada en odoo_orbit. No se modificó Odoo.')
    except ValueError as error:
        raise SystemExit(f'No se creó la cuenta: {error}')
    except mysql.connector.Error as error:
        raise SystemExit(f'Error de MySQL: {error}')
