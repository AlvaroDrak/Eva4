from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def error_404_json(request, exception):
    return JsonResponse(
        {'detail': 'El recurso o ruta solicitada no existe.'},
        status=404,
    )


def error_500_json(request):
    return JsonResponse(
        {'detail': 'Error interno del servidor.'},
        status=500,
    )


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('taller.urls')),
]

handler404 = error_404_json
handler500 = error_500_json
