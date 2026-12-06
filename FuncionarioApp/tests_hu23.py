"""
HU-23 / CP-30: operación concurrente sin pérdida de datos.

Varios hilos (cada uno con su propia conexión a la base de datos, como varios
usuarios o procesos de Gunicorn) guardan registros al mismo tiempo. Se verifica
que todos queden guardados y que ningún código generado se repita.

Requiere MariaDB/MySQL (SQLite bloquea la base completa y no sirve para medir
concurrencia real). Ejecutar con:
    DB_ENGINE=mysql ... python manage.py test FuncionarioApp.tests_hu23
"""
import threading
import unittest
from datetime import date

from django.db import connection, connections
from django.test import Client, TransactionTestCase
from django.urls import reverse

from AdminApp.models import Cargo, Delegacion
from CoordinadorApp.models import GestionAtencion, Item, Periodo
from FuncionarioApp.models import JuntaVecino, Registro, Subtipo, Territorio, Tipo
from test_helpers import BitacoraFlushMixin, create_user

HILOS = 12
POR_HILO = 5


def en_paralelo(trabajo, hilos=HILOS):
    """Arranca todos los hilos a la vez (barrera) y devuelve los errores ocurridos."""
    barrera = threading.Barrier(hilos)
    errores = []

    def ejecutar(indice):
        try:
            barrera.wait()
            trabajo(indice)
        except Exception as exc:  # se reporta en la aserción
            errores.append(repr(exc))
        finally:
            connections.close_all()

    threads = [threading.Thread(target=ejecutar, args=(i,)) for i in range(hilos)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=120)
    return errores


@unittest.skipIf(connection.vendor == 'sqlite', 'La prueba de concurrencia requiere MariaDB/MySQL.')
class OperacionConcurrenteTests(BitacoraFlushMixin, TransactionTestCase):
    def setUp(self):
        self.delegation = Delegacion.objects.create(nombre='Delegación concurrencia')
        self.territory = Territorio.objects.create(nombre='Territorio concurrencia', delegacion=self.delegation)
        self.period = Periodo.objects.create(
            nombre='Período concurrencia', fecha_inicio='2026-10-01',
            fecha_fin='2026-12-31', estado=Periodo.Estado.ABIERTO,
        )
        self.tipo = Tipo.objects.create(nombre='Tipo concurrencia')
        self.subtipo = Subtipo.objects.create(nombre='Subtipo concurrencia', tipo=self.tipo)
        self.item = Item.objects.create(nombre='Ítem concurrencia')
        cargo = Cargo.objects.create(nombre='funcionario')
        self.users = [
            create_user(
                email=f'funcionario-{n}@sgr.test', password='Sgr-Test-Password-418!',
                cargo=cargo, delegacion=self.delegation,
            )
            for n in range(4)
        ]

    def test_usuarios_crean_organizaciones_a_la_vez_por_http(self):
        def trabajo(indice):
            client = Client()
            client.force_login(self.users[indice % len(self.users)])
            for n in range(POR_HILO):
                response = client.post(reverse('funcionario:juntas'), {
                    'tipo': JuntaVecino.Tipo.JUNTA_VECINOS,
                    'nombre': f'Junta concurrente {indice}-{n}',
                    'domicilio_legal': 'Calle 1',
                    'fecha_constitucion': '2020-01-01',
                    'numero_rpj': 1000 + indice * POR_HILO + n,
                    'fecha_ingreso': '2020-02-01',
                    'numero_registro': 2000 + indice * POR_HILO + n,
                    'delegacion': self.delegation.pk,
                    'territorio': self.territory.pk,
                    'estado': JuntaVecino.Estado.ACTIVADO,
                })
                assert response.status_code == 302, response.status_code

        errores = en_paralelo(trabajo)

        self.assertEqual(errores, [])
        codigos = list(JuntaVecino.objects.values_list('codigo', flat=True))
        self.assertEqual(len(codigos), HILOS * POR_HILO)
        self.assertEqual(len(set(codigos)), len(codigos))
        self.assertNotIn(None, codigos)

    def test_registros_items_y_gestiones_concurrentes_sin_colisiones(self):
        def trabajo(indice):
            user = self.users[indice % len(self.users)]
            for n in range(POR_HILO):
                Registro.objects.create(
                    fecha=date(2026, 11, 1), item=self.item, periodo=self.period,
                    descripcion=f'Registro concurrente {indice}-{n}', autor=user,
                    tipo=self.tipo, subtipo=self.subtipo,
                )
                Item.objects.create(nombre=f'Ítem concurrente {indice}-{n}')
                GestionAtencion.objects.create(fecha=date(2026, 11, 1), nombre=f'Gestión {indice}-{n}')

        errores = en_paralelo(trabajo)

        self.assertEqual(errores, [])
        total = HILOS * POR_HILO
        for queryset, campo in (
            (Registro.objects.all(), 'codigo'),
            (Item.objects.exclude(pk=self.item.pk), 'codigo'),
            (GestionAtencion.objects.all(), 'codigo'),
        ):
            codigos = list(queryset.values_list(campo, flat=True))
            self.assertEqual(len(codigos), total, queryset.model.__name__)
            self.assertEqual(len(set(codigos)), total, queryset.model.__name__)
