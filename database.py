"""Acceso a MySQL. Al ejecutarlo directamente registra una cuenta nueva.

Los datos de conexión se toman de variables de entorno o se piden en la consola;
nunca se escriben en el código.
"""
import os
from getpass import getpass

import mysql.connector

from auth import MAX_PASSWORD, VISTAS, crear_hash, usuario_valido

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


def repository(connect):
    """Devuelve la función find_user que utiliza auth.authenticate."""
    def find_user(usuario):
        conexion = connect()
        try:
            cursor = conexion.cursor(dictionary=True)
            cursor.execute(QUERY, (usuario,))  # El parámetro viaja separado del SQL.
            return cursor.fetchone()
        finally:
            conexion.close()
    return find_user


def crear_cuenta(connect, usuario, nombre, rol, password):
    if not usuario_valido(usuario):
        raise ValueError('El usuario debe tener de 3 a 50 letras, números, punto, guion o guion bajo.')
    if not nombre or len(nombre) > 100:
        raise ValueError('El nombre es obligatorio y admite hasta 100 caracteres.')
    if rol not in VISTAS:
        raise ValueError('El rol no existe.')
    if len(password.strip()) < 12 or len(password) > MAX_PASSWORD:
        raise ValueError('La contraseña debe tener entre 12 y 128 caracteres, sin contar espacios al inicio o al final.')
    conexion = connect()
    try:
        cursor = conexion.cursor()
        cursor.execute('SELECT id_rol FROM roles WHERE nombre = %s', (rol,))
        fila = cursor.fetchone()
        if not fila:
            raise ValueError('El rol no está registrado en la base de datos.')
        try:
            cursor.execute(
                'INSERT INTO usuarios (id_rol, usuario, nombre, password_hash, activo) VALUES (%s, %s, %s, %s, 1)',
                (fila[0], usuario, nombre, crear_hash(password)))
        except mysql.connector.IntegrityError as error:
            raise ValueError('Ese usuario ya existe.') from error
        conexion.commit()
    finally:
        conexion.close()


if __name__ == '__main__':
    try:
        connect = connect_factory()
        usuario = input('Nuevo usuario de Odoo Orbit: ').strip()
        nombre = input('Nombre completo: ').strip()
        rol = input(f'Rol ({", ".join(VISTAS)}): ').strip()
        password = getpass('Nueva contraseña de la aplicación (mínimo 12 caracteres): ')
        if password != getpass('Repetir contraseña: '):
            raise ValueError('Las contraseñas no coinciden.')
        crear_cuenta(connect, usuario, nombre, rol, password)
        print('Cuenta creada en odoo_orbit. No se modificó Odoo.')
    except ValueError as error:
        raise SystemExit(f'No se creó la cuenta: {error}')
    except mysql.connector.Error as error:
        raise SystemExit(f'Error de MySQL: {error}')
