from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import CategoriaServicio, Cliente, OrdenTrabajo, Vehiculo
from .permissions import (
    PermisoCatalogoCategorias,
    PermisoGestionTaller,
    obtener_rol_usuario,
)
from .serializers import (
    CategoriaServicioSerializer,
    ClienteSerializer,
    CustomTokenObtainPairSerializer,
    LogoutSerializer,
    OrdenTrabajoSerializer,
    VehiculoSerializer,
)


class CustomTokenObtainPairView(TokenObtainPairView):
    """Genera par de tokens JWT (access y refresh) con información de rol."""

    permission_classes = [AllowAny]
    serializer_class = CustomTokenObtainPairSerializer


class LogoutAPIView(APIView):
    """Revoca el refresh token añadiéndolo a la lista negra (blacklist)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data['refresh'])
            token.blacklist()
        except TokenError:
            return Response(
                {'detail': 'El refresh token es inválido o ya fue revocado.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {'detail': 'Sesión cerrada correctamente. Token revocado.'},
            status=status.HTTP_200_OK,
        )


class PerfilUsuarioAPIView(APIView):
    """Retorna el perfil y el rol del usuario autenticado mediante JWT."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response(
            {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'nombre': user.get_full_name() or user.username,
                'rol': obtener_rol_usuario(user),
            },
            status=status.HTTP_200_OK,
        )


class ClienteViewSet(viewsets.ModelViewSet):
    """CRUD completo de Clientes en formato JSON."""

    queryset = Cliente.objects.all().order_by('id')
    serializer_class = ClienteSerializer
    permission_classes = [IsAuthenticated, PermisoGestionTaller]

    def get_queryset(self):
        qs = super().get_queryset()
        rut = self.request.query_params.get('rut')
        if rut:
            qs = qs.filter(rut__icontains=rut.strip())
        return qs

    @action(detail=True, methods=['get'], url_path='vehiculos')
    def vehiculos(self, request, pk=None):
        """Lista todos los vehículos pertenecientes a un cliente específico."""
        cliente = self.get_object()
        vehiculos_qs = cliente.vehiculos.select_related('propietario').order_by('id')
        serializer = VehiculoSerializer(vehiculos_qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CategoriaServicioViewSet(viewsets.ModelViewSet):
    """CRUD completo del catálogo de Categorías de Servicio con filtro opcional por estado activo."""

    queryset = CategoriaServicio.objects.all().order_by('id')
    serializer_class = CategoriaServicioSerializer
    permission_classes = [IsAuthenticated, PermisoCatalogoCategorias]

    def get_queryset(self):
        qs = super().get_queryset()
        activa_param = self.request.query_params.get('activa')
        if activa_param is not None:
            valor = activa_param.strip().lower()
            if valor in ('true', '1', 'si', 'yes'):
                qs = qs.filter(activa=True)
            elif valor in ('false', '0', 'no'):
                qs = qs.filter(activa=False)
            else:
                raise ValidationError(
                    {'activa': 'Valor inválido para el filtro activa. Use true o false.'}
                )
        return qs


class VehiculoViewSet(viewsets.ModelViewSet):
    """CRUD completo de Vehículos vinculados a Clientes mediante ForeignKey."""

    queryset = Vehiculo.objects.select_related('propietario').order_by('id')
    serializer_class = VehiculoSerializer
    permission_classes = [IsAuthenticated, PermisoGestionTaller]

    def get_queryset(self):
        qs = super().get_queryset()
        propietario_id = self.request.query_params.get('propietario')
        patente = self.request.query_params.get('patente')
        if propietario_id:
            if not propietario_id.isdigit():
                raise ValidationError({'propietario': 'El parámetro propietario debe ser un ID numérico.'})
            qs = qs.filter(propietario_id=int(propietario_id))
        if patente:
            qs = qs.filter(patente__icontains=patente.strip().upper())
        return qs

    @action(detail=True, methods=['get'], url_path='ordenes')
    def ordenes(self, request, pk=None):
        """Lista todas las órdenes de trabajo asociadas a un vehículo específico."""
        vehiculo = self.get_object()
        ordenes_qs = vehiculo.ordenes.select_related(
            'vehiculo', 'vehiculo__propietario', 'categoria'
        ).order_by('-fecha_creacion', '-id')
        serializer = OrdenTrabajoSerializer(ordenes_qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class OrdenTrabajoViewSet(viewsets.ModelViewSet):
    """CRUD completo de Órdenes de Trabajo con validaciones de negocio e integridad."""

    queryset = OrdenTrabajo.objects.select_related(
        'vehiculo', 'vehiculo__propietario', 'categoria'
    ).order_by('-fecha_creacion', '-id')
    serializer_class = OrdenTrabajoSerializer
    permission_classes = [IsAuthenticated, PermisoGestionTaller]

    def get_queryset(self):
        qs = super().get_queryset()
        estado = self.request.query_params.get('estado')
        vehiculo_id = self.request.query_params.get('vehiculo')
        categoria_id = self.request.query_params.get('categoria')
        patente = self.request.query_params.get('patente')

        if estado:
            qs = qs.filter(estado=estado.strip().upper())
        if vehiculo_id:
            if not vehiculo_id.isdigit():
                raise ValidationError({'vehiculo': 'El parámetro vehiculo debe ser un ID numérico.'})
            qs = qs.filter(vehiculo_id=int(vehiculo_id))
        if categoria_id:
            if not categoria_id.isdigit():
                raise ValidationError({'categoria': 'El parámetro categoria debe ser un ID numérico.'})
            qs = qs.filter(categoria_id=int(categoria_id))
        if patente:
            qs = qs.filter(vehiculo__patente__iexact=patente.strip().upper())
        return qs
