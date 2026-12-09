# Odoo Orbit

Dashboard ejecutivo para consultar ventas, clientes e inventario de Odoo. Proyecto final de Ingeniería de Software, Licenciatura en Informática, FCAeI, UAEM (7.° A).

**Equipo 3**

## Actividad 06: desarrollo asistido por IA

Se implementó el **inicio de sesión con control de acceso por roles** (RF-01, CU-01). Las credenciales se validan en el servidor contra MySQL. Las demás pantallas conservan los datos ficticios del prototipo de la Actividad 05.

## Actividad 07: pruebas y correcciones

Se corrigieron los defectos encontrados en las pruebas:

- Bloqueo de 5 minutos después de cinco intentos fallidos de acceso.
- Regreso al acceso cuando la sesión termina o vence.
- Datos entregados por el servidor solo con sesión y según el rol.
- Reporte con los filtros realmente aplicados.
- Búsqueda sin importar acentos.
- Rechazo de contraseñas formadas por espacios.

Pendientes: guardar en MySQL las cuentas de la pantalla Usuarios (RF-09) y usar HTTPS (RNF-03).

## Estructura

| Archivo | Qué hace |
|---|---|
| `auth.py` | Reglas de acceso: contraseñas con hash, cuentas activas y vistas por rol |
| `datos.py` | Datos ficticios que recibe cada rol |
| `database.py` | Consulta MySQL y registra cuentas nuevas |
| `server.py` | Servidor web local y sesiones |
| `web/` | Pantallas del dashboard |
| `pruebas.py` | Pruebas automáticas del inicio de sesión |
| `esquema_referencia.sql` | Tablas `roles` y `usuarios` |

## Cómo ejecutarlo en Windows

Se necesita Python 3.10 o posterior y MySQL o XAMPP.

1. Instalar la dependencia:
   ```
   py -m pip install -r requirements.txt
   ```
2. Crear las tablas: importar `esquema_referencia.sql` en MySQL Workbench o phpMyAdmin. Si ya existe la base de la Actividad 4, omitir este paso.
3. Si MySQL no usa el puerto 3307, indicarlo en PowerShell. XAMPP usa el 3306:
   ```
   $env:ORBIT_DB_PORT = "3306"
   ```
4. Registrar una cuenta:
   ```
   py database.py
   ```
5. Iniciar el servidor y abrir http://127.0.0.1:8000 en Chrome:
   ```
   py server.py
   ```

Después de cambiar un archivo `.py` hay que detener el servidor con Ctrl+C y volver a iniciarlo; si no, sigue funcionando la versión anterior.

## Pruebas

```
py pruebas.py
```

No necesitan MySQL. El resultado de la última ejecución está en `evidencias/pruebas_http.txt`.

## Alcance

Es un servidor local con fines académicos. Para usarlo en producción harían falta HTTPS y la conexión real con Odoo.
