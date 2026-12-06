"""Solicitudes de autorización de períodos cerrados: el solicitante es el usuario de Coordinación."""
from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from AdminApp.models import Cargo, Historial
from CoordinadorApp.models import Periodo, SolicitudAutorizacionPeriodo
from CoordinadorApp.services import authorization_for
from test_helpers import create_user


class SolicitudAutorizacionTests(TestCase):
    def setUp(self):
        self.coordinador = create_user(
            email='coordinador-aut@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='coordinador'), first_name='Marcelo',
        )
        self.admin = create_user(
            email='admin-aut@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='admin'),
        )
        self.funcionario = create_user(
            email='funcionario-aut@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='funcionario'),
        )
        self.periodo = Periodo.objects.create(
            nombre='T3 2026', fecha_inicio='2026-07-01', fecha_fin='2026-09-30',
            estado=Periodo.Estado.CERRADO,
        )

    def solicitar(self):
        self.client.force_login(self.coordinador)
        return self.client.post(reverse('coordinador:solicitudes_autorizacion'), {
            'periodo': self.periodo.pk, 'funcionarios': [self.funcionario.pk],
            'motivo': 'Corregir la meta de un funcionario por error de digitación.',
        })

    def test_coordinador_puede_solicitar_sin_ser_vecino(self):
        response = self.solicitar()

        self.assertRedirects(response, reverse('coordinador:solicitudes_autorizacion'))
        solicitud = SolicitudAutorizacionPeriodo.objects.get()
        self.assertEqual(solicitud.solicitante, self.coordinador)
        self.assertEqual(solicitud.estado, SolicitudAutorizacionPeriodo.Estado.PENDIENTE)
        self.assertContains(self.client.get(reverse('coordinador:solicitudes_autorizacion')), 'Pendiente')

    def test_administrador_ve_al_solicitante_y_aprueba(self):
        self.solicitar()
        solicitud = SolicitudAutorizacionPeriodo.objects.get()
        self.client.force_login(self.admin)

        bandeja = self.client.get(reverse('administracion:solicitudes-autorizacion'))
        self.assertContains(bandeja, 'Marcelo')
        self.assertNotContains(bandeja, 'None')

        vence = (timezone.localtime() + timedelta(days=2)).strftime('%Y-%m-%dT%H:%M')
        self.client.post(reverse('administracion:solicitudes-autorizacion'), {
            'solicitud_id': solicitud.pk, 'action': 'aprobar', 'vence_en': vence, 'comentario': 'Aprobado.',
        })

        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudAutorizacionPeriodo.Estado.APROBADA)
        self.assertEqual(authorization_for(self.coordinador, self.periodo, funcionario=self.funcionario), solicitud)
        self.assertTrue(Historial.objects.filter(accion='Aprobar autorización de período').exists())

    def test_administrador_rechaza_con_motivo_sin_fecha(self):
        self.solicitar()
        solicitud = SolicitudAutorizacionPeriodo.objects.get()
        self.client.force_login(self.admin)

        self.client.post(reverse('administracion:solicitudes-autorizacion'), {
            'solicitud_id': solicitud.pk, 'action': 'rechazar', 'comentario': 'No corresponde.',
        })

        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudAutorizacionPeriodo.Estado.RECHAZADA)
        self.assertEqual(solicitud.comentario_aprobador, 'No corresponde.')
        self.assertTrue(Historial.objects.filter(accion='Rechazar autorización de período').exists())

    def test_coordinador_cancela_su_solicitud_pendiente(self):
        self.solicitar()
        solicitud = SolicitudAutorizacionPeriodo.objects.get()

        self.client.post(reverse('coordinador:solicitudes_autorizacion'), {'action': 'cancelar', 'solicitud_id': solicitud.pk})

        solicitud.refresh_from_db()
        self.assertEqual(solicitud.estado, SolicitudAutorizacionPeriodo.Estado.CANCELADA)



class ListadoSoloLecturaTests(TestCase):
    """En Administración › Compromisos, un compromiso con evidencia no ofrece "Editar" (daría un error)."""

    def test_compromiso_con_evidencia_es_solo_lectura_en_el_listado(self):
        from AdminApp.models import Delegacion
        from DelegadoApp.models import Agenda, Compromiso
        from FuncionarioApp.models import Subtipo, Tipo
        from SupervisorApp.models import Evidencia

        delegacion = Delegacion.objects.create(nombre='Delegación lista')
        periodo = Periodo.objects.create(nombre='Abierto', fecha_inicio='2026-01-01', fecha_fin='2026-12-31')
        agenda = Agenda.objects.create(delegacion=delegacion, periodo=periodo)
        tipo = Tipo.objects.create(nombre='Tipo lista')
        subtipo = Subtipo.objects.create(nombre='Subtipo lista', tipo=tipo)
        comunes = {'agenda': agenda, 'fecha_compromiso': timezone.now() + timedelta(days=2), 'tipo': tipo, 'subtipo': subtipo}
        con_evidencia = Compromiso.objects.create(descripcion='Con evidencia', **comunes)
        con_evidencia.evidencia = Evidencia.objects.create(archivo='evidencias/x.pdf')
        con_evidencia.save()
        editable = Compromiso.objects.create(descripcion='Sin evidencia', **comunes)
        self.client.force_login(self.admin)

        response = self.client.get(reverse('administracion:compromisos'), {'delegacion': 'todas'})

        self.assertContains(response, 'Solo lectura')
        self.assertContains(response, reverse('administracion:compromiso-editar', args=[editable.pk]))
        self.assertNotContains(response, reverse('administracion:compromiso-editar', args=[con_evidencia.pk]))

    def setUp(self):
        self.admin = create_user(email='admin-lista@sgr.test', password='Sgr-Test-Password-418!', cargo=Cargo.objects.create(nombre='admin'))
