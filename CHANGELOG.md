# Notas de versión

## 1.0.0 (8 de diciembre de 2026)

Primera versión estable.

### Incluye

- Inicio de sesión con cuatro roles: Administrador, Gerente, Ventas e Inventario.
- Registro, modificación y baja de usuarios, guardados en MySQL.
- Panel ejecutivo con indicadores, gráficas, filtros y búsqueda.
- Alertas de inventario mínimo.
- Exportación de reportes en PDF y CSV.
- Instalación con contenedores y acceso por HTTPS.
- Pruebas y despliegue de verificación automáticos en cada cambio.

### Corregido

- Las cuentas de la pantalla Usuarios ahora se guardan en la base de datos (BUG-06).
- La aplicación se publica por HTTPS (BUG-08).

### Limitaciones conocidas

- Los datos de ventas, clientes e inventario son ficticios; falta la conexión real con Odoo.
- El certificado HTTPS es de prueba y el navegador muestra una advertencia.

## 0.2.0 (8 de diciembre de 2026)

- Corrección de seis defectos encontrados en las pruebas de la Actividad 07.

## 0.1.0 (7 de diciembre de 2026)

- Inicio de sesión con roles, de la Actividad 06.
