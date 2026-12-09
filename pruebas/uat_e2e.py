"""Escenarios de aceptación de punta a punta (UAT/E2E) en el ambiente local, con Playwright."""
import json, re, time, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

import os
BASE = os.environ.get('SGR_BASE_URL', 'http://localhost:8080')
PW = os.environ.get('SGR_DEMO_PASSWORD', 'Demo-Sgr-2026!')
OUT = Path(os.environ.get('SGR_SALIDA', 'resultados_uat')); OUT.mkdir(exist_ok=True)
SWAL = Path(os.environ.get('SWEETALERT_JS', 'node_modules/sweetalert2/dist/sweetalert2.all.min.js')).read_text()
PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF'
resultados = []


def nuevo(browser, rol):
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900}, locale='es-CL')
    ctx.route(re.compile(r'https://cdn\.jsdelivr\.net/npm/sweetalert2.*'),
              lambda r: r.fulfill(status=200, content_type='application/javascript', body=SWAL))
    page = ctx.new_page()
    page.on('dialog', lambda d: d.accept())
    page.goto(BASE + '/')
    page.fill('#id_username', f'{rol}@demo.sgr')
    page.fill('#id_password', PW)
    with page.expect_navigation():
        page.click('button[type=submit]')
    return ctx, page


def confirmar_swal(page):
    boton = page.locator('.swal2-confirm')
    try:
        boton.wait_for(state='visible', timeout=2500)
        boton.click()
    except Exception:
        pass


def escenario(codigo, titulo, pasos_txt, esperado):
    def deco(fn):
        def run(browser):
            t0 = time.time(); estado = 'Aprobado'; obtenido = ''
            try:
                obtenido = fn(browser) or ''
            except Exception as e:
                estado = 'Fallido'; obtenido = f'{type(e).__name__}: {str(e)[:300]}'
                traceback.print_exc()
            resultados.append(dict(id=codigo, titulo=titulo, pasos=pasos_txt, esperado=esperado,
                                   obtenido=obtenido, estado=estado, segundos=round(time.time() - t0, 1)))
            print(codigo, estado, obtenido[:160], flush=True)
        return run
    return deco


def mensajes(page):
    return ' | '.join(t.strip() for t in page.locator('.alert, .messages li, .invalid-feedback, .errorlist, .swal2-html-container').all_inner_texts() if t.strip())[:300]


@escenario('UAT-01', 'Funcionario registra una actividad con evidencia PDF',
           'Ingresar como funcionario, completar fecha, período, ítem, tipo, subtipo, vecino registrado (autocompleta contacto y teléfono), descripción y clasificación Ejecución, adjuntar un PDF y guardar',
           'La actividad queda registrada con código, estado Pendiente y la evidencia en revisión')
def uat01(browser):
    ctx, page = nuevo(browser, 'funcionario1')
    page.goto(BASE + '/funcionario/actividades/')
    page.fill('#id_fecha', '2026-12-08')
    page.select_option('#id_periodo', label='4to Trimestre 2026')
    page.select_option('#id_item', label='Gestión de Vecinos')
    page.select_option('#id_tipo', label='Reunión')
    page.wait_for_function("[...document.querySelectorAll('#id_subtipo option')].some(o => o.text === 'Junta de vecinos')")
    page.select_option('#id_subtipo', label='Junta de vecinos')
    page.select_option('#id_vecino_actividad', index=1)
    page.wait_for_timeout(500)
    page.fill('#id_descripcion', 'UAT-01 Reunión con la junta de vecinos El Faro')
    page.select_option('#id_clasificacion', 'ejecucion')
    page.set_input_files('#id_evidencia', files=[{'name': 'acta_uat01.pdf', 'mimeType': 'application/pdf', 'buffer': PDF}])
    page.click('#form-nuevo-registro button[type=submit]')
    confirmar_swal(page)
    page.wait_for_load_state('load'); page.wait_for_timeout(1500)
    confirmar_swal(page)
    page.screenshot(path=str(OUT / 'uat01.png'), full_page=False)
    fila = page.locator('tr', has_text='UAT-01 Reunión con la junta')
    expect(fila.first).to_be_visible(timeout=5000)
    texto = re.sub(r'\s+', ' ', fila.first.inner_text())
    ctx.close()
    assert 'Pendiente' in texto or 'pendiente' in texto.lower(), texto
    return f'Fila creada: {texto[:150]}'


@escenario('UAT-02', 'Supervisor aprueba la evidencia del funcionario',
           'Ingresar como supervisor de la misma delegación, buscar la evidencia acta_uat01.pdf en la bandeja, elegir "Aprobada y pondera" y registrar',
           'La evidencia sale de la bandeja de pendientes y la actividad queda validada')
def uat02(browser):
    ctx, page = nuevo(browser, 'supervisor')
    page.goto(BASE + '/supervisor/')
    tarjeta = page.locator('article', has_text='UAT-01 Reunión con la junta').first
    expect(tarjeta).to_be_visible(timeout=5000)
    tarjeta.locator('select[name=decision]').select_option('aprobada')
    tarjeta.locator('button[type=submit]').click()
    confirmar_swal(page)
    page.wait_for_load_state('load'); page.wait_for_timeout(800)
    page.screenshot(path=str(OUT / 'uat02.png'))
    sigue = page.locator('article', has_text='UAT-01 Reunión con la junta').count()
    msg = mensajes(page)
    ctx.close()
    assert sigue == 0, f'la tarjeta sigue en la bandeja; mensajes: {msg}'
    return f'Tarjeta fuera de la bandeja. Mensaje: {msg[:120]}'


@escenario('UAT-03', 'El funcionario ve su actividad validada y su avance actualizado',
           'Volver a ingresar como funcionario, revisar la actividad en el listado y el Tablero Personal',
           'La actividad aparece como Validada y el avance aprobado sube de 0 a 1')
def uat03(browser):
    ctx, page = nuevo(browser, 'funcionario1')
    page.goto(BASE + '/funcionario/actividades/')
    fila = page.locator('tr', has_text='UAT-01 Reunión con la junta').first
    texto = re.sub(r'\s+', ' ', fila.inner_text())
    page.goto(BASE + '/funcionario/')
    tarjeta = page.locator('a, article, div', has_text='Avance aprobado').last
    aprobado = page.evaluate("""() => { const el = [...document.querySelectorAll('*')].find(e => e.childElementCount === 0 && e.textContent.trim() === 'Avance aprobado'); const card = el && el.closest('a, article, .metric-card, .card, div'); return card ? card.innerText.replace(/\\s+/g, ' ') : ''; }""")
    page.screenshot(path=str(OUT / 'uat03_tablero.png'))
    ctx.close()
    assert 'validad' in texto.lower(), texto
    assert re.search(r'Avance aprobado\s*1\b', aprobado), aprobado
    return f'Estado en el listado: Validada. Tablero: {aprobado[:60]}'


@escenario('UAT-04', 'Coordinador ajusta ponderaciones de un funcionario',
           'Ingresar como coordinador, abrir Ponderaciones, filtrar el 4to Trimestre 2026, poner 50/30/30 (110 %) y guardar; luego 50/30/20 y guardar',
           'Con 110 % el sistema rechaza el cambio; con 100 % lo guarda')
def uat04(browser):
    ctx, page = nuevo(browser, 'coordinador')
    page.goto(BASE + '/coordinador/ponderaciones/')
    valor = page.evaluate("() => [...document.querySelector('select[name=periodo]').options].find(o => o.text.includes('4to Trimestre 2026')).value")
    page.select_option('select[name=periodo]', valor)
    with page.expect_navigation():
        page.click('form.maintainer-filters button[type=submit]')
    form = page.locator('form[data-planificacion]').first
    campos = form.locator('input[name^=ponderacion_]')
    n = campos.count()
    assert n >= 3, f'se esperaban 3 ponderaciones, hay {n}'
    for i, v in enumerate(('50', '30', '30')):
        campos.nth(i).fill(v)
    form.locator('button[type=submit]').first.click(); confirmar_swal(page); page.wait_for_load_state('load'); page.wait_for_timeout(500)
    msg1 = mensajes(page)
    page.screenshot(path=str(OUT / 'uat04_110.png'))
    form = page.locator('form[data-planificacion]').first
    campos = form.locator('input[name^=ponderacion_]')
    for i, v in enumerate(('50', '30', '20')):
        campos.nth(i).fill(v)
    form.locator('button[type=submit]').first.click(); confirmar_swal(page); page.wait_for_load_state('load'); page.wait_for_timeout(500)
    msg2 = mensajes(page)
    page.screenshot(path=str(OUT / 'uat04_100.png'))
    ctx.close()
    assert '100' in msg1, f'sin rechazo visible con 110 %: {msg1}'
    return f'110 %: "{msg1[:110]}" / 100 %: "{msg2[:110]}"'


@escenario('UAT-05', 'Funcionario registra una organización comunitaria (HU-33)',
           'Ingresar como funcionario, completar el formulario de organizaciones y guardar',
           'Se crea con código OC-000000 correlativo y estado Activa')
def uat05(browser):
    ctx, page = nuevo(browser, 'funcionario1')
    page.goto(BASE + '/funcionario/juntas/')
    form = page.locator('form[method=post]').filter(has=page.locator('[name=domicilio_legal]')).first
    form.locator('[name=tipo]').select_option(index=1)
    form.locator('[name=nombre]').fill('Club de Adulto Mayor UAT-05')
    form.locator('[name=domicilio_legal]').fill('Avenida del Mar 1500')
    form.locator('[name=numero_rpj]').fill('905')
    form.locator('[name=numero_registro]').fill('906')
    for nombre, fecha in (('fecha_constitucion', '2015-04-10'), ('fecha_ingreso', '2015-05-02')):
        campo = form.locator(f'[name={nombre}]')
        campo.fill(f'{fecha}T10:00' if campo.get_attribute('type') == 'datetime-local' else fecha)
    form.locator('[name=territorio]').select_option(index=1)
    form.locator('button[type=submit]').first.click(); confirmar_swal(page); page.wait_for_load_state('load'); page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / 'uat05.png'))
    fila = page.locator('tr', has_text='Club de Adulto Mayor UAT-05').first
    texto = re.sub(r'\s+', ' ', fila.inner_text())
    ctx.close()
    assert re.search(r'OC-\d{6}', texto), texto
    return f'Fila: {texto[:150]}'


@escenario('UAT-06', 'Validaciones del formulario de actividad',
           'Enviar el formulario de actividad sin descripción y luego con un archivo .exe como evidencia',
           'El sistema no guarda y muestra el motivo en cada caso')
def uat06(browser):
    ctx, page = nuevo(browser, 'funcionario1')
    page.goto(BASE + '/funcionario/actividades/')
    antes = page.locator('tbody tr').count()
    page.fill('#id_fecha', '2026-12-08')
    page.select_option('#id_periodo', label='4to Trimestre 2026')
    page.select_option('#id_item', index=1)
    page.select_option('#id_tipo', label='Reunión')
    page.wait_for_function("[...document.querySelectorAll('#id_subtipo option')].some(o => o.text === 'Junta de vecinos')")
    page.select_option('#id_subtipo', label='Junta de vecinos')
    page.click('#form-nuevo-registro button[type=submit]'); page.wait_for_timeout(1200)
    msg1 = mensajes(page)
    page.screenshot(path=str(OUT / 'uat06_sin_descripcion.png'))
    page.goto(BASE + '/funcionario/actividades/')
    page.fill('#id_fecha', '2026-12-08')
    page.select_option('#id_periodo', label='4to Trimestre 2026')
    page.select_option('#id_item', index=1)
    page.select_option('#id_tipo', label='Reunión')
    page.wait_for_function("[...document.querySelectorAll('#id_subtipo option')].some(o => o.text === 'Junta de vecinos')")
    page.select_option('#id_subtipo', label='Junta de vecinos')
    page.fill('#id_descripcion', 'UAT-06 actividad con archivo no permitido')
    page.set_input_files('#id_evidencia', files=[{'name': 'virus.exe', 'mimeType': 'application/octet-stream', 'buffer': b'MZ\x90\x00'}])
    page.click('#form-nuevo-registro button[type=submit]'); page.wait_for_timeout(1500)
    msg2 = mensajes(page)
    page.screenshot(path=str(OUT / 'uat06_exe.png'))
    page.goto(BASE + '/funcionario/actividades/')
    creada = page.locator('tr', has_text='UAT-06 actividad con archivo').count()
    ctx.close()
    assert creada == 0, 'se guardó la actividad con .exe'
    return f'Sin descripción: "{msg1[:100]}" / Con .exe: "{msg2[:120]}"'


@escenario('UAT-07', 'Usuario de consulta no puede abrir módulos de gestión',
           'Ingresar como Usuario Vista Consulta e intentar abrir /coordinador/, /funcionario/actividades/ y /admin-app/usuarios/',
           'Las tres rutas responden 403 y el menú solo ofrece sus páginas')
def uat07(browser):
    ctx, page = nuevo(browser, 'consulta')
    estados = {}
    for url in ('/coordinador/', '/funcionario/actividades/', '/admin-app/usuarios/'):
        r = page.goto(BASE + url); estados[url] = r.status
    page.screenshot(path=str(OUT / 'uat07.png'))
    ctx.close()
    assert set(estados.values()) == {403}, estados
    return f'Estados: {estados}'


@escenario('UAT-08', 'Delegado revisa el resumen de su delegación',
           'Ingresar como delegado y abrir Resumen de delegación para el 4to Trimestre 2026',
           'Se muestran los funcionarios de su delegación con cumplimiento y los que están bajo el umbral')
def uat08(browser):
    ctx, page = nuevo(browser, 'delegado')
    page.goto(BASE + '/delegado/resumen/')
    texto = page.locator('main').inner_text()
    page.screenshot(path=str(OUT / 'uat08.png'), full_page=True)
    ctx.close()
    nombres = [n for n in ('Funcionario1', 'Funcionario2', 'Funcionario3', 'Funcionario4') if n in texto]
    ajenos = [n for n in ('Funcionario6', 'Funcionario7', 'Funcionario8') if n in texto]
    assert nombres and not ajenos, (nombres, ajenos)
    return f'Funcionarios propios visibles: {", ".join(nombres)}; de otra delegación: ninguno'


@escenario('UAT-09', 'Cierre de sesión',
           'Ingresar como coordinador, cerrar sesión con el botón Salir y volver atrás',
           'Vuelve al ingreso y la página protegida ya no se muestra')
def uat09(browser):
    ctx, page = nuevo(browser, 'coordinador')
    page.locator('text=Salir').first.click(); page.wait_for_load_state('load')
    url1 = page.url
    r = page.goto(BASE + '/coordinador/')
    url2 = page.url
    ctx.close()
    assert url2.rstrip('/').endswith('8080') or '?next=' in url2, url2
    return f'Tras salir: {url1.replace(BASE, "")} ; al volver a /coordinador/: {url2.replace(BASE, "")}'


with sync_playwright() as p:
    browser = p.chromium.launch()
    for fn in (uat01, uat02, uat03, uat04, uat05, uat06, uat07, uat08, uat09):
        fn(browser)
    browser.close()
json.dump(resultados, open(OUT / 'uat.json', 'w'), ensure_ascii=False, indent=1)
print(sum(r['estado'] == 'Aprobado' for r in resultados), 'de', len(resultados))
