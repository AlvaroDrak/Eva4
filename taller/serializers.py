import re

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import CategoriaServicio, Cliente, OrdenTrabajo, Vehiculo
from .permissions import obtener_rol_usuario

RUT_PATTERN = re.compile(r'^\d{7,8}-[0-9K]$')
PATENTE_PATTERN = re.compile(r'^[A-Z0-9]{6,10}$')


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Emite tokens JWT incluyendo el rol del usuario en los claims y en la respuesta."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['username'] = user.username
        token['rol'] = obtener_rol_usuario(user)
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['usuario'] = {
            'id': self.user.id,
            'username': self.user.username,
            'email': self.user.email,
            'rol': obtener_rol_usuario(self.user),
        }
        return data


class LogoutSerializer(serializers.Serializer):
    """Valida el refresh token enviado para revocar la sesión JWT."""

    refresh = serializers.CharField(required=True)


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ['id', 'rut', 'nombre', 'correo', 'telefono']
        read_only_fields = ['id']

    def validate_rut(self, value: str) -> str:
        if any(ch.isspace() for ch in value):
            raise serializers.ValidationError(
                'El RUT no debe contener espacios en blanco (ejemplo válido: 15234890-8).'
            )
        if '-' not in value:
            raise serializers.ValidationError(
                'El RUT debe incluir el guion verificador (ejemplo válido: 15234890-8).'
            )

        normalizado = value.replace('.', '').upper()
        if not RUT_PATTERN.fullmatch(normalizado):
            raise serializers.ValidationError(
                'Formato de RUT inválido. Debe tener 7 u 8 dígitos, guion y dígito verificador (0-9 o K).'
            )

        qs = Cliente.objects.filter(rut__iexact=normalizado)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Ya existe un cliente registrado con este RUT.')

        return normalizado

    def validate_nombre(self, value: str) -> str:
        nombre = value.strip()
        if len(nombre) < 3:
            raise serializers.ValidationError('El nombre del cliente debe tener al menos 3 caracteres.')
        return nombre

    def validate_correo(self, value: str) -> str:
        correo = value.strip().lower()
        qs = Cliente.objects.filter(correo__iexact=correo)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Ya existe un cliente registrado con este correo electrónico.')
        return correo

    def validate_telefono(self, value: str) -> str:
        telefono = value.strip()
        if len(telefono) < 7:
            raise serializers.ValidationError('El teléfono debe tener al menos 7 caracteres.')
        return telefono


class CategoriaServicioSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaServicio
        fields = ['id', 'nombre', 'descripcion', 'activa']
        read_only_fields = ['id']

    def validate_nombre(self, value: str) -> str:
        nombre = value.strip()
        if len(nombre) < 3:
            raise serializers.ValidationError('El nombre de la categoría debe tener al menos 3 caracteres.')
        qs = CategoriaServicio.objects.filter(nombre__iexact=nombre)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Ya existe una categoría de servicio con este nombre.')
        return nombre

    def validate_descripcion(self, value: str) -> str:
        descripcion = value.strip()
        if not descripcion:
            raise serializers.ValidationError('La descripción no puede estar vacía.')
        return descripcion


class VehiculoSerializer(serializers.ModelSerializer):
    propietario_nombre = serializers.CharField(source='propietario.nombre', read_only=True)
    propietario_rut = serializers.CharField(source='propietario.rut', read_only=True)

    class Meta:
        model = Vehiculo
        fields = [
            'id',
            'patente',
            'marca',
            'modelo',
            'anio',
            'propietario',
            'propietario_nombre',
            'propietario_rut',
        ]
        read_only_fields = ['id', 'propietario_nombre', 'propietario_rut']

    def validate_patente(self, value: str) -> str:
        normalizada = value.strip().upper()
        if not PATENTE_PATTERN.fullmatch(normalizada):
            raise serializers.ValidationError(
                'La patente debe contener entre 6 y 10 caracteres alfanuméricos sin espacios ni símbolos.'
            )

        qs = Vehiculo.objects.filter(patente__iexact=normalizada)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Ya existe un vehículo registrado con esta patente.')

        return normalizada

    def validate_anio(self, value: int) -> int:
        if value < 1960 or value > 2027:
            raise serializers.ValidationError(
                'El año del vehículo debe estar comprendido entre 1960 y 2027.'
            )
        return value

    def validate_marca(self, value: str) -> str:
        marca = value.strip()
        if not marca:
            raise serializers.ValidationError('La marca no puede estar vacía.')
        return marca

    def validate_modelo(self, value: str) -> str:
        modelo = value.strip()
        if not modelo:
            raise serializers.ValidationError('El modelo no puede estar vacío.')
        return modelo


class OrdenTrabajoSerializer(serializers.ModelSerializer):
    vehiculo_patente = serializers.CharField(source='vehiculo.patente', read_only=True)
    vehiculo_marca = serializers.CharField(source='vehiculo.marca', read_only=True)
    vehiculo_modelo = serializers.CharField(source='vehiculo.modelo', read_only=True)
    propietario_nombre = serializers.CharField(
        source='vehiculo.propietario.nombre', read_only=True
    )
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)
    categoria_activa = serializers.BooleanField(source='categoria.activa', read_only=True)

    class Meta:
        model = OrdenTrabajo
        fields = [
            'id',
            'folio',
            'vehiculo',
            'vehiculo_patente',
            'vehiculo_marca',
            'vehiculo_modelo',
            'propietario_nombre',
            'categoria',
            'categoria_nombre',
            'categoria_activa',
            'diagnostico',
            'costo_total',
            'estado',
            'fecha_creacion',
        ]
        read_only_fields = [
            'id',
            'fecha_creacion',
            'vehiculo_patente',
            'vehiculo_marca',
            'vehiculo_modelo',
            'propietario_nombre',
            'categoria_nombre',
            'categoria_activa',
        ]

    def validate_folio(self, value: str) -> str:
        folio = value.strip().upper()
        if not folio:
            raise serializers.ValidationError('El folio no puede estar vacío.')
        qs = OrdenTrabajo.objects.filter(folio__iexact=folio)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Ya existe una orden de trabajo con este folio.')
        return folio

    def validate_costo_total(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError(
                'El costo_total debe ser estrictamente mayor a 0.'
            )
        return value

    def validate_categoria(self, value: CategoriaServicio) -> CategoriaServicio:
        if not value.activa:
            raise serializers.ValidationError(
                f'La categoría "{value.nombre}" se encuentra inactiva (activa=False) y no puede asociarse a órdenes de trabajo.'
            )
        return value

    def validate(self, attrs):
        categoria = attrs.get(
            'categoria',
            getattr(self.instance, 'categoria', None),
        )
        if categoria is not None and not categoria.activa:
            raise serializers.ValidationError(
                {
                    'categoria': (
                        f'La categoría "{categoria.nombre}" se encuentra inactiva (activa=False) '
                        'y no permite registrar ni actualizar órdenes de trabajo.'
                    )
                }
            )

        estado = attrs.get(
            'estado',
            getattr(self.instance, 'estado', OrdenTrabajo.ESTADO_INGRESADA),
        )
        diagnostico = attrs.get(
            'diagnostico',
            getattr(self.instance, 'diagnostico', ''),
        )

        if estado == OrdenTrabajo.ESTADO_FINALIZADA and len(diagnostico.strip()) < 15:
            raise serializers.ValidationError(
                {
                    'diagnostico': (
                        'No se permite registrar o actualizar una orden en estado FINALIZADA '
                        'si el diagnóstico tiene menos de 15 caracteres.'
                    )
                }
            )

        return attrs
