-- ============================================================================
-- Respaldo de Base de Datos MySQL - RutaSur Fleet & Service API (rutaSurAPI)
-- Motor objetivo: MySQL 8.0+ / MariaDB 10.6+ (utf8mb4 / InnoDB)
-- Incluye estructura relacional completa de la app `taller` y datos precargados:
--   - 3 Clientes
--   - 3 Categorías de Servicio (2 activas, 1 inactiva)
--   - 4 Vehículos (ForeignKey -> Cliente, ON DELETE CASCADE)
--   - 6 Órdenes de Trabajo (ForeignKey -> Vehiculo y CategoriaServicio, ON DELETE RESTRICT)
-- ============================================================================

SET NAMES utf8mb4;
SET TIME_ZONE = '-03:00';
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS `rutasur_db`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `rutasur_db`;

-- ----------------------------------------------------------------------------
-- Tabla: taller_cliente
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS `taller_ordentrabajo`;
DROP TABLE IF EXISTS `taller_vehiculo`;
DROP TABLE IF EXISTS `taller_categoriaservicio`;
DROP TABLE IF EXISTS `taller_cliente`;

CREATE TABLE `taller_cliente` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `rut` VARCHAR(15) NOT NULL,
  `nombre` VARCHAR(120) NOT NULL,
  `correo` VARCHAR(254) NOT NULL,
  `telefono` VARCHAR(25) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_taller_cliente_rut` (`rut`),
  UNIQUE KEY `uq_taller_cliente_correo` (`correo`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Tabla: taller_categoriaservicio
-- ----------------------------------------------------------------------------
CREATE TABLE `taller_categoriaservicio` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `nombre` VARCHAR(100) NOT NULL,
  `descripcion` LONGTEXT NOT NULL,
  `activa` TINYINT(1) NOT NULL DEFAULT 1,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_taller_categoriaservicio_nombre` (`nombre`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Tabla: taller_vehiculo
-- ----------------------------------------------------------------------------
CREATE TABLE `taller_vehiculo` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `patente` VARCHAR(10) NOT NULL,
  `marca` VARCHAR(60) NOT NULL,
  `modelo` VARCHAR(60) NOT NULL,
  `anio` INT NOT NULL,
  `propietario_id` BIGINT NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_taller_vehiculo_patente` (`patente`),
  KEY `idx_taller_vehiculo_propietario_id` (`propietario_id`),
  CONSTRAINT `fk_taller_vehiculo_propietario`
    FOREIGN KEY (`propietario_id`) REFERENCES `taller_cliente` (`id`)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  CONSTRAINT `chk_taller_vehiculo_anio`
    CHECK (`anio` >= 1960 AND `anio` <= 2027)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- Tabla: taller_ordentrabajo
-- ----------------------------------------------------------------------------
CREATE TABLE `taller_ordentrabajo` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `folio` VARCHAR(30) NOT NULL,
  `diagnostico` LONGTEXT NOT NULL,
  `costo_total` DECIMAL(12, 2) NOT NULL,
  `estado` VARCHAR(20) NOT NULL DEFAULT 'INGRESADA',
  `fecha_creacion` DATETIME(6) NOT NULL,
  `vehiculo_id` BIGINT NOT NULL,
  `categoria_id` BIGINT NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_taller_ordentrabajo_folio` (`folio`),
  KEY `idx_taller_ordentrabajo_vehiculo_id` (`vehiculo_id`),
  KEY `idx_taller_ordentrabajo_categoria_id` (`categoria_id`),
  CONSTRAINT `fk_taller_ordentrabajo_vehiculo`
    FOREIGN KEY (`vehiculo_id`) REFERENCES `taller_vehiculo` (`id`)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  CONSTRAINT `fk_taller_ordentrabajo_categoria`
    FOREIGN KEY (`categoria_id`) REFERENCES `taller_categoriaservicio` (`id`)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  CONSTRAINT `chk_taller_ordentrabajo_costo`
    CHECK (`costo_total` > 0),
  CONSTRAINT `chk_taller_ordentrabajo_estado`
    CHECK (`estado` IN ('INGRESADA', 'EN_REPARACION', 'FINALIZADA'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================================
-- Carga de Registros Iniciales
-- ============================================================================

-- 1. Clientes (3 registros)
INSERT INTO `taller_cliente` (`id`, `rut`, `nombre`, `correo`, `telefono`) VALUES
  (1, '15234890-8', 'Transportes Austral S.A.', 'contacto@transportesaustral.cl', '+56981234567'),
  (2, '76543210-3', 'Logística Patagónica Ltda.', 'operaciones@logisticapatagonica.cl', '+56982345678'),
  (3, '18765432-7', 'Camila Rojas Contreras', 'camila.rojas@rutasurcliente.cl', '+56983456789');

-- 2. Categorías de Servicio (3 registros: 2 activas y 1 inactiva)
INSERT INTO `taller_categoriaservicio` (`id`, `nombre`, `descripcion`, `activa`) VALUES
  (1, 'Mantención Preventiva', 'Cambio de aceite, filtros, revisión de niveles e inspección multipunto.', 1),
  (2, 'Sistema de Frenos', 'Reemplazo de pastillas, rectificado de discos, purga y calibración.', 1),
  (3, 'Desabolladura y Pintura', 'Servicio suspendido temporalmente por remodelación de cabina.', 0);

-- 3. Vehículos (4 registros vinculados a distintos clientes)
INSERT INTO `taller_vehiculo` (`id`, `patente`, `marca`, `modelo`, `anio`, `propietario_id`) VALUES
  (1, 'KLPB45', 'Toyota', 'Hilux', 2022, 1),
  (2, 'RTVS88', 'Mercedes-Benz', 'Sprinter', 2021, 1),
  (3, 'GHJM23', 'Hyundai', 'Porter', 2023, 2),
  (4, 'BCDF91', 'Chevrolet', 'N400 Max', 2020, 3);

-- 4. Órdenes de Trabajo (6 registros en los 3 estados)
INSERT INTO `taller_ordentrabajo`
  (`id`, `folio`, `diagnostico`, `costo_total`, `estado`, `fecha_creacion`, `vehiculo_id`, `categoria_id`)
VALUES
  (1, 'OT-2026-0001', 'Mantención de 40.000 km: cambio de aceite sintético 5W-30 y filtros.', 145000.00, 'FINALIZADA', '2026-12-10 09:30:00.000000', 1, 1),
  (2, 'OT-2026-0002', 'Desgaste severo en pastillas delanteras; pendiente reemplazo y purga.', 98500.00, 'EN_REPARACION', '2026-12-12 11:15:00.000000', 1, 2),
  (3, 'OT-2026-0003', 'Ingreso a revisión programada de flota comercial y escaneo OBD-II.', 185000.00, 'INGRESADA', '2026-12-14 14:20:00.000000', 2, 1),
  (4, 'OT-2026-0004', 'Cambio completo de balatas traseras y rectificado de tambores exitoso.', 132000.00, 'FINALIZADA', '2026-12-15 10:05:00.000000', 3, 2),
  (5, 'OT-2026-0005', 'Revisión de correa de distribución y reemplazo de líquido refrigerante.', 115000.00, 'EN_REPARACION', '2026-12-16 16:40:00.000000', 3, 1),
  (6, 'OT-2026-0006', 'Ruido metálico al frenar en rueda delantera izquierda; en evaluación inicial.', 75000.00, 'INGRESADA', '2026-12-17 08:50:00.000000', 4, 2);

SET FOREIGN_KEY_CHECKS = 1;
