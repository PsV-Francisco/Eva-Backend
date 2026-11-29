# Sistema de Gestión de Resultados (SGR)

Sistema web de gestión de resultados para las delegaciones de la Municipalidad de La Serena. Proyecto Integrado, INACAP.

## Integrantes

Francisco Astudillo, Natanael Valdivia y Esteban Heredia

## Descripción

Aplicación Django que permite configurar la estructura organizacional y de medición (delegaciones, territorios, cargos, roles, usuarios, períodos, ítems, metas, ponderaciones y parámetros), registrar actividades con evidencia y reglas de puntuación, gestionar la agenda colectiva de compromisos, el padrón de vecinos y juntas, las atenciones sociales, el tubo de cartas, los hitos y las felicitaciones, y calcular el cumplimiento de cada funcionario con semáforo, tableros, informes y tendencias.

El acceso se valida en el servidor por cargo, permisos de los roles activos y delegación activa. Toda operación relevante queda en una bitácora de solo lectura.

El sistema está desplegado en AWS EC2 (Nginx + Gunicorn + MariaDB). Los datos cargados son de prueba y no corresponden a información municipal real.

## Requisitos e instalación local

- Python 3.12.
- Django 5.2.17 y dependencias fijadas en `requirements.txt`.
- SQLite para desarrollo; MariaDB o MySQL (InnoDB) en producción.
- `DJANGO_SECRET_KEY` es obligatoria para iniciar la aplicación, también en desarrollo.

En PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
$env:DJANGO_SECRET_KEY = (python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
$env:DB_ENGINE = 'sqlite'
$env:DEBUG = 'True'
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Abrir `http://127.0.0.1:8000/`. La configuración local también puede leerse desde `.env`; no guardes credenciales ni claves reales en Git.

Para dejar la clave solo en el archivo local ignorado por Git, genera una con:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copia el resultado en `DJANGO_SECRET_KEY` dentro de `.env`. No uses una clave de ejemplo, no la compartas ni la subas al repositorio.

## Configuración

La aplicación carga variables del entorno y del archivo `.env` en el directorio raíz. Variables principales:

| Variable | Uso |
| --- | --- |
| `DJANGO_SECRET_KEY` | Clave secreta Django; obligatoria para iniciar la aplicación y única por entorno. |
| `DEBUG` | `True` solo en desarrollo; `False` en producción. |
| `ALLOWED_HOSTS` | Hosts HTTP permitidos, separados por coma. |
| `CSRF_TRUSTED_ORIGINS` | Orígenes completos (incluye `https://`), separados por coma; necesario si se usa un dominio distinto al predeterminado. |
| `DB_ENGINE` | `sqlite` (desarrollo) o `mysql` (MariaDB/MySQL en producción). |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Conexión MySQL; usa una cuenta de base de datos con permisos mínimos. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | SMTP para correo de recuperación. |
| `PASSWORD_RESET_DOMAIN` | Host público de los enlaces de recuperación, sin esquema. |
| `PASSWORD_RESET_PROTOCOL` | Protocolo del enlace de recuperación (`http` o `https`); por defecto `http`. En producción con HTTPS, usa `https`. |
| `PASSWORD_RESET_TIMEOUT` | Vigencia del token de enlace en segundos; actualmente 3600 (una hora). |
| `PASSWORD_RESET_RATE_LIMIT`, `PASSWORD_RESET_RATE_WINDOW` | Máximo de solicitudes y ventana en segundos; por defecto 5 y 3600. |
| `PASSWORD_RESET_CODE_TTL_SECONDS` | Vigencia del código; por defecto 600 segundos. |
| `PASSWORD_RESET_CODE_RESEND_SECONDS` | Espera entre reenvíos; por defecto 45 segundos. |
| `PASSWORD_RESET_CODE_MAX_ATTEMPTS` | Intentos de validación permitidos; por defecto 5. |
| `ACCOUNT_ACTIVATION_TOKEN_TTL_SECONDS` | Vigencia del enlace de activación de cuentas nuevas; por defecto 86400 (24 horas). |

En desarrollo, los correos se muestran en la consola. En producción, la aplicación usa SMTP. La recuperación principal envía un enlace con `uidb64` y token firmado, válido durante una hora y de uso único. El código de recuperación de seis dígitos sigue disponible como alternativa; se guarda como hash, vence según `PASSWORD_RESET_CODE_TTL_SECONDS` y se invalida después de un uso. Ambos flujos mantienen respuesta genérica, límite de solicitudes y auditoría.

Los accesos se validan en el servidor combinando los permisos base del cargo con los permisos Django de los roles activos. La delegación activa se limita a las delegaciones autorizadas del usuario.

## Estado de los módulos

Estado a la versión `main` desplegada en EC2.

| Módulo | Estado | Alcance |
| --- | --- | --- |
| Acceso, activación y recuperación | Operativo | Alta de cuentas con enlace de activación de 24 h, primer ingreso obligatorio, recuperación por enlace firmado (1 h) o código alternativo, con límite de solicitudes y auditoría. |
| Cabecera, navegación y delegación activa | Operativo | Plantilla común con menú lateral por cargo y selector limitado a las delegaciones autorizadas. |
| Usuarios, roles, cargos y funciones | Operativo | CRUD con filtros, paginación y exportación; cargos con vigencia; roles con permisos Django; la última cuenta Administrador está protegida. |
| Delegaciones y territorios | Operativo | Mantenedores con activación y desactivación. |
| Tipos, subtipos y catálogos | Operativo | Catálogos normalizados con desactivación segura. |
| Períodos, ítems, metas y ponderaciones | Operativo | Períodos trimestrales con estados; metas mayores que 0; un período solo se cierra si cada funcionario suma 100 % de ponderación; cambios en períodos cerrados requieren autorización. |
| Parámetros del sistema | Operativo | Tope de cumplimiento (120 %) y umbrales ámbar y rojo con vigencia; los valores quedan congelados al cerrar un período. |
| Registro de actividades | Operativo | Código único, clasificación (ejecución, gestión previa u otra gestión), motivo cuando no genera puntaje, máximo 7 actividades puntuables por día y cierre semanal. |
| Evidencias y verificación | Operativo | Validación real de archivos (JPG, PNG, PDF hasta 5 MB) y decisión del supervisor: aprobar con o sin puntaje, pedir corrección o rechazar. |
| Cumplimiento y tablero personal | Operativo | Avance con tope, cumplimiento ponderado, esperado ajustado por ausencias y semáforo. |
| Agenda colectiva y compromisos | Operativo | Códigos `COM-000N`, responsables y reasignación con historial, estados, vencimiento automático y seguimiento público por enlace revocable. |
| Atención social y casos sociales | Operativo | Atenciones por etapa vinculadas a un caso, con tipo, subtipo, vecino y evidencia. |
| Vecinos y juntas de vecinos | Operativo | Padrón con dirigentes, juntas por delegación y territorio. |
| Tubo de cartas | Operativo | Cartas formales con responsable, área derivada, estados, plazos y exportación CSV. |
| Hitos, ausencias y felicitaciones | Operativo | Hitos con responsables y semáforo; ausencias y licencias; felicitaciones validadas por el delegado (máximo 3 aprobadas por período). |
| Resumen de la delegación | Operativo | Alertas de bajo cumplimiento, comparación esperado/real y actividad reciente. |
| Informes y tendencias | Operativo | Informe consolidado y tendencias históricas con filtros y exportación PDF y Excel. |
| Historial y auditoría | Operativo | Bitácora de solo lectura con valores anterior y nuevo, accesos denegados (403) y auditoría de recuperación. |
| Páginas de error | Operativo | 403, 404 y 500 propias; errores AJAX mostrados con SweetAlert. |
| Consulta (`VistaFApp`) | Operativo | Vista de solo lectura; no es una API pública. |
| Manual del Usuario Vista Consulta | Pendiente | El menú muestra "Manual / Ayuda", pero no existe manual para ese cargo (D-18). |

## Rutas principales

- Acceso: `/` (ingreso), `/inicio/`, `/accounts/password-reset/`, `/accounts/activar/<uidb64>/<token>/`, `/accounts/primer-ingreso/`, `/manual/` y `/seguimiento/<token>/` (seguimiento público de compromisos).
- `AdminApp` (`/admin-app/`): `usuarios/`, `roles/`, `cargos/`, `funciones/`, `cargos-funciones/`, `delegaciones/`, `territorios/`, `tipos-atencion/`, `subatenciones/`, `parametros/`, `items/`, `items/metas/`, `ajustes-metas/`, `solicitudes-autorizacion/`, `registros/`, `atenciones-sociales/`, `beneficiados/`, `compromisos/`, `vecinos/`, `juntas/`, `hitos/`, `ausencias/`, `felicitaciones/`, `reclamos/`, `informes-generados/`, `resumen-delegacion/`, `historial/` y `auditoria-recuperacion/`.
- `CoordinadorApp` (`/coordinador/`): `periodos/`, `metas/`, `cargos-funciones/`, `ponderaciones/`, `informes/`, `tendencias/`, `tablero-personal/` y `solicitudes-autorizacion/`.
- `DelegadoApp` (`/delegado/`): agenda colectiva, `resumen/`, `ausencias/` y `felicitaciones/`.
- `FuncionarioApp` (`/funcionario/`): tablero personal, `actividades/`, `cumplimiento/`, `vecinos/`, `juntas/`, `atencion-social/`, `casos-sociales/`, `agenda_colectiva/` y `tubo-cartas/`.
- `SupervisorApp` (`/supervisor/`): revisión de evidencias y actividad reciente de los funcionarios.
- `VistaFApp` (`/consulta/`): consulta de solo lectura.

`Templates/base.html` es la plantilla compartida y `static/css/sgr.css` la hoja de estilos institucional. El fondo con la ilustración de la ciudad se usa solo en la página de ingreso.

## Pruebas y comprobaciones

```powershell
$env:DB_ENGINE = 'sqlite'
$env:DEBUG = 'True'
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py collectstatic --noinput
```

La suite cubre acceso, mantenedores, permisos por rol, informes, autorizaciones, atención social, períodos congelados, clasificación de actividades, activación de cuentas y flujo de cartas. No ejecutes migraciones contra una base de producción como parte de estas comprobaciones.

El plan de pruebas en producción (64 casos, 61 de 66 criterios de aceptación cumplidos, 18 defectos registrados y 17 corregidos) está en el documento *Plan de Pruebas del SGR v1.1*.

### Vista previa del correo de recuperación

Con `DEBUG=True`, Django imprime los correos en la consola en lugar de enviarlos. Para previsualizar el HTML en el navegador, guarda una vista previa temporal. En este archivo local se reemplaza el CID por una ruta de archivo para que el navegador también pueda mostrar el logo:

```powershell
python manage.py shell -c "import tempfile; from pathlib import Path; from django.template.loader import render_to_string; html = render_to_string('emails/recuperar_codigo.html', {'nombre': 'Nombre de prueba', 'codigo': '123456', 'minutos': 10}); html = html.replace('cid:logo_serena', (Path('static/img/logo.png').resolve()).as_uri()); output = Path(tempfile.gettempdir()) / 'recuperar_codigo_preview.html'; output.write_text(html, encoding='utf-8'); print(output)"
```

Abre la ruta impresa en un navegador. El correo real conserva la imagen CID. Este comando solo renderiza la plantilla y guarda un HTML temporal: no envía ningún correo.

## Despliegue en EC2

### Instalación actual

| Componente | Configuración |
| --- | --- |
| Servidor | AWS EC2, Amazon Linux |
| Código | `/var/www/eva-backend`, clon de la rama `main` con su entorno virtual |
| Variables | `/var/www/eva-backend/.env` (no versionado) |
| Aplicación | Gunicorn como servicio systemd `gunicorn` (`config.wsgi`) |
| Servidor web | Nginx (`/etc/nginx/conf.d/eva-backend.conf`, puerto 80): `/static/` desde `staticfiles/`, `/media/` desde `media/` y el resto hacia Gunicorn |
| Base de datos | MariaDB (`DB_ENGINE=mysql`, InnoDB, modo estricto) |

### Publicar una versión

```bash
cd /var/www/eva-backend
git pull
source venv/bin/activate          # o la ruta del entorno virtual del servidor
pip install -r requirements.txt   # solo si cambió requirements.txt
python manage.py migrate          # respaldar antes si hay migraciones
python manage.py collectstatic --noinput   # si cambió CSS, JS o imágenes
sudo systemctl restart gunicorn
```

Después de publicar, verifica el ingreso con cada cargo. Si cambió `sgr.css`, el navegador puede necesitar Ctrl+F5.

Antes de una presentación o puesta en producción definitiva:

- Confirma `DEBUG=False` y que `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` solo contienen los dominios reales (retira los subdominios `sslip.io` usados en las pruebas).
- Publica el sitio con HTTPS y activa `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` y HSTS.
- Programa respaldos de la base de datos y de `media/`.

### Guía para una instalación nueva

1. Prepara una instancia Linux con Python 3.12, Nginx, herramientas de compilación y dependencias de MySQL (`default-libmysqlclient-dev` en Ubuntu). Limita SSH en el grupo de seguridad a las IP administrativas y habilita HTTP/HTTPS según la configuración del proxy.
2. Despliega la rama/revisión aprobada en un directorio de la instancia, crea el entorno virtual e instala dependencias:

   ```bash
   python3.12 -m venv .venv
   . .venv/bin/activate
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. **Antes de desplegar o iniciar el servicio**, crea un archivo de entorno protegido (por ejemplo, `/etc/sgr/sgr.env`, permisos `600`) y agrega `DJANGO_SECRET_KEY` con una clave nueva. Puedes generarla en el servidor con `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` y guardarla en ese archivo; no la escribas en el repositorio ni en logs. La aplicación ahora falla al arrancar si falta la variable. Define también `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `DB_ENGINE=mysql`, las variables `DB_*`, SMTP, `PASSWORD_RESET_DOMAIN=sgr.ejemplo.cl` y `PASSWORD_RESET_PROTOCOL=https`. Configura el protocolo como `https` solo cuando el dominio ya esté publicado detrás de HTTPS.
4. Configura MySQL o RDS con InnoDB, crea una base y una cuenta de servicio de privilegios mínimos. Permite conexiones solo desde el grupo de seguridad de EC2 y respalda la base de destino antes de actualizarla.
5. Desde el directorio de la aplicación, activa el entorno virtual y verifica la configuración antes de tocar la base:

   ```bash
   python manage.py check --deploy
   python manage.py migrate --plan
   ```

   Revisa el plan y el respaldo. Luego aplica las migraciones aprobadas con `python manage.py migrate` y publica los estáticos con `python manage.py collectstatic --noinput`. Esta rama incorpora migraciones iniciales y cambios posteriores de esquema. Si actualizas una base existente, contrasta su historial (`showmigrations`) y las tablas con el plan antes de continuar; no ejecutes migraciones sobre datos reales sin respaldo y revisión.
6. Ejecuta `config.wsgi:application` con Gunicorn bajo un servicio `systemd`, enlazado solo a `127.0.0.1` o a un socket Unix. Como guía, el servicio puede iniciar con:

   ```ini
   [Service]
   User=sgr
   Group=www-data
   WorkingDirectory=/opt/sgr
   EnvironmentFile=/etc/sgr/sgr.env
   ExecStart=/opt/sgr/.venv/bin/gunicorn --workers 3 --bind 127.0.0.1:8000 config.wsgi:application
   Restart=on-failure
   ```

   Configura Nginx como proxy inverso hacia `127.0.0.1:8000` y sirve `/static/` desde `/opt/sgr/staticfiles/`. Mantén el proceso bajo un usuario del sistema sin privilegios y habilita HTTPS con un certificado válido antes de usar el sitio públicamente.
7. Reinicia el servicio, verifica `systemctl status <servicio>` y los logs, y prueba en el sitio: login, recepción del enlace de recuperación por SMTP y su vencimiento/uso único, recuperación por código alternativa, cambio de delegación autorizada, CRUD/exportación, alta de atención, relación tipo/Sub Atención y acceso denegado a rutas no autorizadas.
8. Mantén respaldos y monitoreo de base y medios. No uses `runserver` como servidor de producción.

## Roles y permisos

Los roles se administran desde **Administración → Roles**. Cada rol mantiene un
grupo de Django asociado y sus permisos son permisos Django (`Group` y
`Permission`); las asignaciones del usuario se sincronizan con sus grupos. No
se requiere un comando manual separado para inicializar los grupos.

La autorización conserva los accesos del cargo actual y concede acceso
adicional si uno de los roles **activos** del usuario contiene el permiso de la
vista. Un rol desactivado deja de otorgar permisos de inmediato. Un rol no
revoca accesos heredados del cargo. El cargo `admin` o
`administrador` mantiene acceso total; las cuentas superusuario también pueden
acceder a las vistas protegidas aunque no tengan ese cargo. Los permisos
adicionales respetan además los filtros de delegación y las reglas de negocio
existentes.

Las cuentas no administradoras que gestionen usuarios o roles solo pueden
asignar permisos que su propia cuenta ya posee. La aplicación registra en el
Historial la creación, edición, duplicación y eliminación de roles y los
cambios de asignación de roles a usuarios. Los roles marcados como protegidos
(incluidos los nombres críticos preexistentes) no se pueden editar ni eliminar.
La última cuenta Administrador activa no se puede desactivar, degradar ni
eliminar; estas restricciones se aplican también en el servidor.

### Permiso y vistas protegidas

El catálogo está definido en `config/permissions.py` (133 permisos). El chequeo de Django verifica que cada vista protegida por `cargo_required` tenga una asociación exacta con el catálogo; si falta, la aplicación no inicia. La tabla resume los permisos de acceso a pantallas que aparecen en el menú; las acciones de alta, edición, eliminación y las llamadas AJAX tienen permisos específicos adicionales en el catálogo.

| Módulo | Permiso | Vista protegida |
|---|---|---|
| Administración | `access_admin_users` | `administracion:home` |
| Administración | `access_admin_parameters` | `administracion:parametros` |
| Administración | `access_admin_delegations` | `administracion:delegaciones` |
| Administración | `access_admin_territories` | `administracion:territorios` |
| Administración | `access_admin_positions` | `administracion:cargos` |
| Administración | `access_admin_functions` | `administracion:funciones` |
| Administración | `access_admin_position_functions` | `administracion:cargos-funciones` |
| Administración | `access_admin_roles` | `administracion:roles` |
| Administración | `access_admin_attention_types` | `administracion:tipos-atencion` |
| Administración | `access_admin_subattentions` | `administracion:subatenciones` |
| Administración | `access_admin_goals` | `administracion:metas` |
| Administración | `manage_admin_goal_adjustments` | `administracion:ajustes-metas` |
| Administración | `access_admin_generated_reports` | `administracion:informes-generados` |
| Administración | `access_admin_delegation_summary` | `administracion:resumen-delegacion` |
| Administración | `review_closed_period_authorizations` | `administracion:solicitudes-autorizacion` |
| Administración | `access_admin_history` | `administracion:historial` |
| Administración | `access_admin_password_audit` | `administracion:auditoria-recuperacion` |
| Administración | `access_admin_beneficiados` | `administracion:beneficiados` |
| Administración | `access_admin_neighbors` | `administracion:vecinos` |
| Administración | `access_admin_neighborhood_associations` | `administracion:juntas` |
| Administración | `access_admin_records` | `administracion:registros` |
| Administración | `access_admin_social_attentions` | `administracion:atenciones-sociales` |
| Administración | `access_admin_commitments` | `administracion:compromisos` |
| Administración | `access_admin_absences` | `administracion:ausencias` |
| Administración | `access_admin_congratulations` | `administracion:felicitaciones` |
| Administración | `access_admin_complaints` | `administracion:reclamos` |
| Administración | `access_admin_milestones` | `administracion:hitos` |
| Metas y seguimiento | `access_admin_items` | `administracion:items` |
| Metas y seguimiento | `search_admin_items_ajax` | `administracion:buscar_items_ajax` |
| Coordinador | `manage_periods` | `coordinador:home` |
| Coordinador | `manage_coordinator_periods` | `coordinador:periodos` |
| Coordinador | `manage_coordinator_goals` | `coordinador:metas` |
| Coordinador | `manage_coordinator_position_functions` | `coordinador:cargos_funciones` |
| Coordinador | `view_coordinator_weights` | `coordinador:ponderaciones` |
| Coordinador | `view_coordinator_reports` | `coordinador:informes` |
| Coordinador | `view_coordinator_trends` | `coordinador:tendencias` |
| Coordinador | `view_coordinator_personal` | `coordinador:personal` |
| Coordinador | `request_closed_period_authorization` | `coordinador:solicitudes_autorizacion` |
| Funcionario | `access_employee_dashboard` | `funcionario:home` |
| Funcionario | `manage_employee_activities` | `funcionario:gestion_actividades` |
| Funcionario | `manage_employee_compliance` | `funcionario:cumplimiento` |
| Funcionario | `access_funcionario_vecinos` | `funcionario:vecinos` |
| Funcionario | `access_funcionario_juntas` | `funcionario:juntas` |
| Funcionario | `manage_social_care` | `funcionario:atencion_social` |
| Funcionario | `search_social_applicants` | `funcionario:buscar_solicitantes_vista` |
| Funcionario | `access_social_cases` | `funcionario:casos_sociales` |
| Funcionario | `manage_collective_agenda` | `funcionario:agenda_colectiva` |
| Funcionario | `manage_letter_tube` | `funcionario:tubo_cartas` |
| Supervisor / Verificador | `review_evidence` | `supervisor:home` |
| Delegado | `manage_commitments` | `delegado:home` |
| Delegado | `manage_delegation_absences` | `delegado:ausencias` |
| Delegado | `manage_delegation_congratulations` | `delegado:felicitaciones` |
| Delegado | `view_delegation_summary` | `delegado:resumen` |
| Consulta | `view_public_reports` | `vistaf:home` |
