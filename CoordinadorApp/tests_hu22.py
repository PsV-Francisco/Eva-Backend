"""HU-22 / RF-031: evolución semanal/mensual, trimestres cerrados congelados y navegación cargo -> funcionario."""
from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from AdminApp.models import Cargo, ParametroSistema
from CoordinadorApp.models import Desempeno, Item, Periodo
from CoordinadorApp.services import cortes_periodo, evolucion_periodo, resumen_cumplimiento
from FuncionarioApp.models import Registro, Subtipo, Tipo
from SupervisorApp.models import Evidencia
from test_helpers import create_user


class AnalisisTrimestralTests(TestCase):
    def setUp(self):
        self.cargo_funcionario = Cargo.objects.create(nombre='funcionario')
        self.cargo_delegado = Cargo.objects.create(nombre='delegado')
        self.coordinador = create_user(
            email='coordinador-hu22@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='coordinador'),
        )
        self.ana = create_user(email='ana-hu22@sgr.test', password='Sgr-Test-Password-418!',
                               cargo=self.cargo_funcionario, first_name='Ana', last_name='Rojas')
        self.beto = create_user(email='beto-hu22@sgr.test', password='Sgr-Test-Password-418!',
                                cargo=self.cargo_delegado, first_name='Beto', last_name='Soto')
        self.periodo = Periodo.objects.create(
            nombre='T3 2026', fecha_inicio=date(2026, 7, 1), fecha_fin=date(2026, 9, 30),
            estado=Periodo.Estado.ABIERTO,
        )
        self.item = Item.objects.create(nombre='Ingreso de Actividades')
        self.tipo = Tipo.objects.create(nombre='Terreno')
        self.subtipo = Subtipo.objects.create(nombre='Visita', tipo=self.tipo)
        self.meta_ana = Desempeno.objects.create(usuario=self.ana, item=self.item, periodo=self.periodo, meta=10, ponderacion=100)
        Desempeno.objects.create(usuario=self.beto, item=self.item, periodo=self.periodo, meta=10, ponderacion=100)
        for dia in (date(2026, 7, 2), date(2026, 7, 3), date(2026, 7, 15), date(2026, 8, 20)):
            self.actividad(self.ana, dia)
        self.actividad(self.beto, date(2026, 9, 10))
        self.client.force_login(self.coordinador)

    def actividad(self, usuario, fecha):
        evidencia = Evidencia.objects.create(archivo='evidencias/respaldo.pdf', estado=Evidencia.Estado.APROBADA)
        return Registro.objects.create(
            fecha=fecha, item=self.item, periodo=self.periodo, descripcion='Visita a terreno',
            autor=usuario, tipo=self.tipo, subtipo=self.subtipo, estado=Registro.Estado.VALIDADA,
            evidencia=evidencia, genera_puntaje='SI', contacto='Vecino de prueba', telefono=987654321,
        )

    def test_cortes_semanales_y_mensuales(self):
        semanales = cortes_periodo(self.periodo, 'semanal', hoy=date(2026, 12, 1))
        mensuales = cortes_periodo(self.periodo, 'mensual', hoy=date(2026, 12, 1))

        self.assertEqual(semanales[0][1], date(2026, 7, 5))  # primer domingo
        self.assertEqual(semanales[-1][1], date(2026, 9, 30))
        self.assertEqual([corte for _, corte in mensuales], [date(2026, 7, 31), date(2026, 8, 31), date(2026, 9, 30)])

    def test_evolucion_mensual_acumula_puntos(self):
        desempenos = Desempeno.objects.filter(periodo=self.periodo)

        filas = evolucion_periodo(self.periodo, desempenos, granularidad='mensual', hoy=date(2026, 12, 1))

        self.assertEqual([fila['puntos_periodo'] for fila in filas], [3, 1, 1])
        self.assertEqual([fila['puntos_acumulados'] for fila in filas], [3, 4, 5])
        # Ana 30 % y Beto 0 % en julio -> promedio 15 %; al cierre Ana 40 % y Beto 10 % -> 25 %.
        self.assertEqual(filas[0]['promedio_avance_real'], Decimal('15.00'))
        self.assertEqual(filas[-1]['promedio_avance_real'], Decimal('25.00'))
        self.assertEqual(filas[-1]['promedio_esperado'], Decimal('100.00'))

    def test_ultimo_corte_coincide_con_el_tablero(self):
        desempenos = list(Desempeno.objects.filter(periodo=self.periodo).select_related('periodo', 'usuario', 'item'))
        filas = evolucion_periodo(self.periodo, desempenos, granularidad='semanal', hoy=date(2026, 12, 1))
        tablero = [resumen_cumplimiento([d])['avance_real'] for d in desempenos]

        self.assertEqual(filas[-1]['promedio_avance_real'], sum(tablero) / len(tablero))

    def test_navegacion_de_cargo_a_funcionario(self):
        url = reverse('coordinador:tendencias')
        base = {'trimestre': self.periodo.pk, 'vista': 'mensual'}

        global_view = self.client.get(url, base)
        self.assertContains(global_view, 'Totales por cargo')
        self.assertContains(global_view, f'cargo={self.cargo_funcionario.pk}')

        por_cargo = self.client.get(url, {**base, 'cargo': self.cargo_funcionario.pk})
        self.assertEqual([f['usuario'] for f in por_cargo.context['funcionarios_analisis']], [self.ana])
        self.assertContains(por_cargo, f'funcionario={self.ana.pk}')

        detalle = self.client.get(url, {**base, 'cargo': self.cargo_funcionario.pk, 'funcionario': self.ana.pk})
        self.assertEqual(detalle.context['detalle_funcionario']['usuario'], self.ana)
        self.assertContains(detalle, 'DETALLE DEL FUNCIONARIO')
        self.assertContains(detalle, '40,00 %')

    def test_trimestre_cerrado_usa_reglas_congeladas(self):
        Periodo.objects.filter(pk=self.periodo.pk).update(
            estado=Periodo.Estado.CERRADO, semaforo_rojo=50, semaforo_ambar=70,
            umbral_delegacion=30, tope_cumplimiento=110,
        )
        # Las reglas actuales cambian después del cierre; el trimestre cerrado no debe verse afectado.
        ParametroSistema.objects.create(clave=ParametroSistema.Clave.UMBRAL_DELEGACION, valor=90, vigente_desde='2026-01-01')

        response = self.client.get(reverse('coordinador:tendencias'), {'trimestre': self.periodo.pk})

        self.assertContains(response, 'resultados congelados')
        self.assertEqual(response.context['reglas_analisis']['delegacion'], Decimal('30'))
        fila_ana = next(f for f in self.client.get(
            reverse('coordinador:tendencias'), {'trimestre': self.periodo.pk, 'cargo': self.cargo_funcionario.pk},
        ).context['funcionarios_analisis'])
        self.assertEqual(fila_ana['clasificacion'], 'sobre')  # 40 % >= umbral congelado 30 %, aunque hoy sea 90 %
        serie = next(row for row in response.context['series'] if row['periodo'].pk == self.periodo.pk)
        self.assertTrue(serie['congelado'])
        self.assertEqual(serie['umbral'], Decimal('30'))

    def test_trimestre_cerrado_no_admite_cambios_en_metas(self):
        Periodo.objects.filter(pk=self.periodo.pk).update(estado=Periodo.Estado.CERRADO)
        self.meta_ana.refresh_from_db()
        self.meta_ana.meta = 20

        with self.assertRaises(Exception):
            self.meta_ana.save()

    def test_por_defecto_analiza_el_trimestre_en_curso_y_no_uno_futuro(self):
        Periodo.objects.create(
            nombre='Futuro', fecha_inicio=date(2099, 1, 1), fecha_fin=date(2099, 3, 31),
            estado=Periodo.Estado.ABIERTO,
        )

        response = self.client.get(reverse('coordinador:tendencias'))

        self.assertEqual(response.context['periodo_analisis'], self.periodo)
