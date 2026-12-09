"""Datos ficticios del dashboard. Cada rol recibe solo los que le corresponden (RF-01)."""

DATOS = {
    # Fecha, producto, categoría, cliente e importe
    'ventas': [
        ['2026-11-02', 'Café', 'Alimentos', 'Cliente Norte', 12000],
        ['2026-11-08', 'Taza', 'Accesorios', 'Cliente Centro', 8400],
        ['2026-11-13', 'Café', 'Alimentos', 'Cliente Sur', 15600],
        ['2026-11-20', 'Termo', 'Accesorios', 'Cliente Norte', 22000],
        ['2026-11-25', 'Taza', 'Accesorios', 'Cliente Sur', 10000],
        ['2026-11-28', 'Termo', 'Accesorios', 'Cliente Centro', 18000],
    ],
    # Producto, categoría, existencia y mínimo
    'inventario': [
        ['Café', 'Alimentos', 48, 20],
        ['Taza', 'Accesorios', 8, 15],
        ['Termo', 'Accesorios', 5, 10],
        ['Prensa', 'Accesorios', 12, None],
    ],
    'clientes': ['Cliente Norte', 'Cliente Centro', 'Cliente Sur'],
}

ACCESO = {
    'Administrador': ['ventas', 'clientes'],
    'Gerente': ['ventas', 'clientes', 'inventario'],
    'Ventas': ['ventas', 'clientes'],
    'Inventario': ['inventario'],
}


def datos_para(rol):
    permitidos = ACCESO.get(rol, [])
    return {nombre: filas if nombre in permitidos else [] for nombre, filas in DATOS.items()}
