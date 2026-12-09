"""
Pruebas de API (casos PA-01 a PA-13 del Plan de Pruebas).

Cubren la API REST con JWT agregada en la última etapa (Django REST Framework,
SimpleJWT y drf-spectacular) y los servicios JSON internos que usan los modales
de edición del sistema.
"""
import json
from datetime import date

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from AdminApp.models import Cargo, Delegacion
from CoordinadorApp.models import Item, Periodo
from FuncionarioApp.models import JuntaVecino, Registro, Subtipo, Territorio, Tipo
from test_helpers import create_user

PASSWORD = 'Sgr-Test-Password-418!'


class ApiJwtTests(TestCase):
    """PA-01 a PA-05 y PA-13: emisión, renovación y límite de intentos de tokens JWT."""

    def setUp(self):
        cache.clear()
        self.usuario = create_user(email='api@sgr.test', password=PASSWORD, cargo=Cargo.objects.create(nombre='funcionario'))

    def _token(self, email='api@sgr.test', password=PASSWORD):
        return self.client.post(
            reverse('token_obtain_pair'), {'email': email, 'password': password}, content_type='application/json',
        )

    def test_pa01_credenciales_validas_entregan_access_y_refresh(self):
        respuesta = self._token()
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(set(datos), {'access', 'refresh'})
        self.assertEqual(len(datos['access'].split('.')), 3)

    def test_pa02_credenciales_invalidas_responden_401(self):
        for email, password in (('api@sgr.test', 'clave-incorrecta'), ('noexiste@sgr.test', PASSWORD), ('', '')):
            with self.subTest(email=email):
                respuesta = self._token(email, password)
                self.assertIn(respuesta.status_code, (400, 401))
                self.assertNotIn('access', respuesta.json())

    def test_pa03_cuenta_desactivada_no_recibe_token(self):
        self.usuario.is_active = False
        self.usuario.save(update_fields=['is_active'])
        self.assertEqual(self._token().status_code, 401)

    def test_pa04_refresh_entrega_un_nuevo_access(self):
        refresh = self._token().json()['refresh']
        respuesta = self.client.post(reverse('token_refresh'), {'refresh': refresh}, content_type='application/json')
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('access', respuesta.json())

        invalido = self.client.post(reverse('token_refresh'), {'refresh': 'abc.def.ghi'}, content_type='application/json')
        self.assertEqual(invalido.status_code, 401)

    def test_pa05_token_solo_acepta_post(self):
        self.assertEqual(self.client.get(reverse('token_obtain_pair')).status_code, 405)

    def test_pa13_intentos_repetidos_se_limitan_con_429(self):
        estados = [self._token('api@sgr.test', f'incorrecta-{n}').status_code for n in range(25)]
        self.assertEqual(estados[0], 401)
        self.assertIn(429, estados)
        self.assertEqual(self._token().status_code, 429)


class ApiDocumentacionTests(TestCase):
    """PA-06 y PA-07: el esquema OpenAPI y Swagger exigen autenticación."""

    def setUp(self):
        cache.clear()
        create_user(email='docs@sgr.test', password=PASSWORD)

    def test_pa06_esquema_y_swagger_rechazan_anonimos(self):
        for nombre in ('schema', 'swagger-ui'):
            with self.subTest(nombre=nombre):
                self.assertIn(self.client.get(reverse(nombre)).status_code, (401, 403))

    def test_pa07_esquema_con_jwt_es_openapi_valido(self):
        token = self.client.post(
            reverse('token_obtain_pair'), {'email': 'docs@sgr.test', 'password': PASSWORD}, content_type='application/json',
        ).json()['access']
        respuesta = self.client.get(reverse('schema'), {'format': 'json'}, HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(respuesta.status_code, 200)
        esquema = json.loads(respuesta.content)
        self.assertTrue(esquema['openapi'].startswith('3.'))
        self.assertIn('/api/token/', esquema['paths'])
        self.assertIn('jwtAuth', esquema['components']['securitySchemes'])

        con_token_falso = self.client.get(reverse('schema'), HTTP_AUTHORIZATION='Bearer token.falso.123')
        self.assertEqual(con_token_falso.status_code, 401)


class ServiciosJsonInternosTests(TestCase):
    """PA-08 a PA-12: contrato de los servicios JSON que usan los modales."""

    def setUp(self):
        cargo = Cargo.objects.create(nombre='funcionario')
        self.d1 = Delegacion.objects.create(nombre='Delegación A')
        self.d2 = Delegacion.objects.create(nombre='Delegación B')
        self.t1 = Territorio.objects.create(nombre='Territorio A', delegacion=self.d1)
        self.t2 = Territorio.objects.create(nombre='Territorio B', delegacion=self.d2)
        self.ana = create_user(email='ana@sgr.test', password=PASSWORD, cargo=cargo, delegacion=self.d1)
        self.beto = create_user(email='beto@sgr.test', password=PASSWORD, cargo=cargo, delegacion=self.d2)
        self.tipo = Tipo.objects.create(nombre='Reunión')
        self.subtipo = Subtipo.objects.create(nombre='Junta', tipo=self.tipo)
        self.periodo = Periodo.objects.create(
            nombre='Período API', fecha_inicio=date(2026, 10, 1), fecha_fin=date(2026, 12, 31), estado=Periodo.Estado.ABIERTO,
        )
        self.item = Item.objects.create(nombre='Ítem API')
        self.registro_ana = Registro.objects.create(
            fecha=date(2026, 12, 7), item=self.item, periodo=self.periodo, descripcion='Actividad de Ana',
            autor=self.ana, tipo=self.tipo, subtipo=self.subtipo,
        )
        self.junta_b = JuntaVecino.objects.create(
            nombre='Junta B', domicilio_legal='Calle B 1', fecha_constitucion='2012-01-01', numero_rpj=11,
            fecha_ingreso='2012-02-01', numero_registro=22, delegacion=self.d2, territorio=self.t2,
        )

    def test_pa08_detalle_de_actividad_propia_entrega_json(self):
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse('funcionario:detalle_registro_json', args=[self.registro_ana.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta['Content-Type'], 'application/json')
        datos = respuesta.json()
        self.assertEqual(datos.get('descripcion'), 'Actividad de Ana')

    def test_pa09_actividad_de_otro_funcionario_responde_404(self):
        self.client.force_login(self.beto)
        respuesta = self.client.get(reverse('funcionario:detalle_registro_json', args=[self.registro_ana.pk]))
        self.assertEqual(respuesta.status_code, 404)

        edicion = self.client.post(
            reverse('funcionario:editar_registro_ajax', args=[self.registro_ana.pk]),
            data=json.dumps({'descripcion': 'Cambiada por otro'}), content_type='application/json',
        )
        self.assertEqual(edicion.status_code, 404)
        self.registro_ana.refresh_from_db()
        self.assertEqual(self.registro_ana.descripcion, 'Actividad de Ana')

    def test_pa10_organizacion_de_otra_delegacion_responde_404(self):
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse('funcionario:detalle_junta_json', args=[self.junta_b.pk]))
        self.assertEqual(respuesta.status_code, 404)

        self.client.force_login(self.beto)
        propia = self.client.get(reverse('funcionario:detalle_junta_json', args=[self.junta_b.pk]))
        self.assertEqual(propia.status_code, 200)
        self.assertEqual(propia.json()['nombre'], 'Junta B')

    def test_pa11_metodos_no_permitidos_y_json_invalido(self):
        self.client.force_login(self.ana)
        detalle = reverse('funcionario:detalle_registro_json', args=[self.registro_ana.pk])
        edicion = reverse('funcionario:editar_registro_ajax', args=[self.registro_ana.pk])
        self.assertEqual(self.client.post(detalle).status_code, 405)
        self.assertEqual(self.client.get(edicion).status_code, 405)

        invalido = self.client.post(edicion, data='{no es json', content_type='application/json')
        self.assertIn(invalido.status_code, (200, 400))
        self.registro_ana.refresh_from_db()
        self.assertEqual(self.registro_ana.descripcion, 'Actividad de Ana')

    def test_pa12_catalogos_responden_con_la_forma_esperada(self):
        self.client.force_login(self.ana)
        territorios = self.client.get(reverse('funcionario:territorios_por_delegacion', args=[self.d1.pk])).json()
        self.assertEqual(territorios, {'territorios': [{'pk': self.t1.pk, 'nombre': 'Territorio A'}]})

        subtipos = self.client.get(reverse('funcionario:subtipos_por_tipo', args=[self.tipo.pk])).json()
        self.assertEqual([s['nombre'] for s in subtipos['subtipos']], ['Junta'])

        vacio = self.client.get(reverse('funcionario:territorios_por_delegacion', args=[999999])).json()
        self.assertEqual(vacio, {'territorios': []})
