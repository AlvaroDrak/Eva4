# Registro de Desarrollo Asistido por IA (`DESARROLLO_IA.md`)

Este documento detalla cómo se utilizó inteligencia artificial como apoyo técnico en el diseño, codificación, aseguramiento de calidad y endurecimiento de seguridad de **RutaSur Fleet & Service API (`rutaSurAPI`)**, en alineación con el aprendizaje esperado **3.1** y el criterio de evaluación **3.1.2**.

---

## 1. Arquitectura y Modelado de Datos

Con apoyo de IA se diseñó la estructura modular del proyecto (`rutaSurAPI` + app `taller`) garantizando separación clara de responsabilidades:

- **`models.py`**: modelado relacional normalizado con 4 entidades (`Cliente`, `CategoriaServicio`, `Vehiculo`, `OrdenTrabajo`) respetando estrictamente las políticas referenciales solicitadas:
  - `Vehiculo.propietario` -> `on_delete=models.CASCADE` (`related_name="vehiculos"`).
  - `OrdenTrabajo.vehiculo` y `OrdenTrabajo.categoria` -> `on_delete=models.PROTECT` (`related_name="ordenes"`).
- **Optimización de consultas ORM**: uso sistemático de `select_related('propietario')` y `select_related('vehiculo', 'vehiculo__propietario', 'categoria')` en los ViewSets para eliminar el problema clásico de consultas **N+1** al serializar campos relacionales de lectura.

---

## 2. Recomendaciones de Seguridad Aplicadas (Criterio 3.1.2)

Durante el desarrollo se consultaron y aplicaron las siguientes recomendaciones de seguridad para APIs RESTful con Django REST Framework y JWT:

| Recomendación de Seguridad | Implementación en `rutaSurAPI` | Archivo |
| :--- | :--- | :--- |
| **Sin secretos en texto plano en el código fuente** | `SECRET_KEY`, `JWT_SIGNING_KEY` y credenciales MySQL se cargan exclusivamente desde `.env` mediante `python-dotenv`. Si falta `SECRET_KEY`, Django falla rápido con `ImproperlyConfigured`. `.env` está excluido en `.gitignore` y solo se versiona `.env.example`. | `rutaSurAPI/settings.py`, `.env.example`, `.gitignore` |
| **Tokens JWT de vida corta con rotación y lista negra** | `ACCESS_TOKEN_LIFETIME=30 min`, `REFRESH_TOKEN_LIFETIME=1 día`, `ROTATE_REFRESH_TOKENS=True`, `BLACKLIST_AFTER_ROTATION=True` y endpoint explícito `POST /api/auth/logout/` para revocar refresh tokens al cerrar sesión. | `rutaSurAPI/settings.py`, `taller/views.py` |
| **Principio de mínimo privilegio (Deny-by-Default)** | `DEFAULT_PERMISSION_CLASSES` configurado a `IsAuthenticated` globalmente. Ningún recurso de negocio queda expuesto sin autenticación JWT. | `rutaSurAPI/settings.py` |
| **Control de acceso basado en roles (RBAC)** | Permisos personalizados (`PermisoGestionTaller`, `PermisoCatalogoCategorias`) diferencian `Administrador`, `Tecnico` y `Cliente`, y asignan `Cliente` (solo lectura) como rol por defecto ante usuarios sin grupo. | `taller/permissions.py` |
| **Comunicación estrictamente JSON** | `DEFAULT_RENDERER_CLASSES = (JSONRenderer,)` y `DEFAULT_PARSER_CLASSES = (JSONParser,)`, evitando fuga de interfaz HTML/Browsable API en producción y asegurando `Content-Type: application/json` incluso en errores 404/500. | `rutaSurAPI/settings.py`, `rutaSurAPI/urls.py` |
| **Protección contra abuso y fuerza bruta (Throttling)** | `AnonRateThrottle` (`30/minute`) y `UserRateThrottle` (`120/minute`) configurables por variables de entorno. | `rutaSurAPI/settings.py` |
| **Cabeceras de seguridad HTTP y modo estricto SQL** | `SECURE_CONTENT_TYPE_NOSNIFF`, `X_FRAME_OPTIONS='DENY'`, cookies `HttpOnly`, HSTS/SSL en producción (`DEBUG=False`), y `STRICT_TRANS_TABLES` en MySQL. | `rutaSurAPI/settings.py` |
| **Manejo seguro de integridad referencial** | Un `ProtectedError` sin capturar provoca un error `500 Internal Server Error` que puede exponer trazas en desarrollo. Se implementó `custom_exception_handler` para devolver `409 Conflict` limpio en JSON. | `taller/exceptions.py` |

---

## 3. Validaciones de Negocio Asistidas por IA

La IA ayudó a detectar casos borde críticos en los serializadores de DRF (`taller/serializers.py`), particularmente en actualizaciones parciales (`PATCH`):

1. **Normalización antes de unicidad**:
   - `Cliente.rut`: se valida ausencia de espacios y presencia de guion verificador, luego se eliminan puntos y se convierte el dígito verificador a mayúscula (`16.789.456-k` -> `16789456-K`) antes de comprobar unicidad contra la base de datos.
   - `Vehiculo.patente`: se normaliza a mayúsculas y se valida formato alfanumérico de 6 a 10 caracteres antes de comprobar unicidad.
2. **Validaciones combinadas en `PATCH` (`OrdenTrabajoSerializer.validate`)**:
   - Si una orden existe en estado `INGRESADA` con un diagnóstico corto (`"Pendiente"`) y un cliente envía `PATCH {"estado": "FINALIZADA"}` sin incluir `diagnostico`, una validación ingenua solo sobre `attrs` fallaría en detectarlo. Por ello `validate()` combina `attrs` con `self.instance`, garantizando que la regla de cierre (>= 15 caracteres) y la verificación de categoría activa se cumplan tanto en `POST` como en `PUT` y `PATCH`.
3. **Validación de filtros por query params**:
   - El filtro `?activa=` en `/api/categorias/` y los filtros numéricos (`?propietario=`, `?vehiculo=`, `?categoria=`) validan su tipo y responden `400 Bad Request` en JSON en vez de lanzar errores 500 por conversión inválida.

---

## 4. Verificación y Pruebas Automatizadas

Con apoyo de IA se construyó:
- Una suite de **9 conjuntos de pruebas automatizadas** en `taller/tests.py` (`APITestCase`) que valida de forma repetible: carga mínima idempotente, ciclo completo JWT (login, `/me`, verify, refresh con rotación y rechazo de token antiguo, logout), permisos por rol (`401`/`403`), CRUD completo de los 4 recursos, todas las validaciones de campo y objeto (`400`), recursos inexistentes (`404`) e integridad `PROTECT` (`409`).
- Una colección completa de pruebas importable en Postman y Thunder Client (`RutaSur_API_Postman_Collection.json`) con aserciones automáticas por cada endpoint.
