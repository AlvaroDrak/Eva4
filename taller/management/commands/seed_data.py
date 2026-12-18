from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction

from taller.models import CategoriaServicio, Cliente, OrdenTrabajo, Vehiculo


class Command(BaseCommand):
    help = (
        'Precarga roles, usuarios de prueba y datos mínimos requeridos '
        '(3 clientes, 3 categorías, 4 vehículos y 6 órdenes de trabajo).'
    )

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Roles (Grupos de Django para control de acceso JWT)
        grupo_admin, _ = Group.objects.get_or_create(name='Administrador')
        grupo_tecnico, _ = Group.objects.get_or_create(name='Tecnico')
        grupo_cliente, _ = Group.objects.get_or_create(name='Cliente')

        usuarios_config = [
            {
                'username': 'admin_rutasur',
                'email': 'admin@rutasur.cl',
                'password': 'AdminRutaSur2026!',
                'first_name': 'Administrador',
                'last_name': 'RutaSur',
                'is_staff': True,
                'is_superuser': True,
                'group': grupo_admin,
            },
            {
                'username': 'tecnico_rutasur',
                'email': 'tecnico@rutasur.cl',
                'password': 'TecnicoRutaSur2026!',
                'first_name': 'Javier',
                'last_name': 'Mendoza',
                'is_staff': False,
                'is_superuser': False,
                'group': grupo_tecnico,
            },
            {
                'username': 'cliente_rutasur',
                'email': 'cliente@rutasur.cl',
                'password': 'ClienteRutaSur2026!',
                'first_name': 'Camila',
                'last_name': 'Rojas',
                'is_staff': False,
                'is_superuser': False,
                'group': grupo_cliente,
            },
        ]

        for ucfg in usuarios_config:
            user, created = User.objects.get_or_create(
                username=ucfg['username'],
                defaults={
                    'email': ucfg['email'],
                    'first_name': ucfg['first_name'],
                    'last_name': ucfg['last_name'],
                    'is_staff': ucfg['is_staff'],
                    'is_superuser': ucfg['is_superuser'],
                },
            )
            if created:
                user.set_password(ucfg['password'])
                user.save()
            user.groups.set([ucfg['group']])

        # 2. Clientes (3 registros)
        clientes_data = [
            {
                'rut': '15234890-8',
                'nombre': 'Transportes Austral S.A.',
                'correo': 'contacto@transportesaustral.cl',
                'telefono': '+56981234567',
            },
            {
                'rut': '76543210-3',
                'nombre': 'Logística Patagónica Ltda.',
                'correo': 'operaciones@logisticapatagonica.cl',
                'telefono': '+56982345678',
            },
            {
                'rut': '18765432-7',
                'nombre': 'Camila Rojas Contreras',
                'correo': 'camila.rojas@rutasurcliente.cl',
                'telefono': '+56983456789',
            },
        ]
        clientes = {}
        for data in clientes_data:
            obj, _ = Cliente.objects.get_or_create(rut=data['rut'], defaults=data)
            clientes[data['rut']] = obj

        # 3. Categorías de Servicio (3 registros: 2 activas y 1 inactiva)
        categorias_data = [
            {
                'nombre': 'Mantención Preventiva',
                'descripcion': 'Cambio de aceite, filtros, revisión de niveles e inspección multipunto.',
                'activa': True,
            },
            {
                'nombre': 'Sistema de Frenos',
                'descripcion': 'Reemplazo de pastillas, rectificado de discos, purga y calibración.',
                'activa': True,
            },
            {
                'nombre': 'Desabolladura y Pintura',
                'descripcion': 'Servicio suspendido temporalmente por remodelación de cabina.',
                'activa': False,
            },
        ]
        categorias = {}
        for data in categorias_data:
            obj, _ = CategoriaServicio.objects.get_or_create(
                nombre=data['nombre'], defaults=data
            )
            categorias[data['nombre']] = obj

        # 4. Vehículos (4 registros vinculados a distintos clientes)
        vehiculos_data = [
            {
                'patente': 'KLPB45',
                'marca': 'Toyota',
                'modelo': 'Hilux',
                'anio': 2022,
                'propietario': clientes['15234890-8'],
            },
            {
                'patente': 'RTVS88',
                'marca': 'Mercedes-Benz',
                'modelo': 'Sprinter',
                'anio': 2021,
                'propietario': clientes['15234890-8'],
            },
            {
                'patente': 'GHJM23',
                'marca': 'Hyundai',
                'modelo': 'Porter',
                'anio': 2023,
                'propietario': clientes['76543210-3'],
            },
            {
                'patente': 'BCDF91',
                'marca': 'Chevrolet',
                'modelo': 'N400 Max',
                'anio': 2020,
                'propietario': clientes['18765432-7'],
            },
        ]
        vehiculos = {}
        for data in vehiculos_data:
            obj, _ = Vehiculo.objects.get_or_create(
                patente=data['patente'], defaults=data
            )
            vehiculos[data['patente']] = obj

        # 5. Órdenes de Trabajo (6 registros en los 3 estados)
        ordenes_data = [
            {
                'folio': 'OT-2026-0001',
                'vehiculo': vehiculos['KLPB45'],
                'categoria': categorias['Mantención Preventiva'],
                'diagnostico': 'Mantención de 40.000 km: cambio de aceite sintético 5W-30 y filtros.',
                'costo_total': Decimal('145000.00'),
                'estado': OrdenTrabajo.ESTADO_FINALIZADA,
            },
            {
                'folio': 'OT-2026-0002',
                'vehiculo': vehiculos['KLPB45'],
                'categoria': categorias['Sistema de Frenos'],
                'diagnostico': 'Desgaste severo en pastillas delanteras; pendiente reemplazo y purga.',
                'costo_total': Decimal('98500.00'),
                'estado': OrdenTrabajo.ESTADO_EN_REPARACION,
            },
            {
                'folio': 'OT-2026-0003',
                'vehiculo': vehiculos['RTVS88'],
                'categoria': categorias['Mantención Preventiva'],
                'diagnostico': 'Ingreso a revisión programada de flota comercial y escaneo OBD-II.',
                'costo_total': Decimal('185000.00'),
                'estado': OrdenTrabajo.ESTADO_INGRESADA,
            },
            {
                'folio': 'OT-2026-0004',
                'vehiculo': vehiculos['GHJM23'],
                'categoria': categorias['Sistema de Frenos'],
                'diagnostico': 'Cambio completo de balatas traseras y rectificado de tambores exitoso.',
                'costo_total': Decimal('132000.00'),
                'estado': OrdenTrabajo.ESTADO_FINALIZADA,
            },
            {
                'folio': 'OT-2026-0005',
                'vehiculo': vehiculos['GHJM23'],
                'categoria': categorias['Mantención Preventiva'],
                'diagnostico': 'Revisión de correa de distribución y reemplazo de líquido refrigerante.',
                'costo_total': Decimal('115000.00'),
                'estado': OrdenTrabajo.ESTADO_EN_REPARACION,
            },
            {
                'folio': 'OT-2026-0006',
                'vehiculo': vehiculos['BCDF91'],
                'categoria': categorias['Sistema de Frenos'],
                'diagnostico': 'Ruido metálico al frenar en rueda delantera izquierda; en evaluación inicial.',
                'costo_total': Decimal('75000.00'),
                'estado': OrdenTrabajo.ESTADO_INGRESADA,
            },
        ]
        for data in ordenes_data:
            OrdenTrabajo.objects.get_or_create(folio=data['folio'], defaults=data)

        self.stdout.write(
            self.style.SUCCESS(
                'Datos iniciales precargados correctamente: '
                f'{User.objects.count()} usuarios, '
                f'{Cliente.objects.count()} clientes, '
                f'{CategoriaServicio.objects.count()} categorías, '
                f'{Vehiculo.objects.count()} vehículos, '
                f'{OrdenTrabajo.objects.count()} órdenes de trabajo.'
            )
        )
