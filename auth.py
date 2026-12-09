"""Reglas de autenticación de Odoo Orbit (RF-01, CU-01).

Este módulo no conoce la base de datos ni el servidor web: recibe una función
que busca usuarios y decide si el acceso es válido.
"""
import hashlib
import hmac
import re
import secrets

# Vistas que puede abrir cada rol. La primera es la pantalla inicial.
VISTAS = {
    'Administrador': ['Sincronización', 'Usuarios', 'Reportes'],
    'Gerente': ['Inicio', 'Ventas', 'Clientes', 'Inventario', 'Reportes'],
    'Ventas': ['Inicio', 'Ventas', 'Clientes'],
    'Inventario': ['Inicio', 'Inventario'],
}

FORMATO_USUARIO = re.compile(r'[A-Za-z0-9_.-]{3,50}')
MAX_PASSWORD = 128

# Costo de scrypt: hace lento probar muchas contraseñas.
N, R, P = 2 ** 14, 8, 1


def usuario_valido(usuario):
    return isinstance(usuario, str) and FORMATO_USUARIO.fullmatch(usuario) is not None


def validar_cuenta(usuario, nombre, rol):
    """Revisa los datos de una cuenta; si algo está mal, lo explica con ValueError."""
    if not usuario_valido(usuario):
        raise ValueError('El usuario debe tener de 3 a 50 letras, números, punto, guion o guion bajo.')
    if not isinstance(nombre, str) or not 0 < len(nombre.strip()) <= 100:
        raise ValueError('El nombre es obligatorio y admite hasta 100 caracteres.')
    if not isinstance(rol, str) or rol not in VISTAS:
        raise ValueError('El rol no existe.')


def validar_password(password):
    if not isinstance(password, str) or len(password.strip()) < 12 or len(password) > MAX_PASSWORD:
        raise ValueError('La contraseña debe tener entre 12 y 128 caracteres, sin contar espacios al inicio o al final.')


def crear_hash(password):
    """Devuelve el texto que se guarda en usuarios.password_hash."""
    salt = secrets.token_bytes(16)
    clave = hashlib.scrypt(password.encode(), salt=salt, n=N, r=R, p=P)
    return f'scrypt${N}${R}${P}${salt.hex()}${clave.hex()}'


def verificar_hash(password, guardado):
    """Compara la contraseña con el hash guardado en tiempo constante."""
    try:
        metodo, n, r, p, salt, clave = guardado.split('$')
        if metodo != 'scrypt':
            return False
        calculada = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p))
        return hmac.compare_digest(calculada, bytes.fromhex(clave))
    except ValueError:
        return False


# Se usa cuando el usuario no existe, para que la respuesta tarde lo mismo.
HASH_FALSO = crear_hash(secrets.token_hex(16))


def authenticate(find_user, usuario, password):
    """Devuelve usuario, rol y vistas si el acceso es válido; si no, None."""
    if not usuario_valido(usuario):
        return None
    if not isinstance(password, str) or not 0 < len(password) <= MAX_PASSWORD:
        return None

    cuenta = find_user(usuario)
    correcta = verificar_hash(password, cuenta['password_hash'] if cuenta else HASH_FALSO)

    if not cuenta or not correcta or not cuenta['activo'] or cuenta['rol'] not in VISTAS:
        return None
    return {'usuario': cuenta['usuario'], 'rol': cuenta['rol'], 'vistas': VISTAS[cuenta['rol']]}
