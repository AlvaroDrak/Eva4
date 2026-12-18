from django.contrib import admin

from .models import CategoriaServicio, Cliente, OrdenTrabajo, Vehiculo


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'rut', 'nombre', 'correo', 'telefono')
    search_fields = ('rut', 'nombre', 'correo')


@admin.register(CategoriaServicio)
class CategoriaServicioAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'activa')
    list_filter = ('activa',)
    search_fields = ('nombre',)


@admin.register(Vehiculo)
class VehiculoAdmin(admin.ModelAdmin):
    list_display = ('id', 'patente', 'marca', 'modelo', 'anio', 'propietario')
    list_filter = ('marca', 'anio')
    search_fields = ('patente', 'marca', 'modelo', 'propietario__nombre')


@admin.register(OrdenTrabajo)
class OrdenTrabajoAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'folio',
        'vehiculo',
        'categoria',
        'costo_total',
        'estado',
        'fecha_creacion',
    )
    list_filter = ('estado', 'categoria')
    search_fields = ('folio', 'vehiculo__patente', 'diagnostico')
