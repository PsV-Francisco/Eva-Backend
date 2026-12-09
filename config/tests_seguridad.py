"""
Pruebas de seguridad del Plan de Pruebas (sección 3, tipo "Seguridad").

Cubren control de acceso por rol en todas las rutas protegidas, CSRF,
escape de HTML (XSS), búsquedas con texto de inyección SQL y cabeceras/ajustes
de seguridad de Django. La inmutabilidad de la bitácora está en AdminApp/tests_hu30.py
y el límite de intentos de recuperación de contraseña en AdminApp/test_password_reset.py.
"""
import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import URLPattern, URLResolver, get_resolver, reverse

from AdminApp.models import Cargo, Delegacion
from FuncionarioApp.models import JuntaVecino, Territorio
from test_helpers import create_user

PASSWORD = 'Sgr-Test-Password-418!'
ROLES_NO_ADMIN = ('funcionario', 'supervisor', 'delegado', 'coordinador', 'consulta')


def _rutas_protegidas():
    """Todas las rutas propias del sistema que exigen cargo o permiso (decorador cargo_required)."""

    def recorrer(patrones, prefijo=''):
        for entrada in patrones:
            if isinstance(entrada, URLResolver):
                yield from recorrer(entrada.url_patterns, prefijo + str(entrada.pattern))
            elif isinstance(entrada, URLPattern):
                yield prefijo + str(entrada.pattern), entrada.callback

    for ruta, vista in recorrer(get_resolver().url_patterns):
        cargos = getattr(vista, 'required_cargos', None)
        if cargos is not None:
            yield _url_de_prueba(ruta), cargos


def _url_de_prueba(ruta):
    """Convierte '<int:pk>' y similares en valores de ejemplo; el permiso se revisa antes que el objeto."""
    ruta = re.sub(r'<int:\w+>', '999999', ruta)
    ruta = re.sub(r'<(?:str|slug|path|uuid):\w+>|<\w+>', 'x', ruta)
    return '/' + ruta.lstrip('^').rstrip('$')


class ControlDeAccesoPorRolTests(TestCase):
    def setUp(self):
        self.usuarios = {
            rol: create_user(
                email=f'{rol}-seguridad@sgr.test',
                password=PASSWORD,
                cargo=Cargo.objects.create(nombre=rol),
            )
            for rol in ROLES_NO_ADMIN
        }
        self.rutas = list(_rutas_protegidas())

    def test_hay_rutas_protegidas_para_revisar(self):
        self.assertGreater(len(self.rutas), 100)

    def test_anonimo_es_enviado_al_login_en_todas_las_rutas_protegidas(self):
        abiertas = []
        for url, _cargos in self.rutas:
            respuesta = self.client.get(url)
            redirige_a_login = respuesta.status_code == 302 and respuesta['Location'].startswith(settings.LOGIN_URL)
            if not (redirige_a_login or respuesta.status_code == 405):
                abiertas.append((url, respuesta.status_code))
        self.assertEqual(abiertas, [])

    def test_cada_rol_recibe_403_en_rutas_de_otros_roles(self):
        accesos_indebidos = []
        for rol, usuario in self.usuarios.items():
            self.client.force_login(usuario)
            for url, cargos in self.rutas:
                if rol in cargos:
                    continue
                respuesta = self.client.get(url)
                if respuesta.status_code not in (403, 405):
                    accesos_indebidos.append((rol, url, respuesta.status_code))
            self.client.logout()
        self.assertEqual(accesos_indebidos, [])

    def test_endpoints_json_de_catalogos_exigen_sesion(self):
        for nombre, argumento in (('funcionario:subtipos_por_tipo', 1), ('funcionario:territorios_por_delegacion', 1)):
            respuesta = self.client.get(reverse(nombre, args=[argumento]))
            self.assertEqual(respuesta.status_code, 302, nombre)

        self.client.force_login(self.usuarios['funcionario'])
        respuesta = self.client.get(reverse('funcionario:territorios_por_delegacion', args=[1]))
        self.assertEqual(respuesta.status_code, 200)


class CsrfTests(TestCase):
    def setUp(self):
        self.delegacion = Delegacion.objects.create(nombre='Delegación CSRF')
        self.usuario = create_user(
            email='csrf@sgr.test',
            password=PASSWORD,
            cargo=Cargo.objects.create(nombre='funcionario'),
            delegacion=self.delegacion,
        )
        self.cliente = Client(enforce_csrf_checks=True)

    def test_login_sin_token_csrf_es_rechazado(self):
        respuesta = self.cliente.post(reverse('login'), {'username': 'csrf@sgr.test', 'password': PASSWORD})
        self.assertEqual(respuesta.status_code, 403)

    def test_formulario_autenticado_sin_token_csrf_es_rechazado(self):
        self.cliente.force_login(self.usuario)
        respuesta = self.cliente.post(reverse('funcionario:juntas'), {'nombre': 'Sin token'})
        self.assertEqual(respuesta.status_code, 403)
        self.assertFalse(JuntaVecino.objects.filter(nombre='Sin token').exists())

    def test_todos_los_formularios_post_incluyen_csrf_token(self):
        sin_token = []
        for plantilla in Path(settings.BASE_DIR, 'Templates').rglob('*.html'):
            texto = plantilla.read_text(encoding='utf-8', errors='ignore')
            for formulario in re.findall(r'<form\b[^>]*method=["\']post["\'][^>]*>.*?</form>', texto, re.I | re.S):
                if 'csrf_token' not in formulario and 'csrfmiddlewaretoken' not in formulario:
                    sin_token.append(str(plantilla.relative_to(settings.BASE_DIR)))
        self.assertEqual(sin_token, [])


class EscapeEInyeccionTests(TestCase):
    CARGA_XSS = '<script>alert("xss")</script>'

    def setUp(self):
        self.delegacion = Delegacion.objects.create(nombre='Delegación XSS')
        self.territorio = Territorio.objects.create(nombre='Territorio XSS', delegacion=self.delegacion)
        self.usuario = create_user(
            email='xss@sgr.test',
            password=PASSWORD,
            cargo=Cargo.objects.create(nombre='funcionario'),
            delegacion=self.delegacion,
        )
        self.client.force_login(self.usuario)
        for nombre in (self.CARGA_XSS, 'Junta Los Aromos', 'Junta El Olivar'):
            JuntaVecino.objects.create(
                nombre=nombre,
                domicilio_legal='Los Aromos 123',
                fecha_constitucion='2010-03-15',
                numero_rpj=1234,
                fecha_ingreso='2010-05-02',
                numero_registro=567,
                delegacion=self.delegacion,
                territorio=self.territorio,
            )

    def test_texto_con_html_se_muestra_escapado(self):
        respuesta = self.client.get(reverse('funcionario:juntas'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, self.CARGA_XSS)
        self.assertContains(respuesta, '&lt;script&gt;')

    def test_busqueda_con_texto_de_inyeccion_sql_no_devuelve_todo(self):
        """El buscador de usuarios filtra en el servidor con el ORM (consultas parametrizadas)."""
        admin = create_user(
            email='admin-sqli@sgr.test', password=PASSWORD, cargo=Cargo.objects.create(nombre='admin'),
        )
        create_user(email='ana.rojas@sgr.test', password=PASSWORD)
        create_user(email='pedro.tapia@sgr.test', password=PASSWORD)
        self.client.force_login(admin)
        url = reverse('administracion:home')

        normal = self.client.get(url, {'q': 'ana.rojas'})
        self.assertContains(normal, 'ana.rojas@sgr.test')
        self.assertNotContains(normal, 'pedro.tapia@sgr.test')

        for carga in ("' OR '1'='1", "x' OR 1=1 -- ", "'; DROP TABLE usuario; --", '" OR ""="'):
            respuesta = self.client.get(url, {'q': carga})
            self.assertEqual(respuesta.status_code, 200, carga)
            self.assertNotContains(respuesta, 'ana.rojas@sgr.test')
            self.assertNotContains(respuesta, 'pedro.tapia@sgr.test')
        self.assertEqual(JuntaVecino.objects.count(), 3)
        self.assertTrue(get_user_model().objects.filter(email='ana.rojas@sgr.test').exists())


class AjustesDeSeguridadTests(TestCase):
    def test_cabeceras_de_seguridad_en_la_pagina_de_acceso(self):
        respuesta = self.client.get(reverse('login'))
        self.assertEqual(respuesta['X-Frame-Options'], 'DENY')
        self.assertEqual(respuesta['X-Content-Type-Options'], 'nosniff')
        self.assertIn('Referrer-Policy', respuesta)

    def test_contrasenas_con_hash_y_validadores(self):
        usuario = create_user(email='hash@sgr.test', password=PASSWORD)
        self.assertNotIn(PASSWORD, usuario.password)
        self.assertTrue(usuario.password.startswith(('pbkdf2_', 'argon2', 'bcrypt', 'scrypt')))
        self.assertGreaterEqual(len(settings.AUTH_PASSWORD_VALIDATORS), 3)

    def test_cookie_de_sesion_no_es_legible_desde_javascript(self):
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)

    def test_debug_desactivado_por_defecto(self):
        self.assertFalse(settings.DEBUG)


class ArchivosDeEvidenciaTests(TestCase):
    """CS-10: solo se aceptan imágenes JPG/PNG y PDF reales de hasta 5 MB."""

    def _archivo(self, nombre, contenido):
        from django.core.files.uploadedfile import SimpleUploadedFile
        return SimpleUploadedFile(nombre, contenido)

    def _png(self):
        import io
        from PIL import Image
        buffer = io.BytesIO()
        Image.new('RGB', (4, 4), (173, 0, 0)).save(buffer, format='PNG')
        return buffer.getvalue()

    def test_archivos_rechazados(self):
        from django import forms
        from SupervisorApp.files import MAX_EVIDENCE_SIZE, validate_evidence_file

        casos = (
            ('programa.exe', b'MZ\x90\x00', 'Usa una imagen JPG/PNG o un documento PDF'),
            ('script.php', b'<?php system($_GET["c"]); ?>', 'Usa una imagen JPG/PNG o un documento PDF'),
            ('pagina.html', b'<script>alert(1)</script>', 'Usa una imagen JPG/PNG o un documento PDF'),
            ('sin_extension', b'%PDF-1.4', 'Usa una imagen JPG/PNG o un documento PDF'),
            ('falso.pdf', b'<html>no soy pdf</html>', 'documento PDF válido'),
            ('falsa.png', b'%PDF-1.4 disfrazado de imagen', 'imagen JPG o PNG válida'),
            ('cambiada.jpg', self._png(), 'no coincide con el formato'),
            ('grande.pdf', b'%PDF-' + b'0' * MAX_EVIDENCE_SIZE, 'no puede superar los 5 MB'),
        )
        for nombre, contenido, mensaje in casos:
            with self.subTest(archivo=nombre):
                with self.assertRaisesMessage(forms.ValidationError, mensaje):
                    validate_evidence_file(self._archivo(nombre, contenido))

    def test_archivos_aceptados(self):
        from SupervisorApp.files import validate_evidence_file

        for nombre, contenido in (('foto.png', self._png()), ('FOTO.PNG', self._png()), ('acta.pdf', b'%PDF-1.7\n...')):
            with self.subTest(archivo=nombre):
                archivo = self._archivo(nombre, contenido)
                self.assertIs(validate_evidence_file(archivo), archivo)
                self.assertEqual(archivo.tell(), 0)

    def test_cs10_imagen_de_otro_formato_disfrazada_de_png_es_rechazada(self):
        """Un TIFF o GIF con extensión .png no llega a sus decodificadores (Image.open limitado a JPEG y PNG)."""
        import io
        from django import forms
        from PIL import Image
        from SupervisorApp.files import validate_evidence_file

        for formato in ('TIFF', 'GIF', 'BMP'):
            with self.subTest(formato=formato):
                buffer = io.BytesIO()
                Image.new('RGB', (4, 4)).save(buffer, format=formato)
                with self.assertRaisesMessage(forms.ValidationError, 'imagen JPG o PNG válida'):
                    validate_evidence_file(self._archivo('disfrazada.png', buffer.getvalue()))


class SesionYRedireccionTests(TestCase):
    """CS-11 y CS-12: redirección segura después del ingreso y cierre de sesión efectivo."""

    def setUp(self):
        self.usuario = create_user(
            email='sesion@sgr.test', password=PASSWORD, cargo=Cargo.objects.create(nombre='funcionario'),
        )

    def test_cs11_next_externo_no_redirige_fuera_del_sitio(self):
        for destino in ('http://sitio-malicioso.test/', '//sitio-malicioso.test', 'https://evil.test/inicio/'):
            with self.subTest(next=destino):
                respuesta = self.client.post(
                    reverse('login'), {'username': 'sesion@sgr.test', 'password': PASSWORD, 'next': destino},
                )
                self.assertEqual(respuesta.status_code, 302)
                self.assertFalse(respuesta['Location'].startswith(('http://sitio', '//sitio', 'https://evil')))
                self.client.logout()

    def test_cs12_cerrar_sesion_invalida_la_cookie(self):
        self.client.post(reverse('login'), {'username': 'sesion@sgr.test', 'password': PASSWORD})
        self.assertEqual(self.client.get(reverse('funcionario:home')).status_code, 200)
        cookie = self.client.cookies['sessionid'].value

        self.client.post(reverse('logout'))
        otro = Client()
        otro.cookies['sessionid'] = cookie
        respuesta = otro.get(reverse('funcionario:home'))
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(respuesta['Location'].startswith(settings.LOGIN_URL))

    def test_cs13_contrasena_incorrecta_no_inicia_sesion(self):
        respuesta = self.client.post(reverse('login'), {'username': 'sesion@sgr.test', 'password': 'incorrecta'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
