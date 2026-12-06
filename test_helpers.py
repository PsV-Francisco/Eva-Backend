from django.contrib.auth import get_user_model
from django.db import connections

from AdminApp.models import UsuarioCargo, UsuarioDelegacion


def create_user(*, email, password, cargo=None, delegacion=None, **extra_fields):
    user = get_user_model().objects.create_user(
        email=email,
        password=password,
        **extra_fields,
    )
    if cargo is not None:
        UsuarioCargo.objects.create(usuario=user, cargo=cargo)
    if delegacion is not None:
        UsuarioDelegacion.objects.create(usuario=user, delegacion=delegacion)
    return user


class BitacoraFlushMixin:
    """
    Para TransactionTestCase en MariaDB: la bitácora (HU-30) tiene triggers que
    impiden DELETE, y Django limpia la base con DELETE al terminar cada prueba.
    Se quitan los triggers solo durante la limpieza y se vuelven a crear.
    """

    def _fixture_teardown(self):
        from AdminApp import audit_triggers

        for alias in self._databases_names(include_mirrors=False):
            audit_triggers.quitar_triggers(connections[alias])
        try:
            super()._fixture_teardown()
        finally:
            for alias in self._databases_names(include_mirrors=False):
                audit_triggers.crear_triggers(connections[alias])
