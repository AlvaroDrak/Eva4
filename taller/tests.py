from django.core.management import call_command
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from .models import CategoriaServicio, Cliente, OrdenTrabajo, Vehiculo

TEST_DRF_SETTINGS = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    ),
    'DEFAULT_PARSER_CLASSES': (
        'rest_framework.parsers.JSONParser',
    ),
    'DEFAULT_THROTTLE_CLASSES': (),
    'EXCEPTION_HANDLER': 'taller.exceptions.custom_exception_handler',
    'DATETIME_FORMAT': '%Y-%m-%dT%H:%M:%S%z',
}


@override_settings(REST_FRAMEWORK=TEST_DRF_SETTINGS)
class RutaSurAPITestCase(APITestCase):
    """Pruebas integrales de autenticación JWT, roles, CRUD, validaciones y errores HTTP."""

    @classmethod
    def setUpTestData(cls):
        call_command('seed_data', verbosity=0)

    def _obtener_tokens(self, username: str, password: str) -> dict:
        resp = self.client.post(
            '/api/auth/token/',
            {'username': username, 'password': password},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp['Content-Type'], 'application/json')
        return resp.json()

    def _autenticar(self, username: str, password: str) -> dict:
        tokens = self._obtener_tokens(username, password)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        return tokens

    # ------------------------------------------------------------------
    # 1. Seed data y conteos mínimos
    # ------------------------------------------------------------------
    def test_seed_data_minimos_e_idempotencia(self):
        call_command('seed_data', verbosity=0)
        self.assertEqual(Cliente.objects.count(), 3)
        self.assertEqual(CategoriaServicio.objects.count(), 3)
        self.assertEqual(CategoriaServicio.objects.filter(activa=True).count(), 2)
        self.assertEqual(CategoriaServicio.objects.filter(activa=False).count(), 1)
        self.assertEqual(Vehiculo.objects.count(), 4)
        self.assertEqual(OrdenTrabajo.objects.count(), 6)
        estados = set(OrdenTrabajo.objects.values_list('estado', flat=True))
        self.assertEqual(estados, {'INGRESADA', 'EN_REPARACION', 'FINALIZADA'})

    # ------------------------------------------------------------------
    # 2. Autenticación JWT, rotación, logout y permisos por rol
    # ------------------------------------------------------------------
    def test_acceso_sin_token_retorna_401(self):
        for endpoint in [
            '/api/clientes/',
            '/api/categorias/',
            '/api/vehiculos/',
            '/api/ordenes/',
            '/api/auth/me/',
        ]:
            resp = self.client.get(endpoint)
            self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
            self.assertEqual(resp['Content-Type'], 'application/json')

    def test_ciclo_jwt_login_me_refresh_verify_logout(self):
        tokens = self._autenticar('admin_rutasur', 'AdminRutaSur2026!')
        self.assertEqual(tokens['usuario']['rol'], 'Administrador')

        # Perfil /me
        me = self.client.get('/api/auth/me/')
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.json()['rol'], 'Administrador')

        # Verificar access token
        verify = self.client.post(
            '/api/auth/token/verify/', {'token': tokens['access']}, format='json'
        )
        self.assertEqual(verify.status_code, status.HTTP_200_OK)

        # Refrescar token (con rotación y blacklist del anterior)
        refreshed = self.client.post(
            '/api/auth/token/refresh/', {'refresh': tokens['refresh']}, format='json'
        )
        self.assertEqual(refreshed.status_code, status.HTTP_200_OK)
        nuevo_refresh = refreshed.json()['refresh']

        # Reusar el refresh antiguo debe fallar (401)
        reuso = self.client.post(
            '/api/auth/token/refresh/', {'refresh': tokens['refresh']}, format='json'
        )
        self.assertEqual(reuso.status_code, status.HTTP_401_UNAUTHORIZED)

        # Logout revoca el nuevo refresh token
        logout = self.client.post(
            '/api/auth/logout/', {'refresh': nuevo_refresh}, format='json'
        )
        self.assertEqual(logout.status_code, status.HTTP_200_OK)

        despues_logout = self.client.post(
            '/api/auth/token/refresh/', {'refresh': nuevo_refresh}, format='json'
        )
        self.assertEqual(despues_logout.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_permisos_por_rol_cliente_y_tecnico(self):
        # Cliente: solo lectura
        self._autenticar('cliente_rutasur', 'ClienteRutaSur2026!')
        self.assertEqual(self.client.get('/api/ordenes/').status_code, status.HTTP_200_OK)
        resp_post_cliente = self.client.post(
            '/api/clientes/',
            {
                'rut': '19456789-8',
                'nombre': 'Intento Cliente',
                'correo': 'intento@rutasur.cl',
                'telefono': '+56911112222',
            },
            format='json',
        )
        self.assertEqual(resp_post_cliente.status_code, status.HTTP_403_FORBIDDEN)

        # Técnico: puede crear vehículos/órdenes, pero NO categorías ni DELETE
        self._autenticar('tecnico_rutasur', 'TecnicoRutaSur2026!')
        self.assertEqual(self.client.get('/api/categorias/').status_code, status.HTTP_200_OK)

        resp_cat = self.client.post(
            '/api/categorias/',
            {'nombre': 'Electricidad', 'descripcion': 'Sistema eléctrico', 'activa': True},
            format='json',
        )
        self.assertEqual(resp_cat.status_code, status.HTTP_403_FORBIDDEN)

        cliente = Cliente.objects.first()
        resp_veh = self.client.post(
            '/api/vehiculos/',
            {
                'patente': 'zzxx99',
                'marca': 'Ford',
                'modelo': 'Transit',
                'anio': 2024,
                'propietario': cliente.id,
            },
            format='json',
        )
        self.assertEqual(resp_veh.status_code, status.HTTP_201_CREATED)
        vehiculo_id = resp_veh.json()['id']

        resp_del = self.client.delete(f'/api/vehiculos/{vehiculo_id}/')
        self.assertEqual(resp_del.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------
    # 3. CRUD y validaciones de Cliente
    # ------------------------------------------------------------------
    def test_crud_y_validaciones_cliente(self):
        self._autenticar('admin_rutasur', 'AdminRutaSur2026!')

        # RUT con espacios -> 400
        resp_esp = self.client.post(
            '/api/clientes/',
            {
                'rut': '19456789 -8',
                'nombre': 'Cliente Espacios',
                'correo': 'espacios@rutasur.cl',
                'telefono': '+56999998888',
            },
            format='json',
        )
        self.assertEqual(resp_esp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('rut', resp_esp.json())

        # RUT sin guion -> 400
        resp_sin_guion = self.client.post(
            '/api/clientes/',
            {
                'rut': '194567898',
                'nombre': 'Cliente Sin Guion',
                'correo': 'singuion@rutasur.cl',
                'telefono': '+56999998888',
            },
            format='json',
        )
        self.assertEqual(resp_sin_guion.status_code, status.HTTP_400_BAD_REQUEST)

        # Creación válida con normalización (quita puntos y mayúsculas en DV)
        resp_ok = self.client.post(
            '/api/clientes/',
            {
                'rut': '16.789.456-k',
                'nombre': 'Flota Sur Ltda.',
                'correo': 'FLOTA@RUTASUR.CL',
                'telefono': '+56977776666',
            },
            format='json',
        )
        self.assertEqual(resp_ok.status_code, status.HTTP_201_CREATED)
        data = resp_ok.json()
        self.assertEqual(data['rut'], '16789456-K')
        self.assertEqual(data['correo'], 'flota@rutasur.cl')

        # Correo duplicado -> 400
        resp_dup = self.client.post(
            '/api/clientes/',
            {
                'rut': '19456789-8',
                'nombre': 'Otro Cliente',
                'correo': 'flota@rutasur.cl',
                'telefono': '+56977771111',
            },
            format='json',
        )
        self.assertEqual(resp_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # PATCH y DELETE
        cid = data['id']
        resp_patch = self.client.patch(
            f'/api/clientes/{cid}/', {'telefono': '+56955554444'}, format='json'
        )
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch.json()['telefono'], '+56955554444')

        resp_del = self.client.delete(f'/api/clientes/{cid}/')
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)

    # ------------------------------------------------------------------
    # 4. CRUD y filtro de Categorías de Servicio
    # ------------------------------------------------------------------
    def test_crud_y_filtro_categorias(self):
        self._autenticar('admin_rutasur', 'AdminRutaSur2026!')

        activas = self.client.get('/api/categorias/?activa=true')
        self.assertEqual(activas.status_code, status.HTTP_200_OK)
        self.assertEqual(len(activas.json()), 2)

        inactivas = self.client.get('/api/categorias/?activa=false')
        self.assertEqual(inactivas.status_code, status.HTTP_200_OK)
        self.assertEqual(len(inactivas.json()), 1)

        invalido = self.client.get('/api/categorias/?activa=quizas')
        self.assertEqual(invalido.status_code, status.HTTP_400_BAD_REQUEST)

        creada = self.client.post(
            '/api/categorias/',
            {
                'nombre': 'Diagnóstico Electrónico',
                'descripcion': 'Escaneo computarizado OBD-II y sensores.',
                'activa': True,
            },
            format='json',
        )
        self.assertEqual(creada.status_code, status.HTTP_201_CREATED)
        cat_id = creada.json()['id']

        actualizada = self.client.put(
            f'/api/categorias/{cat_id}/',
            {
                'nombre': 'Diagnóstico Electrónico Avanzado',
                'descripcion': 'Escaneo completo de centralitas.',
                'activa': True,
            },
            format='json',
        )
        self.assertEqual(actualizada.status_code, status.HTTP_200_OK)

        eliminada = self.client.delete(f'/api/categorias/{cat_id}/')
        self.assertEqual(eliminada.status_code, status.HTTP_204_NO_CONTENT)

    # ------------------------------------------------------------------
    # 5. CRUD, validaciones y representación relacional de Vehículo
    # ------------------------------------------------------------------
    def test_crud_y_validaciones_vehiculo(self):
        self._autenticar('admin_rutasur', 'AdminRutaSur2026!')
        cliente = Cliente.objects.first()

        # Año < 1960 -> 400
        resp_anio_bajo = self.client.post(
            '/api/vehiculos/',
            {
                'patente': 'ABCD12',
                'marca': 'Ford',
                'modelo': 'F100',
                'anio': 1955,
                'propietario': cliente.id,
            },
            format='json',
        )
        self.assertEqual(resp_anio_bajo.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('anio', resp_anio_bajo.json())

        # Año > 2027 -> 400
        resp_anio_alto = self.client.post(
            '/api/vehiculos/',
            {
                'patente': 'ABCD12',
                'marca': 'Tesla',
                'modelo': 'Semi',
                'anio': 2028,
                'propietario': cliente.id,
            },
            format='json',
        )
        self.assertEqual(resp_anio_alto.status_code, status.HTTP_400_BAD_REQUEST)

        # Patente corta -> 400
        resp_patente_corta = self.client.post(
            '/api/vehiculos/',
            {
                'patente': 'AB12',
                'marca': 'Kia',
                'modelo': 'Frontier',
                'anio': 2023,
                'propietario': cliente.id,
            },
            format='json',
        )
        self.assertEqual(resp_patente_corta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('patente', resp_patente_corta.json())

        # Creación válida: normaliza patente a mayúsculas y devuelve datos del propietario
        resp_ok = self.client.post(
            '/api/vehiculos/',
            {
                'patente': '  ab12cd  ',
                'marca': 'Nissan',
                'modelo': 'NP300',
                'anio': 2024,
                'propietario': cliente.id,
            },
            format='json',
        )
        self.assertEqual(resp_ok.status_code, status.HTTP_201_CREATED)
        vdata = resp_ok.json()
        self.assertEqual(vdata['patente'], 'AB12CD')
        self.assertEqual(vdata['propietario'], cliente.id)
        self.assertEqual(vdata['propietario_nombre'], cliente.nombre)
        self.assertEqual(vdata['propietario_rut'], cliente.rut)

        # GET detalle incluye información legible del propietario
        resp_get = self.client.get(f"/api/vehiculos/{vdata['id']}/")
        self.assertEqual(resp_get.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_get.json()['propietario_nombre'], cliente.nombre)

        # DELETE vehículo sin órdenes -> 204
        resp_del = self.client.delete(f"/api/vehiculos/{vdata['id']}/")
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)

    # ------------------------------------------------------------------
    # 6. CRUD, reglas de negocio y representación relacional de OrdenTrabajo
    # ------------------------------------------------------------------
    def test_crud_y_reglas_negocio_ordenes(self):
        self._autenticar('admin_rutasur', 'AdminRutaSur2026!')
        vehiculo = Vehiculo.objects.first()
        cat_activa = CategoriaServicio.objects.filter(activa=True).first()
        cat_inactiva = CategoriaServicio.objects.filter(activa=False).first()

        # costo_total <= 0 -> 400
        resp_costo = self.client.post(
            '/api/ordenes/',
            {
                'folio': 'OT-2026-9001',
                'vehiculo': vehiculo.id,
                'categoria': cat_activa.id,
                'diagnostico': 'Revisión general del tren delantero.',
                'costo_total': '0.00',
                'estado': 'INGRESADA',
            },
            format='json',
        )
        self.assertEqual(resp_costo.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('costo_total', resp_costo.json())

        # Categoría inactiva -> 400
        resp_inactiva = self.client.post(
            '/api/ordenes/',
            {
                'folio': 'OT-2026-9002',
                'vehiculo': vehiculo.id,
                'categoria': cat_inactiva.id,
                'diagnostico': 'Reparación de parachoques trasero completo.',
                'costo_total': '95000.00',
                'estado': 'INGRESADA',
            },
            format='json',
        )
        self.assertEqual(resp_inactiva.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('categoria', resp_inactiva.json())

        # Regla de cierre: FINALIZADA con diagnostico < 15 caracteres -> 400
        resp_cierre_invalido = self.client.post(
            '/api/ordenes/',
            {
                'folio': 'OT-2026-9003',
                'vehiculo': vehiculo.id,
                'categoria': cat_activa.id,
                'diagnostico': 'Todo listo',
                'costo_total': '50000.00',
                'estado': 'FINALIZADA',
            },
            format='json',
        )
        self.assertEqual(resp_cierre_invalido.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('diagnostico', resp_cierre_invalido.json())

        # Creación válida en estado INGRESADA
        resp_ok = self.client.post(
            '/api/ordenes/',
            {
                'folio': 'ot-2026-9004',
                'vehiculo': vehiculo.id,
                'categoria': cat_activa.id,
                'diagnostico': 'Pendiente',
                'costo_total': '89000.00',
                'estado': 'INGRESADA',
            },
            format='json',
        )
        self.assertEqual(resp_ok.status_code, status.HTTP_201_CREATED)
        odata = resp_ok.json()
        self.assertEqual(odata['folio'], 'OT-2026-9004')
        self.assertEqual(odata['vehiculo_patente'], vehiculo.patente)
        self.assertEqual(odata['categoria_nombre'], cat_activa.nombre)

        # PATCH a FINALIZADA sin actualizar diagnostico corto -> 400
        resp_patch_fail = self.client.patch(
            f"/api/ordenes/{odata['id']}/",
            {'estado': 'FINALIZADA'},
            format='json',
        )
        self.assertEqual(resp_patch_fail.status_code, status.HTTP_400_BAD_REQUEST)

        # PATCH cambiando a categoría inactiva -> 400
        resp_patch_inactiva = self.client.patch(
            f"/api/ordenes/{odata['id']}/",
            {'categoria': cat_inactiva.id},
            format='json',
        )
        self.assertEqual(resp_patch_inactiva.status_code, status.HTTP_400_BAD_REQUEST)

        # PATCH a FINALIZADA con diagnostico >= 15 caracteres -> 200
        resp_patch_ok = self.client.patch(
            f"/api/ordenes/{odata['id']}/",
            {
                'estado': 'FINALIZADA',
                'diagnostico': 'Se completó la mantención y pruebas en ruta sin novedades.',
            },
            format='json',
        )
        self.assertEqual(resp_patch_ok.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch_ok.json()['estado'], 'FINALIZADA')

        # DELETE orden -> 204
        resp_del = self.client.delete(f"/api/ordenes/{odata['id']}/")
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)

    # ------------------------------------------------------------------
    # 7. Errores 404 Not Found e integridad referencial (409 Conflict)
    # ------------------------------------------------------------------
    def test_404_recursos_inexistentes_y_protect_409(self):
        self._autenticar('admin_rutasur', 'AdminRutaSur2026!')

        for url in [
            '/api/clientes/99999/',
            '/api/categorias/99999/',
            '/api/vehiculos/99999/',
            '/api/ordenes/99999/',
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)
            self.assertEqual(resp['Content-Type'], 'application/json')

        # Intentar eliminar vehículo con órdenes asociadas (on_delete=PROTECT) -> 409
        vehiculo_con_ordenes = Vehiculo.objects.filter(ordenes__isnull=False).first()
        resp_protect_veh = self.client.delete(f'/api/vehiculos/{vehiculo_con_ordenes.id}/')
        self.assertEqual(resp_protect_veh.status_code, status.HTTP_409_CONFLICT)

        # Intentar eliminar categoría con órdenes asociadas (on_delete=PROTECT) -> 409
        cat_con_ordenes = CategoriaServicio.objects.filter(ordenes__isnull=False).first()
        resp_protect_cat = self.client.delete(f'/api/categorias/{cat_con_ordenes.id}/')
        self.assertEqual(resp_protect_cat.status_code, status.HTTP_409_CONFLICT)

        # Endpoint relacional /api/vehiculos/<pk>/ordenes/
        resp_rel = self.client.get(f'/api/vehiculos/{vehiculo_con_ordenes.id}/ordenes/')
        self.assertEqual(resp_rel.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(resp_rel.json()), 1)
