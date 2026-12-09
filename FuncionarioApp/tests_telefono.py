"""DEF-21: una actividad debe aceptar el teléfono de un vecino con código de país (11 dígitos)."""
from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from AdminApp.models import Cargo, Delegacion
from CoordinadorApp.models import Item, Periodo
from FuncionarioApp.models import JuntaVecino, Registro, Subtipo, Territorio, Tipo, Vecino
from test_helpers import create_user


class TelefonoDeActividadTests(TestCase):
    def setUp(self):
        delegacion = Delegacion.objects.create(nombre='Delegación Teléfono')
        territorio = Territorio.objects.create(nombre='Territorio Teléfono', delegacion=delegacion)
        junta = JuntaVecino.objects.create(
            nombre='Junta Teléfono', domicilio_legal='Calle 1', fecha_constitucion='2012-01-01', numero_rpj=1,
            fecha_ingreso='2012-02-01', numero_registro=2, delegacion=delegacion, territorio=territorio,
        )
        self.vecino = Vecino.objects.create(
            rut='11111111-1', nombre='Marta', apellido='Rojas', telefono='+56 9 8765 4321',
            territorio=territorio, delegacion=delegacion, junta_vecino=junta,
        )
        self.usuario = create_user(
            email='telefono@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='funcionario'), delegacion=delegacion,
        )
        hoy = timezone.localdate()
        self.periodo = Periodo.objects.create(
            nombre='Período teléfono', fecha_inicio=date(hoy.year, 1, 1), fecha_fin=date(hoy.year, 12, 31),
            estado=Periodo.Estado.ABIERTO,
        )
        self.item = Item.objects.create(nombre='Ítem teléfono')
        self.tipo = Tipo.objects.create(nombre='Reunión')
        self.subtipo = Subtipo.objects.create(nombre='Junta', tipo=self.tipo)

    def test_registro_guarda_celular_con_codigo_de_pais(self):
        registro = Registro.objects.create(
            fecha=timezone.localdate(), item=self.item, periodo=self.periodo, descripcion='Visita',
            autor=self.usuario, tipo=self.tipo, subtipo=self.subtipo, vecino=self.vecino, telefono='56987654321',
        )
        registro.refresh_from_db()
        self.assertEqual(registro.telefono, '56987654321')

    def test_formulario_de_actividad_acepta_vecino_con_telefono_largo(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.post(reverse('funcionario:gestion_actividades'), {
            'action': 'guardar',
            'fecha': timezone.localdate().isoformat(),
            'periodo': self.periodo.pk,
            'item': self.item.pk,
            'tipo': self.tipo.pk,
            'subtipo': self.subtipo.pk,
            'vecino': self.vecino.pk,
            'contacto': 'Marta Rojas',
            'telefono': '56987654321',
            'descripcion': 'Actividad con teléfono largo',
            'clasificacion': 'ejecucion',
        })
        self.assertIn(respuesta.status_code, (200, 302))
        registro = Registro.objects.get(descripcion='Actividad con teléfono largo')
        self.assertEqual(registro.telefono, '56987654321')
