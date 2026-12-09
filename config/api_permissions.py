from django.db.models import Q
from rest_framework import permissions
from AdminApp.models import UsuarioCargo


def es_administrador_api(user):
    """Retorna True si el usuario es superusuario, staff o tiene cargo activo Admin/Administrador."""
    if not user or not user.is_authenticated:
        return False
    if getattr(user, 'is_superuser', False) or getattr(user, 'is_staff', False):
        return True
    return UsuarioCargo.objects.filter(
        usuario=user,
        fecha_fin__isnull=True,
    ).filter(
        Q(cargo__nombre__iexact='admin') | Q(cargo__nombre__iexact='administrador')
    ).exists()


class EsAdminParaEscrituraEnMantenedor(permissions.BasePermission):
    """
    Lectura (GET/HEAD/OPTIONS) permitida a cualquier usuario autenticado con JWT.
    Creación, edición y eliminación (POST/PUT/PATCH/DELETE) solo para Perfil Administrador.
    """
    message = 'Solo el Perfil Administrador puede crear, modificar o eliminar registros en este mantenedor.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return es_administrador_api(request.user)


class PermisoTransaccionCompromiso(permissions.BasePermission):
    """
    Usuarios autenticados pueden consultar, crear y actualizar compromisos (GET/POST/PUT/PATCH).
    Solo el Perfil Administrador puede eliminar compromisos (DELETE).
    """
    message = 'Solo el Perfil Administrador puede eliminar compromisos.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method == 'DELETE':
            return es_administrador_api(request.user)
        return True