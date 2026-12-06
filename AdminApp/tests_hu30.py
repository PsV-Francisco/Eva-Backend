"""HU-30 / RF-036: bitácora de auditoría inmutable."""
import unittest

from django.core.exceptions import ValidationError
from django.db import DatabaseError, connection, transaction
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from AdminApp.audit import registrar_historial
from AdminApp.models import Cargo, Historial
from CoordinadorApp.models import Periodo
from test_helpers import BitacoraFlushMixin, create_user


class BitacoraInmutableTests(TestCase):
    def setUp(self):
        self.admin = create_user(
            email='admin-hu30@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='admin'),
        )
        self.entry = registrar_historial(
            actor=self.admin, action='Editar metas por usuario, ítem y período',
            entity='Desempeno:1', before={'meta': '10.00'}, after={'meta': '12.00'},
        )

    def test_guarda_usuario_fecha_accion_entidad_y_valores(self):
        entry = Historial.objects.get(pk=self.entry.pk)

        self.assertEqual(entry.autor, self.admin)
        self.assertIsNotNone(entry.fecha_modificacion)
        self.assertEqual(entry.accion, 'Editar metas por usuario, ítem y período')
        self.assertEqual(entry.entidad_afectada, 'Desempeno:1')
        self.assertEqual(entry.valor_anterior, {'meta': '10.00'})
        self.assertEqual(entry.valor_nuevo, {'meta': '12.00'})

    def test_no_se_puede_editar_un_registro(self):
        self.entry.accion = 'Acción alterada'
        with self.assertRaises(ValidationError):
            self.entry.save()

    def test_no_se_puede_borrar_un_registro(self):
        with self.assertRaises(ValidationError):
            self.entry.delete()

    def test_no_se_puede_editar_ni_borrar_de_forma_masiva(self):
        with self.assertRaises(ValidationError):
            Historial.objects.filter(pk=self.entry.pk).update(accion='Alterada')
        with self.assertRaises(ValidationError):
            Historial.objects.all().delete()
        self.assertEqual(Historial.objects.get(pk=self.entry.pk).accion, self.entry.accion)

    def test_eliminar_periodo_vacio_conserva_su_bitacora(self):
        periodo = Periodo.objects.create(nombre='Período vacío', fecha_inicio='2027-01-01', fecha_fin='2027-03-31')
        log = registrar_historial(actor=self.admin, action='Crear período', entity=f'Periodo:{periodo.pk}', period=periodo)

        periodo_id = periodo.pk
        periodo.delete()

        log = Historial.objects.get(pk=log.pk)
        self.assertEqual(log.accion, 'Crear período')
        self.assertEqual(log.entidad_afectada, f'Periodo:{periodo_id}')
        self.assertIsNone(log.periodo)

    def test_consulta_de_bitacora_es_solo_lectura(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse('administracion:historial'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Desempeno:1')
        self.assertNotContains(response, 'historial/1/editar')
        self.assertNotContains(response, 'historial/1/eliminar')
        self.client.post(reverse('administracion:historial'), {'accion': 'Alterada'})
        self.assertEqual(Historial.objects.get(pk=self.entry.pk).accion, self.entry.accion)


@unittest.skipIf(connection.vendor == 'sqlite', 'Los triggers de la bitácora existen solo en MariaDB/MySQL.')
class BitacoraInmutableEnBaseDeDatosTests(BitacoraFlushMixin, TransactionTestCase):
    """Aunque alguien ejecute SQL directo (fuera de Django), la base rechaza el cambio."""

    def setUp(self):
        self.admin = create_user(email='admin-hu30-db@sgr.test', password='Sgr-Test-Password-418!')
        self.periodo = Periodo.objects.create(nombre='Período trigger', fecha_inicio='2027-04-01', fecha_fin='2027-06-30')
        self.entry = registrar_historial(actor=self.admin, action='Crear período', entity='Periodo:x', period=self.periodo)

    def test_sql_directo_update_es_rechazado(self):
        with self.assertRaises(DatabaseError):
            with transaction.atomic(), connection.cursor() as cursor:
                cursor.execute("UPDATE historial SET accion = 'alterada' WHERE ID = %s", [self.entry.pk])
        self.assertEqual(Historial.objects.get(pk=self.entry.pk).accion, 'Crear período')

    def test_sql_directo_delete_es_rechazado(self):
        with self.assertRaises(DatabaseError):
            with transaction.atomic(), connection.cursor() as cursor:
                cursor.execute('DELETE FROM historial WHERE ID = %s', [self.entry.pk])
        self.assertTrue(Historial.objects.filter(pk=self.entry.pk).exists())

    def test_eliminar_periodo_vacio_sigue_funcionando(self):
        self.periodo.delete()

        self.assertIsNone(Historial.objects.get(pk=self.entry.pk).periodo_id)
