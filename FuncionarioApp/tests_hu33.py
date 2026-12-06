import json

from django.test import TestCase
from django.urls import reverse

from AdminApp.models import Cargo, Delegacion, Historial
from FuncionarioApp.models import JuntaVecino as JuntaVecinos, Territorio
from test_helpers import create_user


class OrganizacionComunitariaTests(TestCase):
    """HU-33: crear, consultar, modificar y desactivar organizaciones comunitarias."""

    def setUp(self):
        self.delegation = Delegacion.objects.create(nombre='Delegación HU-33')
        self.territory = Territorio.objects.create(nombre='Territorio HU-33', delegacion=self.delegation)
        self.user = create_user(
            email='funcionario-hu33@sgr.test',
            password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='funcionario'),
            delegacion=self.delegation,
        )
        self.client.force_login(self.user)

    def payload(self, **overrides):
        data = {
            'tipo': JuntaVecinos.Tipo.JUNTA_VECINOS,
            'nombre': 'Junta Villa Las Rosas',
            'domicilio_legal': 'Los Aromos 123',
            'socios_activos': '45',
            'fecha_constitucion': '2010-03-15',
            'numero_rpj': '1234',
            'fecha_ingreso': '2010-05-02',
            'numero_registro': '567',
            'delegacion': self.delegation.pk,
            'territorio': self.territory.pk,
            'estado': JuntaVecinos.Estado.ACTIVADO,
        }
        data.update(overrides)
        return data

    def test_crear_genera_codigo_y_registra_bitacora(self):
        response = self.client.post(reverse('funcionario:juntas'), self.payload())

        self.assertRedirects(response, reverse('funcionario:juntas'))
        junta = JuntaVecinos.objects.get(nombre='Junta Villa Las Rosas')
        self.assertEqual(junta.codigo, f'OC-{junta.pk:06d}')
        self.assertEqual(junta.estado, JuntaVecinos.Estado.ACTIVADO)
        self.assertTrue(Historial.objects.filter(entidad_afectada=f'JuntaVecino:{junta.pk}').exists())

    def test_socios_activos_es_opcional(self):
        self.client.post(reverse('funcionario:juntas'), self.payload(socios_activos=''))

        self.assertIsNone(JuntaVecinos.objects.get().socios_activos)

    def test_listado_muestra_codigo_tipo_y_estado(self):
        self.client.post(reverse('funcionario:juntas'), self.payload(tipo=JuntaVecinos.Tipo.ADULTO_MAYOR))
        junta = JuntaVecinos.objects.get()

        response = self.client.get(reverse('funcionario:juntas'))

        self.assertContains(response, junta.codigo)
        self.assertContains(response, 'Club de adulto mayor')
        self.assertContains(response, 'Activa')
        self.assertContains(self.client.get(reverse('funcionario:juntas'), {'q': junta.codigo}), junta.nombre)

    def test_modificar_por_ajax_guarda_cambios(self):
        self.client.post(reverse('funcionario:juntas'), self.payload())
        junta = JuntaVecinos.objects.get()
        body = {
            'nombre': 'Junta Villa Las Rosas Norte', 'domicilio_legal': 'Los Aromos 125',
            'tipo': JuntaVecinos.Tipo.CULTURAL, 'estado': JuntaVecinos.Estado.ACTIVADO,
            'socios_activos': 50, 'fecha_constitucion': '2010-03-15', 'numero_rpj': 1234,
            'fecha_ingreso': '2010-05-02', 'numero_registro': 567,
            'delegacion_id': self.delegation.pk, 'territorio_id': self.territory.pk,
        }

        response = self.client.post(
            reverse('funcionario:editar_junta_ajax', args=[junta.pk]),
            data=json.dumps(body), content_type='application/json',
        )

        self.assertEqual(response.status_code, 200, response.content)
        junta.refresh_from_db()
        self.assertEqual(junta.nombre, 'Junta Villa Las Rosas Norte')
        self.assertEqual(junta.tipo, JuntaVecinos.Tipo.CULTURAL)
        self.assertEqual(junta.socios_activos, 50)

    def test_modificar_por_ajax_rechaza_nombre_vacio(self):
        self.client.post(reverse('funcionario:juntas'), self.payload())
        junta = JuntaVecinos.objects.get()

        response = self.client.post(
            reverse('funcionario:editar_junta_ajax', args=[junta.pk]),
            data=json.dumps({'nombre': '', 'domicilio_legal': 'x'}), content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

    def test_desactivar_y_reactivar(self):
        self.client.post(reverse('funcionario:juntas'), self.payload())
        junta = JuntaVecinos.objects.get()
        url = reverse('funcionario:junta_desactivar', args=[junta.pk])

        self.client.post(url)
        junta.refresh_from_db()
        self.assertEqual(junta.estado, JuntaVecinos.Estado.DESACTIVADO)
        self.assertTrue(Historial.objects.filter(accion='Desactivar junta de vecinos').exists())

        self.client.post(url)
        junta.refresh_from_db()
        self.assertEqual(junta.estado, JuntaVecinos.Estado.ACTIVADO)

    def test_organizacion_desactivada_no_se_ofrece_a_nuevos_vecinos(self):
        self.client.post(reverse('funcionario:juntas'), self.payload())
        junta = JuntaVecinos.objects.get()
        self.client.post(reverse('funcionario:junta_desactivar', args=[junta.pk]))

        response = self.client.get(
            reverse('funcionario:juntas_por_delegacion_vecino', args=[self.delegation.pk]),
        )

        self.assertNotContains(response, junta.nombre)

    def test_no_permite_crear_en_delegacion_no_autorizada(self):
        otra = Delegacion.objects.create(nombre='Delegación ajena')
        territorio = Territorio.objects.create(nombre='Territorio ajeno', delegacion=otra)

        response = self.client.post(
            reverse('funcionario:juntas'),
            self.payload(delegacion=otra.pk, territorio=territorio.pk),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(JuntaVecinos.objects.exists())
        self.assertNotIn(otra, response.context['form'].fields['delegacion'].queryset)

    def test_editar_sin_cambiar_fechas_no_las_desplaza(self):
        self.client.post(reverse('funcionario:juntas'), self.payload(fecha_constitucion='2010-03-15T14:00'))
        junta = JuntaVecinos.objects.get()
        original = junta.fecha_constitucion
        detalle = self.client.get(reverse('funcionario:detalle_junta_json', args=[junta.pk])).json()

        for _ in range(2):  # guardar dos veces seguidas desde el modal
            body = dict(detalle, delegacion_id=self.delegation.pk, territorio_id=self.territory.pk)
            self.client.post(
                reverse('funcionario:editar_junta_ajax', args=[junta.pk]),
                data=json.dumps(body), content_type='application/json',
            )
            detalle = self.client.get(reverse('funcionario:detalle_junta_json', args=[junta.pk])).json()

        junta.refresh_from_db()
        self.assertEqual(junta.fecha_constitucion, original)
        self.assertEqual(detalle['fecha_constitucion'], '2010-03-15T14:00')
