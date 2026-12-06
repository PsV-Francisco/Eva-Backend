"""
HU-30 / RF-036 / RNF-008: bitácora de auditoría inmutable.

En MariaDB/MySQL se agregan triggers que rechazan cualquier UPDATE o DELETE
sobre la tabla "historial", aunque se intente desde fuera de Django.
La única actualización permitida es la que hace Django al eliminar un período
vacío (deja periodo_id en NULL sin tocar ningún otro dato del registro).
En SQLite (desarrollo) la protección queda en el modelo y su QuerySet.
"""
import sys

from django.db import migrations

from AdminApp import audit_triggers

def crear_triggers(apps, schema_editor):
    if schema_editor.connection.vendor != 'mysql':
        return
    try:
        audit_triggers.crear_triggers(schema_editor.connection)
    except Exception as exc:  # p. ej. el usuario de la BD no tiene permiso TRIGGER
        sys.stderr.write(
            f'\n  AVISO HU-30: no se pudieron crear los triggers de la bitácora ({exc}).\n'
            '  La protección sigue activa en Django. Con el permiso TRIGGER: migrate AdminApp 0010 y luego migrate.\n'
        )


def quitar_triggers(apps, schema_editor):
    audit_triggers.quitar_triggers(schema_editor.connection)


class Migration(migrations.Migration):

    dependencies = [
        ('AdminApp', '0010_remove_parametrosistema_parametro_sistema_valor_en_rango_and_more'),
    ]

    operations = [
        migrations.RunPython(crear_triggers, quitar_triggers),
    ]
