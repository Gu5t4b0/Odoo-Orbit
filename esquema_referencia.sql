-- Odoo Orbit: tablas que usa el inicio de sesión (RF-01, CU-01).
-- Si ya se creó la base de datos de la Actividad 4, no es necesario ejecutar este archivo.

CREATE DATABASE IF NOT EXISTS odoo_orbit
    CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;

USE odoo_orbit;

CREATE TABLE IF NOT EXISTS roles (
    id_rol INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    id_rol INT NOT NULL,
    usuario VARCHAR(50) NOT NULL UNIQUE,
    nombre VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    activo TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT fk_usuarios_roles FOREIGN KEY (id_rol) REFERENCES roles (id_rol)
);

INSERT IGNORE INTO roles (nombre)
VALUES ('Administrador'), ('Gerente'), ('Ventas'), ('Inventario');
