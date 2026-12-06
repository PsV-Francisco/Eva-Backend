"""
HU-30: triggers de MariaDB/MySQL que impiden editar o borrar la bitácora.
Los usa la migración 0011 y las pruebas que necesitan limpiar la base.
"""

TRIGGER_UPDATE = """
CREATE TRIGGER historial_sin_edicion BEFORE UPDATE ON historial
FOR EACH ROW
BEGIN
    IF NOT (
        NEW.ID <=> OLD.ID
        AND NEW.autor_id <=> OLD.autor_id
        AND NEW.fecha_modificacion <=> OLD.fecha_modificacion
        AND NEW.accion <=> OLD.accion
        AND NEW.valor_anterior <=> OLD.valor_anterior
        AND NEW.valor_nuevo <=> OLD.valor_nuevo
        AND NEW.entidad_afectada <=> OLD.entidad_afectada
        AND (NEW.periodo_id <=> OLD.periodo_id OR NEW.periodo_id IS NULL)
    ) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'La bitacora de auditoria es inmutable';
    END IF;
END
"""

TRIGGER_DELETE = """
CREATE TRIGGER historial_sin_borrado BEFORE DELETE ON historial
FOR EACH ROW
SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'La bitacora de auditoria no se puede borrar'
"""


def crear_triggers(connection):
    if connection.vendor != 'mysql':
        return
    with connection.cursor() as cursor:
        cursor.execute('DROP TRIGGER IF EXISTS historial_sin_edicion')
        cursor.execute('DROP TRIGGER IF EXISTS historial_sin_borrado')
        cursor.execute(TRIGGER_UPDATE)
        cursor.execute(TRIGGER_DELETE)


def quitar_triggers(connection):
    if connection.vendor != 'mysql':
        return
    with connection.cursor() as cursor:
        cursor.execute('DROP TRIGGER IF EXISTS historial_sin_edicion')
        cursor.execute('DROP TRIGGER IF EXISTS historial_sin_borrado')
