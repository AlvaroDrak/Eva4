from django.db import models


class Cliente(models.Model):
    """Registro maestro de propietarios de vehículos."""

    rut = models.CharField(max_length=15, unique=True)
    nombre = models.CharField(max_length=120)
    correo = models.EmailField(unique=True)
    telefono = models.CharField(max_length=25)

    class Meta:
        db_table = 'taller_cliente'
        ordering = ['id']
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'

    def __str__(self):
        return f"{self.nombre} ({self.rut})"


class CategoriaServicio(models.Model):
    """Catálogo maestro de servicios ofrecidos por el taller."""

    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField()
    activa = models.BooleanField(default=True)

    class Meta:
        db_table = 'taller_categoriaservicio'
        ordering = ['id']
        verbose_name = 'Categoría de Servicio'
        verbose_name_plural = 'Categorías de Servicio'

    def __str__(self):
        estado = 'Activa' if self.activa else 'Inactiva'
        return f"{self.nombre} ({estado})"


class Vehiculo(models.Model):
    """Vehículos registrados asociados a un propietario (Cliente)."""

    patente = models.CharField(max_length=10, unique=True)
    marca = models.CharField(max_length=60)
    modelo = models.CharField(max_length=60)
    anio = models.IntegerField()
    propietario = models.ForeignKey(
        Cliente,
        on_delete=models.CASCADE,
        related_name='vehiculos',
    )

    class Meta:
        db_table = 'taller_vehiculo'
        ordering = ['id']
        verbose_name = 'Vehículo'
        verbose_name_plural = 'Vehículos'

    def __str__(self):
        return f"{self.patente} - {self.marca} {self.modelo} ({self.anio})"


class OrdenTrabajo(models.Model):
    """Órdenes de trabajo asociadas a un Vehículo y una Categoría de Servicio."""

    ESTADO_INGRESADA = 'INGRESADA'
    ESTADO_EN_REPARACION = 'EN_REPARACION'
    ESTADO_FINALIZADA = 'FINALIZADA'

    ESTADOS = [
        (ESTADO_INGRESADA, 'Ingresada'),
        (ESTADO_EN_REPARACION, 'En Reparación'),
        (ESTADO_FINALIZADA, 'Finalizada'),
    ]

    folio = models.CharField(max_length=30, unique=True)
    vehiculo = models.ForeignKey(
        Vehiculo,
        on_delete=models.PROTECT,
        related_name='ordenes',
    )
    categoria = models.ForeignKey(
        CategoriaServicio,
        on_delete=models.PROTECT,
        related_name='ordenes',
    )
    diagnostico = models.TextField()
    costo_total = models.DecimalField(max_digits=12, decimal_places=2)
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default=ESTADO_INGRESADA,
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'taller_ordentrabajo'
        ordering = ['-fecha_creacion', '-id']
        verbose_name = 'Orden de Trabajo'
        verbose_name_plural = 'Órdenes de Trabajo'

    def __str__(self):
        return f"{self.folio} - {self.vehiculo.patente} [{self.estado}]"
