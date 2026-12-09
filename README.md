# Odoo Orbit

Dashboard ejecutivo para consultar ventas, clientes e inventario de Odoo. Proyecto final de Ingeniería de Software, Licenciatura en Informática, FCAeI, UAEM (7.° A), Equipo 3.

**Versión actual: 1.0.0.** Los cambios de cada versión están en [CHANGELOG.md](CHANGELOG.md).

## Instalación con Docker (recomendada)

Solo se necesita [Docker Desktop](https://www.docker.com/products/docker-desktop/) en Windows o Docker Engine con Compose en Linux. Python, MySQL y nginx se instalan solos dentro de los contenedores.

1. Descargar el proyecto con **Code → Download ZIP**, descomprimirlo y abrir una terminal en la carpeta. También se puede clonar:
   ```
   git clone https://github.com/Gu5t4b0/Odoo-Orbit.git
   cd Odoo-Orbit
   ```
2. Copiar la configuración de ejemplo y cambiar las contraseñas del archivo `.env`:
   ```
   cp .env.example .env
   ```
3. Iniciar el sistema. La primera vez tarda unos minutos y crea la base de datos:
   ```
   docker compose up -d --build --wait
   ```
4. Crear la primera cuenta, con el rol `Administrador`:
   ```
   docker compose exec app python database.py
   ```
5. Abrir **https://localhost:8443** y entrar con esa cuenta. El navegador advierte que el certificado es de prueba; se elige *Configuración avanzada* y *Continuar*.

Para detener el sistema sin perder los datos: `docker compose down`.

### Variables de configuración

| Variable | Para qué sirve | Ejemplo |
|---|---|---|
| `MYSQL_ROOT_PASSWORD` | Contraseña del administrador de MySQL | La define cada quien |
| `ORBIT_DB_USER` | Usuario de la aplicación en MySQL | `orbit` |
| `ORBIT_DB_PASSWORD` | Contraseña de ese usuario | La define cada quien |
| `ORBIT_HTTPS_PORT` | Puerto para abrir la aplicación | `8443` |
| `ORBIT_VERSION` | Versión que se ejecuta | `1.0.0` |

El archivo `.env` no se sube al repositorio.

## Instalación sin Docker (desarrollo en Windows)

Se necesita Python 3.10 o posterior y MySQL o XAMPP.

1. Instalar la dependencia: `py -m pip install -r requirements.txt`
2. Importar `esquema_referencia.sql` en MySQL Workbench o phpMyAdmin.
3. Si MySQL no usa el puerto 3307, indicarlo en PowerShell. XAMPP usa el 3306: `$env:ORBIT_DB_PORT = "3306"`
4. Crear una cuenta: `py database.py`
5. Iniciar el servidor: `py server.py`, y abrir http://127.0.0.1:8000

Después de cambiar un archivo `.py` hay que detener el servidor con Ctrl+C y volver a iniciarlo.

## Respaldo y recuperación

Crear un respaldo en la carpeta `respaldos`:
```
docker compose exec db sh /herramientas/respaldar.sh
```
Recuperarlo, con el nombre del archivo creado:
```
docker compose exec db sh /herramientas/restaurar.sh odoo_orbit_FECHA.sql
```

## Regresar a una versión anterior

Si una versión nueva falla, se cambia `ORBIT_VERSION` en `.env` por el número anterior y se ejecuta:
```
docker compose up -d --no-build --wait
```

## Pruebas y CI/CD

Las pruebas no necesitan MySQL: `python pruebas.py`

En cada cambio a `main`, GitHub Actions revisa el código, ejecuta las pruebas y despliega el sistema completo en contenedores para verificarlo. También prueba el respaldo, la recuperación y el regreso a la versión anterior. La configuración está en `.github/workflows/ci.yml`.

## Estructura

| Archivo | Qué hace |
|---|---|
| `auth.py` | Reglas de acceso: contraseñas con hash, cuentas activas y vistas por rol |
| `database.py` | Consulta MySQL y registra cuentas |
| `datos.py` | Datos ficticios que recibe cada rol |
| `server.py` | Servidor web y sesiones |
| `web/` | Pantallas del dashboard |
| `esquema_referencia.sql` | Tablas `roles` y `usuarios`, con los roles iniciales |
| `docker-compose.yml`, `Dockerfile`, `proxy/` | Contenedores y acceso por HTTPS |
| `herramientas/` | Respaldo, recuperación y verificación del despliegue |
| `pruebas.py` | Pruebas automáticas |

## Alcance

Los datos de ventas, clientes e inventario son ficticios; falta la conexión real con Odoo.
