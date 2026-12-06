"""
Manual / Ayuda del SGR: contenido por actor.

Cada manual describe las pantallas que el actor ve en su menú lateral, las tareas
paso a paso y las reglas que el sistema aplica. Las rutas ("url") son nombres de
URL de Django; la vista los convierte en enlaces.

Actores oficiales: Administrador, Coordinador, Delegado, Supervisor, Funcionario
(incluye al Encargado social, que es un rol del Funcionario) y Usuario Vista Consulta.
"""

INGRESO = {
    'titulo': 'Ingreso al sistema y contraseña',
    'pasos': [
        'Ingresa a la página de inicio del SGR con tu correo institucional y tu contraseña, y presiona INGRESAR.',
        'Cuenta nueva: el Administrador crea tu cuenta y te llega un correo con un enlace de activación de un solo uso, válido por 24 horas. Al abrirlo defines tu contraseña definitiva.',
        'Si el sistema te pide cambiar la contraseña en el primer ingreso, crea una nueva antes de continuar; no podrás usar el sistema hasta hacerlo.',
        '¿Olvidaste tu contraseña? Usa el enlace "¿Olvidaste tu contraseña?" de la pantalla de ingreso, escribe tu correo y sigue las instrucciones que llegan a tu bandeja (enlace o código de un solo uso, con vencimiento).',
        'Si tienes más de una delegación autorizada, elige la delegación activa en la parte superior; las pantallas muestran solo la información de esa delegación.',
        'Para salir usa el botón "Salir" de la esquina superior derecha, sobre todo en equipos compartidos.',
    ],
}

MANUALS = {
    'administrador': {
        'label': 'Administrador',
        'incluye': 'Cargo Administrador (acceso total).',
        'summary': (
            'Mantiene la estructura del sistema: usuarios, cargos, roles, delegaciones y territorios, '
            'catálogos y parámetros. Puede consultar y corregir los registros de todas las delegaciones, '
            'resolver solicitudes de autorización, reabrir períodos y auditar todo lo que ocurre en la bitácora.'
        ),
        'pantallas': [
            ('Organización', 'Usuarios', 'administracion:home', 'Crea cuentas, asigna cargo, roles y delegaciones, y activa o desactiva usuarios.'),
            ('Organización', 'Cargos', 'administracion:cargos', 'Mantiene los cargos base (Funcionario, Delegado, Supervisor, etc.).'),
            ('Organización', 'Funciones y Cargos por función', 'administracion:funciones', 'Define las funciones y qué cargo cumple cada una.'),
            ('Organización', 'Delegaciones', 'administracion:delegaciones', 'Crea, edita, activa o desactiva delegaciones municipales.'),
            ('Organización', 'Roles y permisos', 'administracion:roles', 'Define perfiles de acceso (por ejemplo, Encargado social) y sus permisos.'),
            ('Territorio', 'Territorios', 'administracion:territorios', 'Mantiene los territorios de cada delegación.'),
            ('Territorio', 'Vecinos y Juntas de Vecinos', 'administracion:juntas', 'Consulta y corrige vecinos y organizaciones comunitarias de todas las delegaciones.'),
            ('Territorio', 'Hitos', 'administracion:hitos', 'Registra hitos territoriales de la gestión.'),
            ('Operación', 'Tipo de Atención y Sub Atención', 'administracion:tipos-atencion', 'Catálogos que se usan al registrar actividades y atenciones.'),
            ('Operación', 'Registros, Atenciones, Compromisos, Ausencias, Felicitaciones', 'administracion:registros', 'Consulta y corrección de lo que registran los demás actores, con delegación filtrable.'),
            ('Operación', 'Reclamos', 'administracion:reclamos', 'Registra reclamos contra un funcionario; cada reclamo completo descuenta puntos de su avance.'),
            ('Operación', 'Solicitudes de autorización', 'administracion:solicitudes-autorizacion', 'Aprueba, rechaza o revoca las solicitudes de Coordinación para operar sobre períodos cerrados.'),
            ('Metas y seguimiento', 'Ítems y metas, Metas, Ajustes de Metas', 'administracion:items', 'Ítems que se miden y metas por funcionario, ítem y período.'),
            ('Metas y seguimiento', 'Gestión de períodos', 'coordinador:periodos', 'Consulta los períodos y reabre un período cerrado cuando corresponde.'),
            ('Metas y seguimiento', 'Parámetros del sistema', 'administracion:parametros', 'Semáforo (rojo/ámbar), tope de cumplimiento, umbral de delegación, días de autorización y descuento por reclamo.'),
            ('Informes', 'Informes de Coordinación, Informes Generados, Tendencias históricas', 'coordinador:informes', 'Informes consolidados (PDF, Excel, CSV) y análisis por trimestre.'),
            ('Auditoría', 'Historial', 'administracion:historial', 'Bitácora inmutable: quién hizo qué, cuándo y con qué valores.'),
            ('Auditoría', 'Auditoría de recuperación', 'administracion:auditoria-recuperacion', 'Intentos de recuperación de contraseña y activaciones de cuenta.'),
        ],
        'tareas': [
            {'titulo': 'Crear la cuenta de un nuevo funcionario', 'pasos': [
                'Abre Organización › Usuarios y usa el formulario "Crear usuario".',
                'Completa nombre, correo institucional, cargo y delegación (y roles adicionales si corresponde, por ejemplo Encargado social).',
                'Guarda: la cuenta queda pendiente y el sistema envía al correo un enlace de activación de un solo uso válido por 24 horas.',
                'Si el enlace venció o no llegó, usa la opción de reenviar la activación en la fila del usuario.',
            ]},
            {'titulo': 'Ajustar los parámetros de evaluación', 'pasos': [
                'Abre Metas y seguimiento › Parámetros del sistema.',
                'Modifica el semáforo, el tope de cumplimiento, el umbral de delegación o el descuento por reclamo.',
                'Indica desde qué fecha rige el cambio y guarda.',
                'Los trimestres ya cerrados no cambian: conservan las reglas vigentes al momento de su cierre.',
            ]},
            {'titulo': 'Registrar un reclamo contra un funcionario', 'pasos': [
                'Abre Operación › Reclamos y presiona "Nuevo registro".',
                'Elige el funcionario, ítem y período, y completa fecha, ubicación, descripción y evidencia o respaldo (por ejemplo, el folio OIRS). Todos son obligatorios.',
                'Al guardar, el reclamo descuenta los puntos indicados en el parámetro "Descuento por reclamo" del avance del funcionario en ese ítem.',
                'Cuando se resuelva, edítalo y cambia su estado a Cerrado; la edición queda en la bitácora y el descuento se mantiene.',
            ]},
            {'titulo': 'Resolver una solicitud de autorización de período', 'pasos': [
                'Abre la pantalla Solicitudes de autorización.',
                'Revisa el período, el motivo y quién la pidió.',
                'Aprueba indicando la vigencia (máximo según el parámetro de días de autorización) o recházala con una observación.',
                'Si ya no se necesita, revoca una autorización aprobada.',
            ]},
            {'titulo': 'Reabrir un período cerrado', 'pasos': [
                'Abre Metas y seguimiento › Gestión de períodos.',
                'Ubica el período cerrado y presiona "Reabrir". Solo el Administrador puede hacerlo.',
                'La reapertura queda registrada en la bitácora; avisa a Coordinación para que vuelva a cerrarlo cuando termine el ajuste.',
            ]},
            {'titulo': 'Auditar un cambio', 'pasos': [
                'Abre Auditoría › Historial.',
                'Filtra por usuario, acción (por ejemplo "Editar metas por usuario, ítem y período"), entidad o fechas.',
                'Compara las columnas Valor anterior y Valor nuevo. Exporta a CSV si necesitas respaldo.',
            ]},
        ],
        'reglas': [
            'La bitácora es inmutable: ningún registro de auditoría se puede editar ni borrar, ni desde el sistema ni directamente en la base de datos.',
            'Los cargos críticos del sistema no se pueden renombrar ni eliminar.',
            'No puedes desactivar tu propia cuenta ni otra cuenta superadministradora.',
            'Un período cerrado solo lo reabre el Administrador; un período con información asociada no se puede eliminar.',
            'Un reclamo solo cuenta si está completo (fecha, ubicación, descripción, evidencia y funcionario); el descuento queda fijo al registrarlo.',
            'En un período cerrado no se pueden crear, editar ni eliminar reclamos o felicitaciones.',
        ],
        'faq': [
            ('¿Puedo ver los manuales de los otros perfiles?', 'Sí. Desde "Manual / Ayuda" el Administrador abre el manual de cualquier actor.'),
            ('Un usuario dice que no le llegó el correo de activación.', 'Revisa que el correo esté bien escrito y reenvía la activación desde Usuarios. El enlace dura 24 horas y sirve una sola vez.'),
            ('¿Por qué no puedo borrar un usuario?', 'Si el usuario tiene acciones en la bitácora, se conserva para no perder la trazabilidad. Desactívalo en su lugar.'),
            ('Cambié un parámetro y un trimestre antiguo no cambió.', 'Es lo esperado: los trimestres cerrados usan las reglas congeladas al cerrarlos.'),
        ],
    },
    'coordinador': {
        'label': 'Coordinador',
        'incluye': 'Cargo Coordinador.',
        'summary': (
            'Planifica y controla el desempeño: administra los períodos (trimestres), asigna metas y '
            'ponderaciones a cada funcionario, cierra los trimestres y analiza los resultados por '
            'delegación, cargo y funcionario.'
        ),
        'pantallas': [
            ('Metas y seguimiento', 'Panel de Coordinación', 'coordinador:home', 'Resumen de períodos, metas, funcionarios, registros y evidencias pendientes.'),
            ('Metas y seguimiento', 'Tablero Personal', 'coordinador:personal', 'Tu propio avance si tienes metas asignadas.'),
            ('Metas y seguimiento', 'Gestión de períodos', 'coordinador:periodos', 'Crea, edita y cierra trimestres.'),
            ('Metas y seguimiento', 'Gestión de metas', 'coordinador:metas', 'Asigna a cada funcionario sus ítems, meta y ponderación por período.'),
            ('Metas y seguimiento', 'Ponderaciones', 'coordinador:ponderaciones', 'Revisa y guarda la planificación de cada funcionario; debe sumar exactamente 100 %.'),
            ('Metas y seguimiento', 'Ítems y metas', 'administracion:items', 'Catálogo de ítems que se miden.'),
            ('Organización', 'Funciones por cargo', 'coordinador:cargos_funciones', 'Consulta qué funciones cumple cada cargo.'),
            ('Operación', 'Solicitar autorización', 'coordinador:solicitudes_autorizacion', 'Pide al Administrador autorización para operar sobre un período cerrado.'),
            ('Informes', 'Informes de gestión', 'coordinador:informes', 'Informe consolidado por delegación con exportación a PDF, Excel y CSV.'),
            ('Informes', 'Tendencias históricas', 'coordinador:tendencias', 'Evolución entre períodos y análisis de un trimestre: semanal/mensual, por cargo y por funcionario.'),
        ],
        'tareas': [
            {'titulo': 'Crear un trimestre', 'pasos': [
                'Abre Gestión de períodos y completa nombre, fecha de inicio y fecha de término.',
                'Guarda: el período queda Abierto y ya se le pueden asignar metas.',
            ]},
            {'titulo': 'Asignar metas y ponderaciones a un funcionario', 'pasos': [
                'Abre Gestión de metas, elige el funcionario, el ítem y el período, e ingresa la meta (mayor que 0), la ponderación (%) y observaciones.',
                'Repite con cada ítem del funcionario.',
                'Abre Ponderaciones: verás la suma por funcionario ("Cumple 100 %", "Incompleta" o "Excede 100 %").',
                'Ajusta meta, ponderación u observaciones directamente en la tabla del funcionario y presiona "Guardar planificación". Solo se guarda si la suma es exactamente 100 %; el total se calcula en vivo mientras escribes.',
            ]},
            {'titulo': 'Cerrar un trimestre', 'pasos': [
                'Verifica en Ponderaciones que todos los funcionarios del período sumen 100 %; si alguno no cumple, el sistema no permite cerrar.',
                'Abre Gestión de períodos y presiona "Cerrar" en el período.',
                'Al cerrarse, sus resultados quedan congelados con las reglas vigentes (semáforo, tope y umbral) y todo pasa a solo lectura.',
            ]},
            {'titulo': 'Analizar un trimestre (evolución, cargos y funcionarios)', 'pasos': [
                'Abre Informes › Tendencias históricas. Por defecto se analiza el trimestre en curso.',
                'En "Trimestre a analizar" elige otro período si lo necesitas (los cerrados indican "cerrado") y en "Evolución" elige Semanal o Mensual. Presiona Filtrar.',
                'Revisa el gráfico y la tabla de evolución: avance real promedio frente al esperado en cada corte.',
                'En "Totales por cargo" presiona "Ver funcionarios" para bajar al equipo de ese cargo y luego "Ver detalle" para ver cada ítem del funcionario (meta, ponderación, avance, cumplimiento y semáforo).',
            ]},
            {'titulo': 'Generar un informe consolidado', 'pasos': [
                'Abre Informes de gestión y filtra por período y delegación.',
                'Exporta con los botones PDF, Excel o CSV. Cada exportación queda registrada en la bitácora.',
            ]},
        ],
        'reglas': [
            'La meta debe ser mayor que 0 y la ponderación estar entre 0,01 % y 100 %.',
            'La planificación de un funcionario debe sumar exactamente 100 %; si no, no se guarda ni se puede cerrar el período.',
            'Solo Coordinación cierra períodos y solo el Administrador los reabre.',
            'Un período cerrado es de solo lectura: actividades, evidencias, metas, felicitaciones y reclamos no se pueden modificar.',
            'Cada cambio de metas y ponderaciones queda en la bitácora con usuario, fecha, valores anteriores y nuevos.',
        ],
        'faq': [
            ('No puedo guardar la planificación de un funcionario.', 'Revisa el mensaje: indica cuánto falta o sobra para llegar a 100 %, o qué meta no es mayor que 0.'),
            ('¿Puedo modificar un trimestre cerrado?', 'No directamente. Pide autorización en "Solicitar autorización"; el Administrador la aprueba o reabre el período.'),
            ('¿Qué significa "resultados congelados"?', 'Que el trimestre está cerrado y se evalúa con las reglas que regían al cerrarlo, aunque los parámetros cambien después.'),
        ],
    },
    'delegado': {
        'label': 'Delegado',
        'incluye': 'Cargo Delegado (uno por delegación municipal).',
        'summary': (
            'Lidera la delegación: gestiona la agenda colectiva de compromisos con la comunidad, '
            'valida las felicitaciones formales de los vecinos, registra ausencias justificadas e hitos '
            'y sigue el desempeño de los funcionarios de su delegación.'
        ),
        'pantallas': [
            ('Operación', 'Agenda colectiva', 'delegado:home', 'Compromisos de la delegación: creación, responsables, estados y seguimiento.'),
            ('Operación', 'Resumen de la delegación', 'delegado:resumen', 'Semáforo de la delegación, avance real frente al esperado, alertas de bajo cumplimiento y exportación a Excel.'),
            ('Operación', 'Felicitaciones vecinales', 'delegado:felicitaciones', 'Registra y valida felicitaciones formales con respaldo; solo las aprobadas suman puntaje.'),
            ('Operación', 'Ausencias justificadas', 'delegado:ausencias', 'Registra licencias y ausencias para que no afecten el avance esperado del funcionario.'),
            ('Operación', 'Tubo de Cartas', 'funcionario:tubo_cartas', 'Registro de correspondencia recibida y su seguimiento.'),
            ('Territorio', 'Hitos', 'administracion:hitos', 'Registra hitos relevantes del territorio.'),
        ],
        'tareas': [
            {'titulo': 'Crear un compromiso y asignar responsables', 'pasos': [
                'Abre Agenda colectiva y crea un compromiso con su descripción, fecha y funcionarios responsables.',
                'Actualiza su estado a medida que avanza (Pendiente, En proceso, Realizado, Cerrado, No aplica).',
                'Si cambias los responsables (reasignación), el cambio queda en la bitácora con los responsables anteriores y nuevos.',
            ]},
            {'titulo': 'Registrar y validar una felicitación formal', 'pasos': [
                'Abre Felicitaciones vecinales.',
                'Elige el funcionario felicitado (ítem y período), el vecino remitente, la fecha, la ubicación y a quién fue dirigida (Delegado o Delegación), y adjunta el respaldo (PDF, JPG o PNG, máximo 5 MB).',
                'La felicitación queda Pendiente y todavía no suma puntaje.',
                'Revisa el respaldo con "Ver respaldo" y presiona Aprobar; recién entonces suma 1 punto al funcionario (máximo 3 por período).',
                'Si no corresponde (por ejemplo, un mensaje personal sin respaldo institucional), presiona Rechazar y escribe el motivo.',
            ]},
            {'titulo': 'Registrar una ausencia justificada', 'pasos': [
                'Abre Ausencias justificadas, elige el funcionario e indica fechas y motivo.',
                'Esos días se descuentan del avance esperado del funcionario, para no exigirle metas en días no trabajados.',
            ]},
            {'titulo': 'Revisar el desempeño de la delegación', 'pasos': [
                'Abre Resumen de la delegación y elige el período.',
                'Revisa el semáforo de cada funcionario, las alertas de bajo cumplimiento y la comparación esperado versus real.',
                'Exporta a Excel si necesitas compartirlo.',
            ]},
        ],
        'reglas': [
            'Solo las felicitaciones aprobadas por el Delegado generan puntaje; las pendientes y rechazadas no suman.',
            'Una felicitación ya validada no se puede volver a modificar, y en un período cerrado ya no se puede validar.',
            'Los compromisos y felicitaciones de un período cerrado son de solo lectura.',
            'Cada cambio de estado o de responsables de un compromiso queda en la bitácora.',
        ],
        'faq': [
            ('¿Por qué no aparece un funcionario al registrar una felicitación?', 'Solo aparecen funcionarios de tu delegación con el ítem de felicitaciones en un período abierto.'),
            ('¿Puedo aprobar una felicitación sin respaldo?', 'No: el respaldo es obligatorio para registrarla.'),
            ('¿Puedo cambiar la delegación activa?', 'Sí, solo entre las delegaciones autorizadas para tu cuenta, desde la parte superior de la pantalla.'),
        ],
    },
    'supervisor': {
        'label': 'Supervisor',
        'incluye': 'Cargo Supervisor (también llamado Verificador).',
        'summary': (
            'Revisa y valida las evidencias que respaldan las actividades y compromisos. '
            'Su decisión determina si una actividad suma puntaje al funcionario.'
        ),
        'pantallas': [
            ('Operación', 'Validar evidencias', 'supervisor:home', 'Evidencias pendientes, tus revisiones recientes y el control de actividad reciente de los funcionarios.'),
        ],
        'tareas': [
            {'titulo': 'Revisar una evidencia', 'pasos': [
                'Abre Validar evidencias y selecciona una evidencia pendiente.',
                'Abre el archivo y compáralo con la actividad registrada (fecha, vecino, descripción).',
                'Elige la decisión: Aprobada, Aprobada (no pondera), Rechazada o Solicitar corrección.',
                'Para Rechazar o Solicitar corrección escribe el motivo en Observación (es obligatorio) y guarda.',
            ]},
        ],
        'reglas': [
            'Solo las actividades con evidencia Aprobada suman puntaje; "Aprobada (no pondera)" la valida pero no suma.',
            'Rechazar o solicitar corrección exige una observación que el funcionario verá.',
            'Una evidencia ya revisada no se puede volver a decidir.',
            'Las evidencias de un período cerrado son de solo lectura.',
        ],
        'faq': [
            ('¿Qué pasa si solicito corrección?', 'La actividad queda Observada para que el funcionario la corrija y vuelva a enviar la evidencia.'),
            ('¿Dónde veo mis decisiones anteriores?', 'En la sección "Mis revisiones recientes" de la misma pantalla.'),
        ],
    },
    'funcionario': {
        'label': 'Funcionario',
        'incluye': 'Cargo Funcionario, incluido el rol Encargado social.',
        'summary': (
            'Registra en terreno su trabajo con la comunidad: actividades con evidencia, atenciones y '
            'casos sociales, vecinos y organizaciones comunitarias, compromisos y correspondencia. '
            'Su Tablero Personal muestra el avance de sus metas.'
        ),
        'pantallas': [
            ('Operación', 'Tablero Personal', 'funcionario:home', 'Tu avance por ítem, cumplimiento, semáforo y avance esperado del período.'),
            ('Operación', 'Gestión de Actividades', 'funcionario:gestion_actividades', 'Registra, edita y consulta tus actividades y sus evidencias.'),
            ('Operación', 'Atenciones', 'funcionario:atencion_social', 'Registro de atenciones a vecinos y solicitantes.'),
            ('Operación', 'Gestión de Casos Sociales', 'funcionario:casos_sociales', 'Seguimiento de casos sociales y sus gestiones.'),
            ('Operación', 'Agenda Colectiva', 'funcionario:agenda_colectiva', 'Compromisos de la delegación en los que participas.'),
            ('Operación', 'Tubo de Cartas', 'funcionario:tubo_cartas', 'Registro y seguimiento de correspondencia.'),
            ('Territorio', 'Gestión de Vecinos', 'funcionario:vecinos', 'Ficha de vecinos (RUT, contacto, junta de vecinos).'),
            ('Territorio', 'Gestión Junta de Vecinos', 'funcionario:juntas', 'Organizaciones comunitarias: crear, consultar, modificar y desactivar.'),
        ],
        'tareas': [
            {'titulo': 'Registrar una actividad', 'pasos': [
                'Abre Gestión de Actividades y, en "Ingresar Nueva Gestión", completa fecha, ítem, tipo, subtipo y descripción.',
                'Indica el vecino atendido (o al menos su nombre o teléfono) y la clasificación: Ejecución, Gestión previa u Otra gestión.',
                'Adjunta la evidencia (PDF, JPG o PNG, máximo 5 MB) y guarda.',
                'La actividad queda Pendiente hasta que el Supervisor revise la evidencia; si la aprueba, suma 1 punto.',
            ]},
            {'titulo': 'Corregir una actividad observada', 'pasos': [
                'En Gestión de Actividades, en "Mis Actividades Registradas", busca las que tienen el estado Observada (en amarillo) y lee la observación del Supervisor.',
                'Corrige la información o reemplaza la evidencia y vuelve a guardar.',
            ]},
            {'titulo': 'Registrar una organización comunitaria', 'pasos': [
                'Abre Gestión Junta de Vecinos y elige el tipo (junta de vecinos, club deportivo, club de adulto mayor, centro de madres, agrupación cultural u otra).',
                'Completa nombre, domicilio legal, N° RPJ, fechas de constitución e inscripción, N° de registro, delegación y territorio. Socios activos es opcional.',
                'Guarda: el sistema asigna un código automático (OC-000001) que puedes usar para buscarla.',
                'Para modificarla usa "Editar"; para dejar de usarla, "Desactivar" (deja de aparecer al registrar vecinos nuevos y se puede volver a activar).',
            ]},
            {'titulo': 'Revisar tu avance', 'pasos': [
                'Abre Tablero Personal (es tu pantalla de inicio) y elige el período.',
                'Compara tu avance real con el esperado a la fecha y revisa en "Detalle por ítem" el semáforo de cada ítem (verde, ámbar o rojo). "Cómo se calcula" explica la fórmula.',
            ]},
        ],
        'reglas': [
            'Las actividades de una semana se pueden registrar o editar hasta el lunes siguiente a las 23:59; después la semana queda cerrada.',
            'Se pueden registrar como máximo 7 actividades puntuables por día.',
            'No suman puntaje: las gestiones previas de coordinación, las "otras gestiones" y las actividades sin nombre ni teléfono del vecino (se guardan igual por trazabilidad).',
            'Solo suman las actividades con evidencia aprobada por el Supervisor.',
            'Los reclamos completos registrados por el Administrador descuentan puntos del ítem correspondiente; el avance nunca baja de 0.',
            'En un período cerrado todo es de solo lectura.',
        ],
        'faq': [
            ('Mi actividad no suma puntaje.', 'Revisa que la evidencia esté aprobada, que la clasificación sea Ejecución y que tenga el nombre o teléfono del vecino.'),
            ('Aparece "El período semanal está cerrado".', 'Pasó el lunes 23:59 de la semana siguiente; ya no se puede registrar en esa fecha.'),
            ('No veo una junta de vecinos al registrar un vecino.', 'Puede estar desactivada o pertenecer a otra delegación.'),
        ],
    },
    'consulta': {
        'label': 'Usuario Vista Consulta',
        'incluye': 'Cargo de consulta (Usuario Vista Funcional / Consulta).',
        'summary': (
            'Consulta en modo de solo lectura la información de gestión de su delegación: '
            'actividades, compromisos, evidencias pendientes y avance consolidado. No puede crear ni modificar datos.'
        ),
        'pantallas': [
            ('Consulta', 'Búsqueda de información', 'vistaf:home', 'Buscador y avance consolidado de la delegación activa.'),
        ],
        'tareas': [
            {'titulo': 'Buscar información', 'pasos': [
                'Al ingresar se abre la pantalla de consulta de tu delegación activa.',
                'Escribe en el buscador un nombre, correo, ítem o período y presiona Buscar.',
                'Revisa el avance consolidado y el detalle; usa "Imprimir / PDF" del navegador si necesitas respaldo.',
            ]},
        ],
        'reglas': [
            'Este perfil es de solo lectura: no ve botones para crear, editar ni eliminar.',
            'Solo ve la información de las delegaciones autorizadas para su cuenta.',
        ],
        'faq': [
            ('¿Puedo corregir un dato que veo mal?', 'No. Informa al Delegado o al Administrador para que lo corrijan; la corrección queda en la bitácora.'),
        ],
    },
}

# Nombres alternativos que llegan por URL (/manual/<rol>/) o por cargo.
ALIAS = {
    'admin': 'administrador',
    'verificador': 'supervisor',
    'vistaf': 'consulta',
    'usuario-vista-consulta': 'consulta',
    'encargado-social': 'funcionario',
}
