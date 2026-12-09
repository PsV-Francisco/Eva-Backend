"""Compatibilidad (viewports), errores de consola, tiempos de carga y accesibilidad (axe-core) por actor."""
import json, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

import os
BASE = os.environ.get('SGR_BASE_URL', 'http://localhost:8080')
PW = os.environ.get('SGR_DEMO_PASSWORD', 'Demo-Sgr-2026!')
ROLES = ['funcionario1', 'social', 'supervisor', 'delegado', 'coordinador', 'admin', 'consulta']
VIEWPORTS = {
    'movil_375': dict(viewport={'width': 375, 'height': 812}, is_mobile=True, has_touch=True, device_scale_factor=2,
                      user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Mobile Safari/537.36'),
    'tablet_768': dict(viewport={'width': 768, 'height': 1024}, is_mobile=True, has_touch=True),
    'laptop_1366': dict(viewport={'width': 1366, 'height': 768}),
    'escritorio_1920': dict(viewport={'width': 1920, 'height': 1080}),
}
SWAL = Path(os.environ.get('SWEETALERT_JS', 'node_modules/sweetalert2/dist/sweetalert2.all.min.js')).read_text()
AXE = Path(os.environ.get('AXE_JS', 'node_modules/axe-core/axe.min.js')).read_text()
OUT = Path(os.environ.get('SGR_SALIDA', 'resultados_navegadores')); OUT.mkdir(exist_ok=True); (OUT / 'shots').mkdir(exist_ok=True)


def login(page, rol):
    page.goto(BASE + '/')
    page.fill('#id_username', f'{rol}@demo.sgr')
    page.fill('#id_password', PW)
    with page.expect_navigation():
        page.click('button[type=submit]')


def links(page):
    hrefs = page.eval_on_selector_all('a.sidebar-link', 'els => els.map(e => e.getAttribute("href"))')
    return sorted({h for h in hrefs if h and h.startswith('/') and 'logout' not in h and 'export' not in h})


results = []
axe_results = []
with sync_playwright() as p:
    browser = p.chromium.launch()
    for vp_name, vp in VIEWPORTS.items():
        for rol in ROLES:
            ctx = browser.new_context(**vp, locale='es-CL')
            ctx.route(re.compile(r'https://cdn\.jsdelivr\.net/npm/sweetalert2.*'), lambda r: r.fulfill(status=200, content_type='application/javascript', body=SWAL))
            page = ctx.new_page()
            errores = []
            page.on('console', lambda m: errores.append(('console', m.text)) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errores.append(('js', str(e))))
            login(page, rol)
            for url in links(page):
                errores.clear()
                t0 = time.time()
                resp = page.goto(BASE + url, wait_until='load')
                carga_ms = round((time.time() - t0) * 1000)
                info = page.evaluate('''() => ({
                    sw: document.documentElement.scrollWidth, iw: window.innerWidth,
                    title: document.title,
                    menu: !!document.querySelector('.role-sidebar, nav'),
                    h1: (document.querySelector('h1')||{}).innerText || '',
                    imgs_sin_carga: [...document.images].filter(i => i.complete && i.naturalWidth === 0).length,
                    css_ok: getComputedStyle(document.body).fontFamily.length > 0 && [...document.styleSheets].some(s => (s.href||'').includes('sgr.css')),
                })''')
                fila = dict(viewport=vp_name, rol=rol, url=url, status=resp.status if resp else None, carga_ms=carga_ms,
                            desborde=info['sw'] > info['iw'] + 1, scroll_width=info['sw'], ancho=info['iw'],
                            titulo=info['title'], h1=info['h1'][:60], imgs_rotas=info['imgs_sin_carga'], css=info['css_ok'],
                            errores=[e for e in errores if 'favicon' not in e[1]][:5])
                results.append(fila)
                if vp_name in ('movil_375', 'laptop_1366') and url.rstrip('/').count('/') <= 1:
                    page.screenshot(path=str(OUT / 'shots' / f'{vp_name}_{rol}{url.replace("/", "_")}.png'), full_page=False)
                if vp_name == 'laptop_1366':
                    page.add_script_tag(content=AXE)
                    r = page.evaluate('''async () => { const r = await axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa']}});
                        return {violations: r.violations.map(v => ({id: v.id, impact: v.impact, help: v.help, tags: v.tags, nodes: v.nodes.length, ejemplo: (v.nodes[0]||{}).target})), passes: r.passes.length}; }''')
                    axe_results.append(dict(rol=rol, url=url, **r))
            ctx.close()
            print(vp_name, rol, 'ok', flush=True)
    browser.close()

json.dump(results, open(OUT / 'compat.json', 'w'), ensure_ascii=False, indent=1)
json.dump(axe_results, open(OUT / 'axe.json', 'w'), ensure_ascii=False, indent=1)
print('paginas', len(results), 'axe', len(axe_results))
