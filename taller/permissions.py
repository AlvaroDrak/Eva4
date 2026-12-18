from rest_framework.permissions import SAFE_METHODS, BasePermission

ROL_ADMIN = 'Administrador'
ROL_TECNICO = 'Tecnico'
ROL_CLIENTE = 'Cliente'


def obtener_rol_usuario(user) -> str | None:
    """Determina el rol principal del usuario autenticado aplicando mínimo privilegio."""
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser or user.groups.filter(name=ROL_ADMIN).exists():
        return ROL_ADMIN
    if user.groups.filter(name=ROL_TECNICO).exists():
        return ROL_TECNICO
    if user.groups.filter(name=ROL_CLIENTE).exists():
        return ROL_CLIENTE
    return ROL_CLIENTE


class PermisoGestionTaller(BasePermission):
    """
    Control de acceso por rol para Clientes, Vehículos y Órdenes de Trabajo:
    - Administrador: CRUD completo (GET, POST, PUT, PATCH, DELETE).
    - Tecnico: lectura, creación y actualización (GET, POST, PUT, PATCH); sin DELETE.
    - Cliente: solo lectura (GET, HEAD, OPTIONS).
    """

    message = 'No tienes permisos suficientes para realizar esta operación con tu rol actual.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        rol = obtener_rol_usuario(request.user)
        if rol == ROL_ADMIN:
            return True
        if rol == ROL_TECNICO:
            return request.method in (*SAFE_METHODS, 'POST', 'PUT', 'PATCH')
        if rol == ROL_CLIENTE:
            return request.method in SAFE_METHODS
        return False


class PermisoCatalogoCategorias(BasePermission):
    """
    Control de acceso por rol para Categorías de Servicio:
    - Administrador: CRUD completo (GET, POST, PUT, PATCH, DELETE).
    - Tecnico y Cliente: solo lectura (GET, HEAD, OPTIONS).
    """

    message = 'Solo el rol Administrador puede crear, modificar o eliminar categorías de servicio.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        rol = obtener_rol_usuario(request.user)
        if rol == ROL_ADMIN:
            return True
        return request.method in SAFE_METHODS
