from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView

from .views import (
    CategoriaServicioViewSet,
    ClienteViewSet,
    CustomTokenObtainPairView,
    LogoutAPIView,
    OrdenTrabajoViewSet,
    PerfilUsuarioAPIView,
    VehiculoViewSet,
)

router = DefaultRouter()
router.register(r'clientes', ClienteViewSet, basename='cliente')
router.register(r'categorias', CategoriaServicioViewSet, basename='categoria')
router.register(r'vehiculos', VehiculoViewSet, basename='vehiculo')
router.register(r'ordenes', OrdenTrabajoViewSet, basename='orden')

urlpatterns = [
    # Endpoints de autenticación JWT
    path('auth/token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('auth/logout/', LogoutAPIView.as_view(), name='token_logout'),
    path('auth/me/', PerfilUsuarioAPIView.as_view(), name='auth_me'),
    # Endpoints RESTful de recursos
    path('', include(router.urls)),
]
