"""
Pruebas unitarias (caja blanca) de las reglas de negocio puras del SGR.

Cada función se prueba aislada, sin base de datos, con una tabla de casos
(valor de entrada -> resultado esperado). Corresponden a los casos PU-01 a PU-10
del Plan de Pruebas.
"""
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils import timezone

from CoordinadorApp.services import (
    _porcentaje,
    _semaforo,
    clasificar_umbral,
    dias_habiles,
    porcentaje_esperado,
    validate_authorization_expiry,
)
from FuncionarioApp.models import (
    MAX_ACTIVIDADES_DIARIAS,
    fecha_cierre_semanal,
    limite_diario_actividades,
    normalizar_telefono,
    periodo_semanal_abierto,
    validar_y_normalizar_rut,
)

SANTIAGO = ZoneInfo('America/Santiago')


class PU01ValidacionRutTests(SimpleTestCase):
    """PU-01: validación y normalización del RUT con módulo 11."""

    def test_rut_validos_se_normalizan(self):
        casos = (
            ('12.345.678-5', '12345678-5'),
            ('12345678-5', '12345678-5'),
            (' 12345678-5 ', '12345678-5'),
            ('11.111.111-1', '11111111-1'),
            ('7.654.321-6', '7654321-6'),
            ('10.000.013-k', '10000013-K'),
            ('10000013-K', '10000013-K'),
            ('5.126.663-3', '5126663-3'),
        )
        for entrada, esperado in casos:
            with self.subTest(entrada=entrada):
                self.assertEqual(validar_y_normalizar_rut(entrada), esperado)

    def test_rut_con_digito_verificador_incorrecto(self):
        for entrada in ('12.345.678-9', '11111111-2', '10000013-0', '7654321-K'):
            with self.subTest(entrada=entrada):
                with self.assertRaisesMessage(ValidationError, 'dígito verificador'):
                    validar_y_normalizar_rut(entrada)

    def test_rut_con_formato_invalido(self):
        for entrada in ('123456-7', '123456789-0', '12345678', '12345678-', 'ABCDEFGH-1', '12345678-55', '12,345,678-5'):
            with self.subTest(entrada=entrada):
                with self.assertRaisesMessage(ValidationError, 'Formato de RUT inválido'):
                    validar_y_normalizar_rut(entrada)

    def test_rut_vacio_es_obligatorio(self):
        for entrada in ('', '   ', None):
            with self.subTest(entrada=entrada):
                with self.assertRaisesMessage(ValidationError, 'obligatorio'):
                    validar_y_normalizar_rut(entrada)


class PU02TelefonoTests(SimpleTestCase):
    """PU-02: el teléfono se guarda solo con dígitos."""

    def test_normaliza_telefonos(self):
        casos = (
            ('+56 9 1234 5678', '56912345678'),
            ('(51) 220-0000', '512200000'),
            ('912345678', '912345678'),
            ('', ''),
            (None, ''),
        )
        for entrada, esperado in casos:
            with self.subTest(entrada=entrada):
                self.assertEqual(normalizar_telefono(entrada), esperado)


class PU03TopeDiarioTests(SimpleTestCase):
    """PU-03: tope diario de actividades por funcionario (por defecto 7)."""

    def test_tope_por_defecto_y_personalizado(self):
        casos = (
            (SimpleNamespace(), MAX_ACTIVIDADES_DIARIAS),
            (SimpleNamespace(limite_actividad=None), 7),
            (SimpleNamespace(limite_actividad=0), 7),
            (SimpleNamespace(limite_actividad=-3), 7),
            (SimpleNamespace(limite_actividad=3), 3),
            (SimpleNamespace(limite_actividad=12), 12),
        )
        self.assertEqual(MAX_ACTIVIDADES_DIARIAS, 7)
        for usuario, esperado in casos:
            with self.subTest(limite=getattr(usuario, 'limite_actividad', 'sin valor')):
                self.assertEqual(limite_diario_actividades(usuario), esperado)


class PU04CierreSemanalTests(SimpleTestCase):
    """PU-04: una actividad se puede registrar hasta el lunes siguiente a las 23:59."""

    def test_fecha_de_cierre_es_el_lunes_siguiente(self):
        casos = (
            (date(2026, 12, 7), date(2026, 12, 14)),   # lunes -> lunes siguiente
            (date(2026, 12, 9), date(2026, 12, 14)),   # miércoles
            (date(2026, 12, 13), date(2026, 12, 14)),  # domingo
            (date(2026, 12, 31), date(2027, 1, 4)),    # cambio de año
            (datetime(2026, 12, 10, 15, 30), date(2026, 12, 14)),
        )
        with timezone.override(SANTIAGO):
            for fecha, lunes in casos:
                with self.subTest(fecha=fecha):
                    cierre = timezone.localtime(fecha_cierre_semanal(fecha))
                    self.assertEqual(cierre.date(), lunes)
                    self.assertEqual((cierre.hour, cierre.minute, cierre.second), (23, 59, 59))
        self.assertIsNone(fecha_cierre_semanal(None))

    def test_periodo_semanal_abierto_o_cerrado(self):
        with timezone.override(SANTIAGO):
            actividad = date(2026, 12, 9)
            lunes_23_59 = timezone.make_aware(datetime(2026, 12, 14, 23, 59), SANTIAGO)
            martes_00_01 = timezone.make_aware(datetime(2026, 12, 15, 0, 1), SANTIAGO)
            self.assertTrue(periodo_semanal_abierto(actividad, lunes_23_59))
            self.assertFalse(periodo_semanal_abierto(actividad, martes_00_01))
            self.assertTrue(periodo_semanal_abierto(None))


class PU05DiasHabilesTests(SimpleTestCase):
    """PU-05: conteo de días hábiles (lunes a viernes) entre dos fechas."""

    def test_dias_habiles(self):
        casos = (
            (date(2026, 12, 7), date(2026, 12, 11), 5),   # lunes a viernes
            (date(2026, 12, 7), date(2026, 12, 13), 5),   # con fin de semana
            (date(2026, 12, 12), date(2026, 12, 13), 0),  # solo fin de semana
            (date(2026, 12, 7), date(2026, 12, 7), 1),
            (date(2026, 12, 11), date(2026, 12, 7), 0),   # término antes del inicio
            (date(2026, 10, 1), date(2026, 12, 31), 66),  # 4to trimestre 2026
        )
        for inicio, termino, esperado in casos:
            with self.subTest(inicio=inicio, termino=termino):
                self.assertEqual(dias_habiles(inicio, termino), esperado)


class PU06PorcentajeEsperadoTests(SimpleTestCase):
    """PU-06: avance esperado según los días hábiles transcurridos del período."""

    def setUp(self):
        self.periodo = SimpleNamespace(fecha_inicio=date(2026, 12, 7), fecha_fin=date(2026, 12, 18))  # 10 días hábiles

    def test_porcentaje_esperado(self):
        casos = (
            (date(2026, 12, 1), Decimal('0')),        # antes del período
            (date(2026, 12, 7), Decimal('10.00')),
            (date(2026, 12, 11), Decimal('50.00')),
            (date(2026, 12, 13), Decimal('50.00')),   # fin de semana no suma
            (date(2026, 12, 18), Decimal('100.00')),
            (date(2027, 1, 30), Decimal('100.00')),   # después del período, tope 100
        )
        for corte, esperado in casos:
            with self.subTest(corte=corte):
                self.assertEqual(porcentaje_esperado(self.periodo, corte), esperado)


class PU07SemaforoTests(SimpleTestCase):
    """PU-07: semáforo verde / ámbar / rojo según cumplimiento y avance esperado."""

    def test_semaforo_con_umbrales_configurados(self):
        # Umbrales del sistema: rojo bajo 60 % del esperado, ámbar bajo 80 %.
        casos = (
            (Decimal('100'), Decimal('100'), 'verde'),
            (Decimal('80'), Decimal('100'), 'verde'),
            (Decimal('79.99'), Decimal('100'), 'ambar'),
            (Decimal('60'), Decimal('100'), 'ambar'),
            (Decimal('59.99'), Decimal('100'), 'rojo'),
            (Decimal('0'), Decimal('100'), 'rojo'),
            (Decimal('40'), Decimal('50'), 'verde'),
            (Decimal('29'), Decimal('50'), 'rojo'),
            (Decimal('0'), Decimal('0'), 'verde'),
        )
        for cumplimiento, esperado, color in casos:
            with self.subTest(cumplimiento=cumplimiento, esperado=esperado):
                self.assertEqual(_semaforo(cumplimiento, esperado, umbral_rojo=60, umbral_ambar=80), color)

    def test_semaforo_sin_umbrales_usa_valores_por_defecto(self):
        casos = (
            (Decimal('100'), Decimal('100'), 'verde'),
            (Decimal('99'), Decimal('100'), 'ambar'),
            (Decimal('60'), Decimal('100'), 'ambar'),
            (Decimal('59'), Decimal('100'), 'rojo'),
        )
        for cumplimiento, esperado, color in casos:
            with self.subTest(cumplimiento=cumplimiento):
                self.assertEqual(_semaforo(cumplimiento, esperado), color)


class PU08UmbralDelegacionTests(SimpleTestCase):
    """PU-08: clasificación sobre / bajo el umbral de la delegación."""

    def test_clasificar_umbral(self):
        casos = (
            (Decimal('80'), True, 'sobre'),
            (Decimal('80.01'), True, 'sobre'),
            (Decimal('79.99'), True, 'bajo'),
            (Decimal('0'), True, 'bajo'),
            (Decimal('95'), False, None),
        )
        for cumplimiento, tiene_items, esperado in casos:
            with self.subTest(cumplimiento=cumplimiento, tiene_items=tiene_items):
                self.assertEqual(
                    clasificar_umbral(cumplimiento, tiene_items=tiene_items, umbral=Decimal('80')),
                    esperado,
                )


class PU09FormatoPorcentajeTests(SimpleTestCase):
    """PU-09: los porcentajes se muestran sin ceros sobrantes."""

    def test_porcentaje(self):
        casos = ((Decimal('100'), '100 %'), (Decimal('95.50'), '95.5 %'), (Decimal('33.333'), '33.33 %'), (0, '0 %'))
        for valor, texto in casos:
            with self.subTest(valor=valor):
                self.assertEqual(_porcentaje(valor), texto)


class PU10VencimientoAutorizacionTests(SimpleTestCase):
    """PU-10: la autorización para editar un período cerrado debe vencer en el futuro y dentro del máximo."""

    def test_vencimiento(self):
        from CoordinadorApp.services import max_dias_autorizacion
        from unittest import mock

        with mock.patch('CoordinadorApp.services.max_dias_autorizacion', return_value=7):
            ahora = timezone.now()
            casos = (
                (None, 'obligatoria'),
                (ahora - timedelta(minutes=1), 'futuro'),
                (ahora + timedelta(days=8), 'no puede superar 7 días'),
                (ahora + timedelta(days=3), ''),
                (ahora + timedelta(days=6, hours=23), ''),
            )
            for vence, mensaje in casos:
                with self.subTest(vence=vence):
                    resultado = validate_authorization_expiry(vence)
                    if mensaje:
                        self.assertIn(mensaje, resultado)
                    else:
                        self.assertEqual(resultado, '')
        self.assertTrue(callable(max_dias_autorizacion))
