"""Manual / Ayuda: un manual por actor, accesible para cada perfil (incluido Usuario Vista Consulta)."""
from django.test import TestCase
from django.urls import reverse

from AdminApp.models import Cargo, Delegacion
from config.manuals import MANUALS
from test_helpers import create_user


class ManualTests(TestCase):
    CARGOS = {
        'Administrador': 'administrador',
        'Coordinador': 'coordinador',
        'Delegado': 'delegado',
        'Supervisor': 'supervisor',
        'Funcionario': 'funcionario',
        'Encargado Área Social': 'funcionario',
        'Usuario Vista Funcional': 'consulta',
    }

    def setUp(self):
        self.delegacion = Delegacion.objects.create(nombre='Centro')
        self.users = {}
        for n, cargo in enumerate(self.CARGOS):
            self.users[cargo] = create_user(
                email=f'manual{n}@sgr.test', password='Sgr-Test-Password-418!',
                cargo=Cargo.objects.create(nombre=cargo), delegacion=self.delegacion,
            )

    def test_cada_actor_abre_su_manual(self):
        for cargo, key in self.CARGOS.items():
            if cargo == 'Administrador':
                continue
            self.client.force_login(self.users[cargo])
            response = self.client.get(reverse('manual'))
            self.assertEqual(response.status_code, 200, cargo)
            self.assertEqual(response.context['role_key'], key, cargo)
            self.assertContains(response, MANUALS[key]['label'])
            self.assertContains(response, 'Tareas paso a paso')

    def test_no_puede_abrir_el_manual_de_otro_actor(self):
        self.client.force_login(self.users['Funcionario'])

        self.assertEqual(self.client.get(reverse('manual_role', args=['administrador'])).status_code, 403)

    def test_administrador_ve_el_indice_y_todos_los_manuales(self):
        self.client.force_login(self.users['Administrador'])

        index = self.client.get(reverse('manual'))
        self.assertEqual([m['key'] for m in index.context['manuals']], list(MANUALS))
        for key in [*MANUALS, 'verificador', 'vistaf']:
            self.assertEqual(self.client.get(reverse('manual_role', args=[key])).status_code, 200, key)

    def test_pantallas_del_manual_tienen_enlace_valido(self):
        self.client.force_login(self.users['Administrador'])
        for key in MANUALS:
            response = self.client.get(reverse('manual_role', args=[key]))
            for screen in response.context['screens']:
                self.assertTrue(screen['url'], f'{key}: {screen["name"]}')

    def test_menu_del_administrador_incluye_parametros_periodos_y_autorizaciones(self):
        self.client.force_login(self.users['Administrador'])

        response = self.client.get(reverse('manual'))

        for url in ('administracion:parametros', 'coordinador:periodos', 'administracion:solicitudes-autorizacion', 'administracion:territorios'):
            self.assertContains(response, f'href="{reverse(url)}"')

    def test_cada_pantalla_del_manual_abre_para_su_actor(self):
        for cargo, key in self.CARGOS.items():
            self.client.force_login(self.users[cargo])
            response = self.client.get(reverse('manual_role', args=[key]))
            for screen in response.context['screens']:
                status = self.client.get(screen['url']).status_code
                self.assertEqual(status, 200, f'{cargo}: {screen["name"]} ({screen["url"]}) -> {status}')

    def test_menu_lateral_del_manual_muestra_las_pantallas_del_actor(self):
        self.client.force_login(self.users['Funcionario'])

        response = self.client.get(reverse('manual'))

        for url in ('funcionario:juntas', 'funcionario:vecinos', 'funcionario:tubo_cartas'):
            self.assertContains(response, f'href="{reverse(url)}"')

    def test_usuario_sin_cargo_con_rol_activo_abre_el_manual_de_su_rol(self):
        """Caso de producción: Encargado Área Social asignado como rol, sin cargo vigente (antes 403)."""
        from AdminApp.models import Rol, UsuarioRol

        usuario = create_user(email='rol-social@sgr.test', password='Sgr-Test-Password-418!', delegacion=self.delegacion)
        UsuarioRol.objects.create(usuario=usuario, rol=Rol.objects.create(nombre='Encargado Área Social'))
        self.client.force_login(usuario)
        response = self.client.get(reverse('manual'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['role_key'], 'funcionario')
