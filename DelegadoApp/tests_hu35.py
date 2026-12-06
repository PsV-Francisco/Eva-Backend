"""HU-35 / RF-025: felicitaciones formales validadas por el Delegado y reclamos con descuento parametrizado."""
from decimal import Decimal
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from AdminApp.models import Cargo, Delegacion, Historial, ParametroSistema
from CoordinadorApp.models import Desempeno, Item, Periodo
from CoordinadorApp.services import _conteo_actividades_puntaje
from DelegadoApp.models import Felicitacion, Reclamo
from FuncionarioApp.models import JuntaVecino, Territorio, Vecino
from test_helpers import create_user

PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF'


class Base(TestCase):
    def setUp(self):
        self.media = TemporaryDirectory()
        self.override = override_settings(MEDIA_ROOT=self.media.name)
        self.override.enable()
        self.delegacion = Delegacion.objects.create(nombre='Delegación HU-35')
        territorio = Territorio.objects.create(nombre='Territorio HU-35', delegacion=self.delegacion)
        junta = JuntaVecino.objects.create(
            nombre='Junta HU-35', domicilio_legal='Calle 1', territorio=territorio,
            delegacion=self.delegacion, numero_rpj=35,
        )
        self.vecino = Vecino.objects.create(
            nombre='Rosa', apellido='Muñoz', territorio=territorio,
            delegacion=self.delegacion, junta_vecino=junta,
        )
        self.funcionario = create_user(
            email='funcionario-hu35@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='funcionario'), delegacion=self.delegacion,
        )
        self.delegado = create_user(
            email='delegado-hu35@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='delegado'), delegacion=self.delegacion,
        )
        self.admin = create_user(
            email='admin-hu35@sgr.test', password='Sgr-Test-Password-418!',
            cargo=Cargo.objects.create(nombre='admin'),
        )
        self.periodo = Periodo.objects.create(
            nombre='T4 HU-35', fecha_inicio='2026-10-01', fecha_fin='2026-12-31',
            estado=Periodo.Estado.ABIERTO,
        )
        self.felicitaciones = Desempeno.objects.create(
            usuario=self.funcionario, periodo=self.periodo, meta=3, ponderacion=20,
            item=Item.objects.create(nombre='Felicitaciones'),
        )

    def tearDown(self):
        self.override.disable()
        self.media.cleanup()

    def avance(self, desempeno):
        counts = _conteo_actividades_puntaje({desempeno.usuario_id}, {desempeno.periodo_id})
        return counts.get((desempeno.usuario_id, desempeno.item_id, desempeno.periodo_id), Decimal('0'))


class FelicitacionFormalTests(Base):
    def registrar(self, **overrides):
        data = {
            'desempeno': self.felicitaciones.pk, 'vecino': self.vecino.pk,
            'fecha': '2026-11-20', 'ubicacion': 'Sede vecinal', 'destinatario': 'delegado',
            'archivo_evidencia': SimpleUploadedFile('carta.pdf', PDF, content_type='application/pdf'),
        }
        data.update(overrides)
        self.client.force_login(self.delegado)
        return self.client.post(reverse('delegado:felicitaciones'), data)

    def test_registro_exige_vecino_y_respaldo(self):
        self.registrar(vecino='')
        self.registrar(archivo_evidencia='')

        self.assertFalse(Felicitacion.objects.exists())

    def test_registrada_queda_pendiente_y_no_genera_puntaje(self):
        self.registrar()

        felicitacion = Felicitacion.objects.get()
        self.assertEqual(felicitacion.estado, Felicitacion.Estado.PENDIENTE)
        self.assertEqual(felicitacion.vecino, self.vecino)
        self.assertEqual(felicitacion.destinatario, 'delegado')
        self.assertIsNotNone(felicitacion.evidencia_adjunto)
        self.assertEqual(self.avance(self.felicitaciones), 0)

    def test_aprobada_por_delegado_genera_puntaje(self):
        self.registrar()
        felicitacion = Felicitacion.objects.get()

        self.client.post(reverse('delegado:felicitaciones'), {'action': 'aprobar', 'felicitacion_id': felicitacion.pk})

        felicitacion.refresh_from_db()
        self.assertEqual(felicitacion.estado, Felicitacion.Estado.APROBADA)
        self.assertEqual(felicitacion.validado_por, self.delegado)
        self.assertEqual(self.avance(self.felicitaciones), 1)
        self.assertTrue(Historial.objects.filter(accion='Validar felicitación vecinal').exists())

    def test_rechazada_no_genera_puntaje(self):
        self.registrar()
        felicitacion = Felicitacion.objects.get()

        self.client.post(reverse('delegado:felicitaciones'), {
            'action': 'rechazar', 'felicitacion_id': felicitacion.pk,
            'observaciones_validacion': 'Mensaje personal sin respaldo institucional',
        })

        self.assertEqual(Felicitacion.objects.get().estado, Felicitacion.Estado.RECHAZADA)
        self.assertEqual(self.avance(self.felicitaciones), 0)


class ReclamoTests(Base):
    def setUp(self):
        super().setUp()
        self.vecinos = Desempeno.objects.create(
            usuario=self.funcionario, periodo=self.periodo, meta=10, ponderacion=80,
            item=Item.objects.create(nombre='Gestión de Vecinos'),
        )
        self.client.force_login(self.admin)

    def payload(self, **overrides):
        data = {
            'desempeno': self.vecinos.pk, 'fecha': '2026-11-21T10:30',
            'ubicacion': 'Av. del Mar 1200', 'descripcion': 'Vecino reclama que no se respondió su solicitud.',
            'evidencia': 'Folio OIRS 4521', 'estado': Reclamo.Estado.ABIERTO,
        }
        data.update(overrides)
        return data

    def crear(self, **overrides):
        return self.client.post(reverse('administracion:reclamo-nuevo'), self.payload(**overrides))

    def test_reclamo_incompleto_no_se_guarda(self):
        for campo in ('fecha', 'ubicacion', 'descripcion', 'evidencia'):
            self.crear(**{campo: ''})

        self.assertFalse(Reclamo.objects.exists())

    def test_reclamo_completo_descuenta_el_parametro_vigente(self):
        ParametroSistema.objects.create(clave=ParametroSistema.Clave.DESCUENTO_RECLAMO, valor=2, vigente_desde='2026-01-01')
        for _ in range(3):
            Felicitacion.objects.create(
                desempeno=self.vecinos, evidencia='x', fecha='2026-11-01', ubicacion='x',
                estado=Felicitacion.Estado.APROBADA,
            )
        self.assertEqual(self.avance(self.vecinos), 3)

        self.crear()

        reclamo = Reclamo.objects.get()
        self.assertTrue(reclamo.completo)
        self.assertEqual(reclamo.descuento, Decimal('2'))
        self.assertEqual(self.avance(self.vecinos), 1)

    def test_avance_no_baja_de_cero(self):
        self.crear()
        self.crear()

        self.assertEqual(self.avance(self.vecinos), 0)

    def test_cambiar_parametro_no_altera_reclamos_ya_registrados(self):
        self.crear()
        ParametroSistema.objects.create(clave=ParametroSistema.Clave.DESCUENTO_RECLAMO, valor=5, vigente_desde='2026-01-01')

        self.assertEqual(Reclamo.objects.get().descuento, Decimal('1'))

    def test_edicion_individual_queda_auditada(self):
        self.crear()
        reclamo = Reclamo.objects.get()

        self.client.post(
            reverse('administracion:reclamo-editar', args=[reclamo.pk]),
            self.payload(estado=Reclamo.Estado.CERRADO, descripcion='Se respondió al vecino el 25/11.'),
        )

        entry = Historial.objects.get(accion='Editar reclamo')
        self.assertEqual(entry.autor, self.admin)
        self.assertEqual(entry.valor_anterior['estado'], 'abierto')
        self.assertEqual(entry.valor_nuevo['estado'], 'cerrado')
        self.assertEqual(entry.valor_nuevo['descuento'], '1.00')

    def test_periodo_cerrado_no_admite_reclamos(self):
        Periodo.objects.filter(pk=self.periodo.pk).update(estado=Periodo.Estado.CERRADO)

        response = self.crear()

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'El período está cerrado')
        self.assertFalse(Reclamo.objects.exists())
