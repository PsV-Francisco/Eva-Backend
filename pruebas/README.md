# Pruebas de navegador, carga y regresión del SGR

Scripts del Plan de Pruebas (secciones 7.4 a 7.12) que no forman parte de la batería de Django.
La batería automatizada se ejecuta aparte con `python manage.py test`.

**No ejecutar contra producción** salvo `recorrido_regresion.js`, que solo hace lecturas.
Los demás crean datos, aprueban evidencias o sobrecargan el servidor.

## Requisitos

```bash
pip install playwright locust
python -m playwright install chromium
npm install axe-core@4 sweetalert2@11    # en esta carpeta
```

## Ambiente local

1. Base MariaDB vacía con las migraciones aplicadas (`python manage.py migrate`).
2. Datos de demostración (14 usuarios de los 6 actores, contraseña en `SGR_DEMO_PASSWORD`):
   `python pruebas/datos_demo.py`
3. Servidor como en producción: Gunicorn detrás de Nginx, o `python manage.py runserver 8080` para una prueba rápida.

## Scripts

| Archivo | Tipo de prueba | Uso |
|---|---|---|
| `uat_e2e.py` | UAT de punta a punta (9 escenarios) | `python pruebas/uat_e2e.py` (reiniciar la base antes de repetirlo) |
| `compatibilidad_accesibilidad.py` | Compatibilidad (4 tamaños de pantalla) y accesibilidad (axe-core, WCAG 2.1 AA) | `python pruebas/compatibilidad_accesibilidad.py` |
| `locustfile.py` | Carga y estrés | `locust -f pruebas/locustfile.py --headless -u 50 -r 10 --run-time 50s -H http://localhost:8080 --csv u50` |
| `recorrido_regresion.js` | Regresión: recorre todas las páginas del actor con GET | Pegar en la consola del navegador con la sesión del actor abierta; leer `window.__res` |

Variables: `SGR_BASE_URL` (por defecto `http://localhost:8080`), `SGR_DEMO_PASSWORD`, `SGR_SALIDA`, `AXE_JS`, `SWEETALERT_JS`.
