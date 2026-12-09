from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.shortcuts import redirect, render
from django.urls import NoReverseMatch, reverse
from django.contrib.auth.decorators import login_required

from config.permissions import cargo_key_for_access, roles_activos

import logging

logger = logging.getLogger(__name__)


def permission_denied(request, exception=None):
    """Página 403 del SGR; registra en la bitácora el intento de acceso denegado (HU-26.2)."""
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated:
        try:
            from AdminApp.audit import registrar_historial
            registrar_historial(
                actor=user,
                action='Acceso denegado (403)',
                entity=request.path[:120],
                after={'metodo': request.method, 'ruta': request.get_full_path()[:300]},
            )
        except Exception:
            logger.exception('No se pudo registrar el acceso denegado a %s', request.path)
    return render(request, '403.html', status=403)


from config.manuals import ALIAS as MANUAL_ALIAS, INGRESO as MANUAL_INGRESO, MANUALS


def _role_key(name):
    return (name or '').strip().casefold()


@login_required
def home_redirect(request):
    if getattr(request.user, 'requiere_cambio_password', False):
        return redirect('primer_ingreso')
    cargo = getattr(request.user, 'cargo', None)
    cargo_name = _role_key(getattr(cargo, 'nombre', ''))

    cargo_routes = {
        'funcionario': 'funcionario:home',
        'supervisor': 'supervisor:home',
        'verificador': 'supervisor:home',
        'delegado': 'delegado:home',
        'coordinador': 'coordinador:home',
        'admin': 'administracion:dashboard',
        'administrador': 'administracion:dashboard',
        'vistaf': 'vistaf:home',
        'consulta': 'vistaf:home',
        'usuario de consulta': 'vistaf:home',
    }
    cargo_key = cargo_key_for_access(cargo_name)
    route_name = cargo_routes.get(cargo_key)

    if route_name is None:
        role_names = (
            getattr(role, 'nombre', '')
            for role in roles_activos(request.user)
        )

        for role_name in role_names:
            route_name = cargo_routes.get(cargo_key_for_access(role_name))
            if route_name:
                break

    if route_name is None:
        if getattr(request.user, 'is_superuser', False) or getattr(request.user, 'is_staff', False):
            route_name = 'administracion:dashboard'
        else:
            raise PermissionDenied

    return redirect(route_name)


def _manual_key(name):
    """Traduce el nombre del cargo a la clave del manual (p. ej. Encargado Área Social -> funcionario)."""
    key = _role_key(name)
    if key in MANUALS:
        return key
    if key in MANUAL_ALIAS:
        return MANUAL_ALIAS[key]
    access_key = cargo_key_for_access(key) or ''
    return MANUAL_ALIAS.get(access_key, access_key)


def _manual_screens(manual_data):
    """Pantallas del manual con su enlace (si la ruta existe)."""
    screens = []
    for section, name, url_name, description in manual_data['pantallas']:
        try:
            url = reverse(url_name)
        except NoReverseMatch:
            url = ''
        screens.append({'section': section, 'name': name, 'url': url, 'description': description})
    return screens


@login_required
def manual(request, role=None):
    user_cargo = request.user.cargo
    cargo_name = getattr(user_cargo, 'nombre', '') if user_cargo else ''
    if not cargo_name:
        # Igual que el encabezado: sin cargo vigente se usa el primer rol activo (p. ej. Encargado Área Social).
        first_role = next(iter(roles_activos(request.user)), None)
        cargo_name = getattr(first_role, 'nombre', '') if first_role else ''
    user_cargo_key = _manual_key(cargo_name)
    is_admin = user_cargo_key == 'administrador' or request.user.is_superuser

    if role is None:
        if is_admin:
            return render(request, 'config/manual_index.html', {
                'manuals': [
                    {'key': key, 'label': data['label'], 'summary': data['summary'], 'incluye': data['incluye']}
                    for key, data in MANUALS.items()
                ],
                'user_cargo': user_cargo_key,
                'sgr_role': 'Administración',
            })
        if user_cargo_key not in MANUALS:
            raise PermissionDenied
        role = user_cargo_key

    role_key = _manual_key(role)
    if role_key not in MANUALS:
        raise PermissionDenied
    if not is_admin and role_key != user_cargo_key:
        raise PermissionDenied

    manual_data = MANUALS[role_key]
    # El menú lateral del manual muestra las mismas pantallas que el actor ve en sus módulos.
    sidebar_modules = () if is_admin else tuple(
        {'label': name, 'url_name': url_name}
        for _section, name, url_name, _description in manual_data['pantallas']
    )
    return render(request, 'config/manual.html', {
        'sidebar_modules': sidebar_modules,
        'manual': manual_data,
        'screens': _manual_screens(manual_data),
        'ingreso': MANUAL_INGRESO,
        'role_key': role_key,
        'user_cargo': user_cargo_key,
        'is_admin': is_admin,
        'sgr_role': manual_data['label'],
    })
