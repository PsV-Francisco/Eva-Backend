from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from AdminApp.models import Cargo, Historial
from CoordinadorApp.models import Desempeno, Item, Periodo
from test_helpers import create_user


class PlanificacionPonderacionesTests(TestCase):
    """HU-05: metas y ponderaciones por funcionario; la planificación debe sumar 100 %."""

    def setUp(self):
        self.coordinator = create_user(
            email='coordinador-hu05@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='coordinador'),
        )
        self.employee = create_user(
            email='funcionario-hu05@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='funcionario'),
        )
        self.period = Periodo.objects.create(
            nombre='T4 2026', fecha_inicio='2026-10-01', fecha_fin='2026-12-31',
            estado=Periodo.Estado.ABIERTO,
        )
        self.rows = [
            Desempeno.objects.create(
                usuario=self.employee, periodo=self.period, meta=10, ponderacion=ponderacion,
                item=Item.objects.create(nombre=f'Ítem {n}'),
            )
            for n, ponderacion in enumerate((Decimal('40'), Decimal('30'), Decimal('20')), start=1)
        ]
        self.client.force_login(self.coordinator)
        self.url = reverse('coordinador:ponderaciones')

    def plan(self, weights, metas=None, notes=''):
        data = {'plan_periodo': self.period.pk, 'plan_usuario': self.employee.pk}
        metas = metas or [12] * len(weights)
        for row, weight, meta in zip(self.rows, weights, metas):
            data[f'meta_{row.pk}'] = meta
            data[f'ponderacion_{row.pk}'] = weight
            data[f'observaciones_{row.pk}'] = notes
        return self.client.post(self.url, data)

    def test_muestra_formulario_editable_en_periodo_abierto(self):
        response = self.client.get(self.url)

        self.assertContains(response, 'Guardar planificaci')
        self.assertContains(response, 'Incompleta')
        # Los campos numéricos deben venir con punto decimal (es-cl usa coma y el input queda vacío).
        self.assertContains(response, f'name="ponderacion_{self.rows[0].pk}" value="40.00"')
        self.assertContains(response, f'name="meta_{self.rows[0].pk}" value="10.00"')

    def test_bloquea_planificacion_que_no_suma_100(self):
        response = self.plan(['40', '30', '20'])

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Debe ser exactamente 100 %')
        self.assertContains(response, 'falta 10.00 %')
        self.assertFalse(Historial.objects.filter(accion__startswith='Editar metas').exists())

    def test_bloquea_planificacion_que_excede_100(self):
        response = self.plan(['50', '40', '20'])

        self.assertContains(response, 'sobra 10.00 %')
        self.assertEqual(Desempeno.objects.get(pk=self.rows[0].pk).ponderacion, Decimal('40'))

    def test_bloquea_meta_no_positiva_sin_guardar_nada(self):
        response = self.plan(['50', '30', '20'], metas=[0, 5, 5])

        self.assertContains(response, 'la meta debe ser un número mayor que 0')
        self.assertEqual(Desempeno.objects.get(pk=self.rows[1].pk).meta, Decimal('10'))

    def test_guarda_planificacion_exacta_y_registra_bitacora(self):
        response = self.plan(['50', '30', '20'], notes='Ajuste T4')

        self.assertRedirects(response, self.url)
        row = Desempeno.objects.get(pk=self.rows[0].pk)
        self.assertEqual(row.ponderacion, Decimal('50'))
        self.assertEqual(row.meta, Decimal('12'))
        self.assertEqual(row.observaciones, 'Ajuste T4')
        entries = Historial.objects.filter(accion='Editar metas por usuario, ítem y período')
        self.assertEqual(entries.count(), 3)
        entry = entries.get(entidad_afectada=f'Desempeno:{row.pk}')
        self.assertEqual(entry.autor, self.coordinator)
        self.assertEqual(entry.periodo, self.period)
        self.assertNotEqual(entry.valor_anterior, entry.valor_nuevo)

    def test_periodo_cerrado_es_solo_lectura(self):
        Periodo.objects.filter(pk=self.period.pk).update(estado=Periodo.Estado.CERRADO)

        self.assertNotContains(self.client.get(self.url), 'Guardar planificaci')
        response = self.plan(['50', '30', '20'])
        self.assertContains(response, 'solo lectura')

    def test_funcionario_no_puede_modificar_planificacion(self):
        self.client.force_login(self.employee)

        response = self.plan(['50', '30', '20'])

        self.assertNotEqual(response.status_code, 200)
        self.assertEqual(Desempeno.objects.get(pk=self.rows[0].pk).ponderacion, Decimal('40'))
