# RutaSur Fleet & Service API (`rutaSurAPI`)

API RESTful desarrollada con **Django** y **Django REST Framework (DRF)** para la gestión centralizada de **Clientes**, **Categorías de Servicio**, **Vehículos** y **Órdenes de Trabajo** del centro logístico y automotriz **RutaSur Fleet & Service**.

Toda comunicación se realiza estrictamente en formato **JSON** (`Content-Type: application/json`), con validaciones de integridad y reglas de negocio en el backend, y autenticación/autorización por roles mediante **JSON Web Tokens (JWT)** con rotación y revocación (blacklist).

---

## 1. Estructura del Proyecto

```text
rutaSurAPI/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── backup_rutasur.sql                     # Respaldo SQL MySQL (estructura + datos precargados)
├── RutaSur_API_Postman_Collection.json    # Colección de pruebas Postman / Thunder Client
├── README.md                              # Documentación técnica y guía de instalación
├── DESARROLLO_IA.md                       # Registro del uso de IA y medidas de seguridad
├── rutaSurAPI/
│   ├── __init__.py                        # Integración PyMySQL compatible con MySQLdb
│   ├── settings.py                        # Configuración DRF, SimpleJWT, MySQL y seguridad
│   ├── urls.py                            # Enrutamiento principal + handlers JSON 404/500
│   ├── asgi.py
│   └── wsgi.py
└── taller/
    ├── models.py                          # Cliente, CategoriaServicio, Vehiculo, OrdenTrabajo
    ├── serializers.py                     # Validaciones de campo/objeto + representación relacional
    ├── permissions.py                     # Control de acceso por rol (Administrador, Tecnico, Cliente)
    ├── exceptions.py                      # Manejo global de ProtectedError -> 409 Conflict JSON
    ├── views.py                           # ViewSets RESTful + autenticación JWT (login/logout/me)
    ├── urls.py                            # Rutas /api/auth/* y /api/{clientes,categorias,vehiculos,ordenes}/
    ├── admin.py                           # Registro en Django Admin
    ├── tests.py                           # Suite de pruebas automatizadas (9 suites integrales)
    ├── migrations/
    │   └── 0001_initial.py
    └── management/commands/
        └── seed_data.py                   # Precarga idempotente de roles, usuarios y datos mínimos
```

---

## 2. Requisitos Previos e Instalación

- Python **3.12+**
- MySQL **8.0+** (o MariaDB 10.6+). También se soporta `DB_ENGINE=sqlite` para pruebas rápidas locales sin demonio MySQL.

### Paso 1: Crear entorno virtual e instalar dependencias

```bash
cd rutaSurAPI
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Paso 2: Configurar variables de entorno (`.env`)

Copia la plantilla y completa tus credenciales locales (nunca subas `.env` a Git):

```bash
cp .env.example .env
```

Genera una `SECRET_KEY` segura:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### Paso 3: Configurar la Base de Datos MySQL

Crea la base de datos y usuario en MySQL:

```sql
CREATE DATABASE rutasur_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'rutasur_user'@'localhost' IDENTIFIED BY 'tu_password_seguro';
GRANT ALL PRIVILEGES ON rutasur_db.* TO 'rutasur_user'@'localhost';
FLUSH PRIVILEGES;
```

> **Alternativa de desarrollo rápido sin MySQL:** cambia `DB_ENGINE=sqlite` en `.env`.

### Paso 4: Aplicar migraciones y cargar datos iniciales

```bash
python manage.py migrate
python manage.py seed_data
```

El comando `seed_data` es idempotente y precarga:
- **3 roles y usuarios JWT** (`admin_rutasur`, `tecnico_rutasur`, `cliente_rutasur`)
- **3 Clientes** con RUT chileno válido
- **3 Categorías de Servicio** (2 activas y 1 inactiva)
- **4 Vehículos** vinculados a distintos clientes
- **6 Órdenes de Trabajo** en estados `INGRESADA`, `EN_REPARACION` y `FINALIZADA`

### Paso 5: Levantar el servidor

```bash
python manage.py runserver
```

### Paso 6: Restaurar el respaldo SQL en MySQL (opcional)

```bash
mysql -u rutasur_user -p < backup_rutasur.sql
```

---

## 3. Autenticación JWT y Matriz de Permisos por Rol

Todos los endpoints de recursos requieren la cabecera:

```http
Authorization: Bearer <access_token>
Content-Type: application/json
```

### Usuarios precargados de prueba

| Usuario | Contraseña | Rol | Permisos |
| :--- | :--- | :--- | :--- |
| `admin_rutasur` | `AdminRutaSur2026!` | `Administrador` | CRUD completo (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) en todos los recursos |
| `tecnico_rutasur` | `TecnicoRutaSur2026!` | `Tecnico` | `GET/POST/PUT/PATCH` en clientes, vehículos y órdenes; solo `GET` en categorías; sin `DELETE` |
| `cliente_rutasur` | `ClienteRutaSur2026!` | `Cliente` | Solo lectura (`GET`) en los recursos autorizados |

---

## 4. Listado de Endpoints y Ejemplos JSON

### 4.1 Autenticación JWT

| Método | Ruta | Acceso | Descripción |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/token/` | Público | Obtiene `access`, `refresh` y datos del usuario con `rol` |
| `POST` | `/api/auth/token/refresh/` | Público | Rota el `refresh` token (invalida el anterior) y emite nuevo `access` |
| `POST` | `/api/auth/token/verify/` | Público | Verifica validez de un token |
| `POST` | `/api/auth/logout/` | Autenticado | Envía el `refresh` token a la lista negra (`blacklist`) |
| `GET` | `/api/auth/me/` | Autenticado | Retorna el usuario autenticado y su rol |

**Ejemplo `POST /api/auth/token/`:**
```json
{
  "username": "admin_rutasur",
  "password": "AdminRutaSur2026!"
}
```

### 4.2 Recursos RESTful

| Recurso | Rutas | Métodos | Filtros Query Params |
| :--- | :--- | :--- | :--- |
| Clientes | `/api/clientes/`, `/api/clientes/<id>/`, `/api/clientes/<id>/vehiculos/` | `GET, POST, PUT, PATCH, DELETE` | `?rut=` |
| Categorías | `/api/categorias/`, `/api/categorias/<id>/` | `GET, POST, PUT, PATCH, DELETE` | `?activa=true\|false` |
| Vehículos | `/api/vehiculos/`, `/api/vehiculos/<id>/`, `/api/vehiculos/<id>/ordenes/` | `GET, POST, PUT, PATCH, DELETE` | `?propietario=<id>`, `?patente=` |
| Órdenes | `/api/ordenes/`, `/api/ordenes/<id>/` | `GET, POST, PUT, PATCH, DELETE` | `?estado=`, `?vehiculo=`, `?categoria=`, `?patente=` |

#### Ejemplo `POST /api/clientes/`
```json
{
  "rut": "16.789.456-9",
  "nombre": "Servicios Logísticos Biobío",
  "correo": "biobio@rutasur.cl",
  "telefono": "+56987654321"
}
```
*Respuesta `201 Created` (RUT normalizado sin puntos y correo en minúsculas):*
```json
{
  "id": 4,
  "rut": "16789456-9",
  "nombre": "Servicios Logísticos Biobío",
  "correo": "biobio@rutasur.cl",
  "telefono": "+56987654321"
}
```

#### Ejemplo `POST /api/vehiculos/`
```json
{
  "patente": "wxyz44",
  "marca": "Ford",
  "modelo": "Transit",
  "anio": 2024,
  "propietario": 1
}
```
*Respuesta `201 Created` (incluye FK + datos descriptivos de lectura del propietario):*
```json
{
  "id": 5,
  "patente": "WXYZ44",
  "marca": "Ford",
  "modelo": "Transit",
  "anio": 2024,
  "propietario": 1,
  "propietario_nombre": "Transportes Austral S.A.",
  "propietario_rut": "15234890-8"
}
```

#### Ejemplo `POST /api/ordenes/`
```json
{
  "folio": "OT-2026-0100",
  "vehiculo": 1,
  "categoria": 1,
  "diagnostico": "Revisión preventiva completa del motor y cambio de filtro de aire.",
  "costo_total": "125000.00",
  "estado": "INGRESADA"
}
```
*Respuesta `201 Created` (incluye FKs + patente del vehículo y nombre de categoría):*
```json
{
  "id": 7,
  "folio": "OT-2026-0100",
  "vehiculo": 1,
  "vehiculo_patente": "KLPB45",
  "vehiculo_marca": "Toyota",
  "vehiculo_modelo": "Hilux",
  "propietario_nombre": "Transportes Austral S.A.",
  "categoria": 1,
  "categoria_nombre": "Mantención Preventiva",
  "categoria_activa": true,
  "diagnostico": "Revisión preventiva completa del motor y cambio de filtro de aire.",
  "costo_total": "125000.00",
  "estado": "INGRESADA",
  "fecha_creacion": "2026-12-18T13:30:00-0300"
}
```

---

## 5. Reglas de Validación y Códigos HTTP

| Regla | Respuesta |
| :--- | :--- |
| Petición sin token JWT o token expirado/revocado | `401 Unauthorized` |
| Usuario autenticado sin permiso para el método/recurso según su rol | `403 Forbidden` |
| Cliente con RUT con espacios, sin guion verificador, formato inválido o correo/RUT duplicado | `400 Bad Request` |
| Vehículo con año fuera de `1960–2027` o patente menor a 6 caracteres alfanuméricos | `400 Bad Request` |
| Orden con `costo_total <= 0` | `400 Bad Request` |
| Orden asociada a una `CategoriaServicio` con `activa=False` (en creación o actualización) | `400 Bad Request` |
| Orden en estado `FINALIZADA` con `diagnostico` de menos de 15 caracteres | `400 Bad Request` |
| Consulta/edición/eliminación de un ID inexistente | `404 Not Found` |
| Eliminación de `Vehiculo` o `CategoriaServicio` con órdenes asociadas (`on_delete=PROTECT`) | `409 Conflict` |

---

## 6. Pruebas Automatizadas y Colección Postman / Thunder Client

### Ejecutar suite de pruebas Django

```bash
python manage.py test -v 2
```

### Importar colección en Postman o Thunder Client

1. Importa el archivo `RutaSur_API_Postman_Collection.json`.
2. Verifica la variable `base_url` (`http://127.0.0.1:8000`).
3. Ejecuta las carpetas en orden (`01` a `08`): los scripts de test guardan automáticamente los tokens (`admin_token`, `tecnico_token`, `cliente_token`) y los IDs creados para validar todo el ciclo CRUD, las reglas de negocio (400), permisos por rol (401/403), recursos inexistentes (404) e integridad referencial (409).

---

## 7. Guion Sugerido para el Video Demostrativo (3–5 min)

1. **Estructura y configuración (30 s):** mostrar `settings.py` (DRF estrictamente JSON, SimpleJWT, variables `.env`), `models.py` (4 tablas + ForeignKeys `CASCADE`/`PROTECT`) y `backup_rutasur.sql`.
2. **Autenticación JWT y roles (1 min):** ejecutar en Postman/Thunder Client: petición sin token (`401`), login `admin_rutasur` (`200`), login `cliente_rutasur` y su rechazo en `POST` (`403`), login `tecnico_rutasur` y su rechazo en `DELETE` (`403`).
3. **CRUD y representación relacional JSON (1 min):** listar vehículos (mostrando `propietario_nombre`), filtrar categorías `?activa=true`, crear y consultar una orden mostrando `vehiculo_patente` y `categoria_nombre`.
4. **Validaciones de negocio y manejo de errores (1 min):** demostrar `400 Bad Request` (RUT inválido, año fuera de rango, `costo_total <= 0`, categoría inactiva `id=3`, orden `FINALIZADA` con diagnóstico corto), `404 Not Found` (ID `99999`) y `409 Conflict` al intentar borrar vehículo con órdenes (`PROTECT`).
5. **Cierre (30 s):** mostrar `python manage.py test -v 2` pasando en verde y cierre de sesión con `/api/auth/logout/`.
