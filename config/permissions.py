from dataclasses import dataclass
from django.db.models import Q
from AdminApp.models import Rol


@dataclass(frozen=True)
class PermissionDefinition:
    module: str
    codename: str
    label: str
    view_name: str
    cargos: tuple[str, ...]
    route_kwargs: tuple[tuple[str, object], ...] = ()
    show_in_menu: bool = True


PERMISSION_CATALOG = (
    # =========================================================================
    # 1. MÓDULO: ADMINISTRACIÓN (AdminApp)
    # =========================================================================

    # --- Panel, Usuarios y Parámetros ---
    PermissionDefinition('Administración', 'access_admin_dashboard', 'Consultar panel de inicio de Administración', 'administracion:dashboard', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'access_admin_users', 'Administrar usuarios', 'administracion:home', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'access_admin_parameters', 'Administrar parámetros del sistema', 'administracion:parametros', ('admin', 'administrador')),

    # --- Gestión de Delegaciones ---
    PermissionDefinition('Administración', 'access_admin_delegations', 'Administrar delegaciones', 'administracion:delegaciones', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'search_admin_delegations_ajax', 'Buscar delegaciones', 'administracion:buscar_delegaciones_ajax', ('admin', 'administrador'), (), False),
    PermissionDefinition('Administración', 'view_admin_delegations_detail', 'Consultar detalle de delegación', 'administracion:detalle_delegacion_json', ('admin', 'administrador'), (('delegacion_id', 1),), False),
    PermissionDefinition('Administración', 'edit_admin_delegations_ajax', 'Editar delegación', 'administracion:editar_delegacion_ajax', ('admin', 'administrador'), (('delegacion_id', 1),), False),
    PermissionDefinition('Administración', 'delete_admin_delegations', 'Activar o desactivar delegación', 'administracion:cambiar_estado_delegacion_ajax', ('admin', 'administrador'), (('delegacion_id', 1),), False),

    # --- Gestión de Territorios ---
    PermissionDefinition('Administración', 'access_admin_territories', 'Administrar territorios', 'administracion:territorios', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'search_admin_territories_ajax', 'Buscar territorios por AJAX', 'administracion:buscar_territorios_ajax', ('admin', 'administrador'), (), False),
    PermissionDefinition('Administración', 'view_admin_territories_detail', 'Consultar detalle JSON de territorio', 'administracion:detalle_territorio_json', ('admin', 'administrador'), (('territorio_id', 1),), False),
    PermissionDefinition('Administración', 'edit_admin_territories_ajax', 'Editar territorio por AJAX', 'administracion:editar_territorio_ajax', ('admin', 'administrador'), (('territorio_id', 1),), False),
    PermissionDefinition('Administración', 'delete_admin_territories', 'Eliminar territorio', 'administracion:eliminar_territorio', ('admin', 'administrador'), (('territorio_id', 1),), False),

    # --- Gestión de Cargos y Funciones ---
    PermissionDefinition('Administración', 'access_admin_positions', 'Administrar cargos', 'administracion:cargos', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'search_admin_positions_ajax', 'Buscar cargos por AJAX', 'administracion:buscar_cargos_ajax', ('admin', 'administrador'), (), False),
    PermissionDefinition('Administración', 'view_admin_positions_detail', 'Consultar detalle JSON de cargo', 'administracion:detalle_cargo_json', ('admin', 'administrador'), (('cargo_id', 1),), False),
    PermissionDefinition('Administración', 'edit_admin_positions_ajax', 'Editar cargo por AJAX', 'administracion:editar_cargo_ajax', ('admin', 'administrador'), (('cargo_id', 1),), False),
    PermissionDefinition('Administración', 'toggle_admin_positions_status', 'Activar o desactivar cargos', 'administracion:cambiar_estado_cargo_ajax', ('admin', 'administrador'), (('cargo_id', 1),), False),
    PermissionDefinition('Administración', 'access_admin_functions', 'Administrar funciones', 'administracion:funciones', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'access_admin_position_functions', 'Administrar cargos por función', 'administracion:cargos-funciones', ('admin', 'administrador')),

    # --- Gestión de Roles y Permisos ---
    PermissionDefinition('Administración', 'access_admin_roles', 'Administrar roles y permisos', 'administracion:roles', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'search_admin_roles_ajax', 'Buscar roles por AJAX', 'administracion:buscar_roles_ajax', ('admin', 'administrador'), (), False),
    PermissionDefinition('Administración', 'view_admin_roles_detail', 'Consultar detalle JSON de rol', 'administracion:detalle_rol_json', ('admin', 'administrador'), (('rol_id', 1),), False),
    PermissionDefinition('Administración', 'edit_admin_roles_ajax', 'Editar rol por AJAX', 'administracion:editar_rol_ajax', ('admin', 'administrador'), (('rol_id', 1),), False),
    PermissionDefinition('Administración', 'toggle_admin_roles_status', 'Activar o desactivar roles', 'administracion:cambiar_estado_rol_ajax', ('admin', 'administrador'), (('rol_id', 1),), False),

    # --- Catálogos de Atención ---
    PermissionDefinition('Administración', 'access_admin_attention_types', 'Administrar tipos de atención', 'administracion:tipos-atencion', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'access_admin_subattentions', 'Administrar subatenciones', 'administracion:subatenciones', ('admin', 'administrador')),

    # --- Metas, Informes y Autorizaciones ---
    PermissionDefinition('Administración', 'access_admin_goals', 'Administrar metas', 'administracion:metas', ('coordinador', 'admin', 'administrador')),
    PermissionDefinition('Administración', 'manage_admin_goal_adjustments', 'Ajustar metas de desempeño', 'administracion:ajustes-metas', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'access_admin_generated_reports', 'Consultar informes generados', 'administracion:informes-generados', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'access_admin_delegation_summary', 'Consultar resumen de delegaciones', 'administracion:resumen-delegacion', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'review_closed_period_authorizations', 'Resolver solicitudes de autorización de períodos cerrados', 'administracion:solicitudes-autorizacion', ('admin', 'administrador')),

    # --- Auditoría e Historial ---
    PermissionDefinition('Administración', 'access_admin_history', 'Consultar historial', 'administracion:historial', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'access_admin_password_audit', 'Consultar auditoría de recuperación', 'administracion:auditoria-recuperacion', ('admin', 'administrador')),

    # --- Beneficiados / Solicitantes (AdminApp) ---
    PermissionDefinition('Administración', 'access_admin_beneficiados', 'Consultar beneficiados', 'administracion:beneficiados', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'create_admin_beneficiados', 'Crear beneficiados por AJAX', 'administracion:crear_beneficiado_ajax', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'view_admin_beneficiados_detail', 'Consultar detalle de beneficiado', 'administracion:detalle_beneficiado_json', ('admin', 'administrador'), (('beneficiado_id', 1),), False),
    PermissionDefinition('Administración', 'edit_admin_beneficiados', 'Editar beneficiados por AJAX', 'administracion:editar_beneficiado_ajax', ('admin', 'administrador'), (('beneficiado_id', 1),), False),
    PermissionDefinition('Administración', 'delete_admin_beneficiados', 'Eliminar beneficiados', 'administracion:eliminar_beneficiado', ('admin', 'administrador'), (('beneficiado_id', 1),), False),

    # --- Vecinos y Juntas de Vecinos (AdminApp) ---
    PermissionDefinition('Administración', 'access_admin_neighbors', 'Administrar vecinos', 'administracion:vecinos', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'create_admin_neighbors', 'Crear vecinos', 'administracion:vecino-nuevo', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'edit_admin_neighbors', 'Modificar vecinos', 'administracion:vecino-editar', ('admin', 'administrador'), (('vecino_id', 1),), False),
    PermissionDefinition('Administración', 'delete_admin_neighbors', 'Eliminar vecinos', 'administracion:vecino-eliminar', ('admin', 'administrador'), (('vecino_id', 1),), False),
    PermissionDefinition('Administración', 'access_admin_neighborhood_associations', 'Administrar juntas de vecinos', 'administracion:juntas', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'create_admin_juntas', 'Crear juntas de vecinos', 'administracion:junta-nueva', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'edit_admin_juntas', 'Modificar juntas de vecinos', 'administracion:junta-editar', ('admin', 'administrador'), (('junta_id', 1),), False),
    PermissionDefinition('Administración', 'delete_admin_juntas', 'Eliminar juntas de vecinos', 'administracion:junta-eliminar', ('admin', 'administrador'), (('junta_id', 1),), False),
    PermissionDefinition('Administración', 'create_juntas', 'Crear juntas de vecinos', 'funcionario:junta_form', ('admin', 'administrador'), (), False),

    # --- Registros, Atenciones Sociales y Compromisos (AdminApp) ---
    PermissionDefinition('Administración', 'access_admin_records', 'Consultar registros por delegación', 'administracion:registros', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'create_admin_records', 'Crear registros administrativos', 'administracion:registro-nuevo', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'edit_admin_records', 'Modificar registros administrativos', 'administracion:registro-editar', ('admin', 'administrador'), (('record_id', 1),), False),
    PermissionDefinition('Administración', 'access_admin_social_attentions', 'Consultar atenciones sociales por delegación', 'administracion:atenciones-sociales', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'create_admin_social_attentions', 'Crear atenciones sociales administrativas', 'administracion:atencion-social-nueva', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'edit_admin_social_attentions', 'Modificar atenciones sociales administrativas', 'administracion:atencion-social-editar', ('admin', 'administrador'), (('record_id', 1),), False),
    PermissionDefinition('Administración', 'access_admin_commitments', 'Consultar compromisos por delegación', 'administracion:compromisos', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'create_admin_commitments', 'Crear compromisos administrativos', 'administracion:compromiso-nuevo', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'edit_admin_commitments', 'Modificar compromisos administrativos', 'administracion:compromiso-editar', ('admin', 'administrador'), (('record_id', 1),), False),

    # --- Ausencias, Felicitaciones, Reclamos e Hitos (AdminApp) ---
    PermissionDefinition('Administración', 'access_admin_absences', 'Consultar ausencias', 'administracion:ausencias', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'create_admin_absences', 'Crear ausencias', 'administracion:ausencia-nueva', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'edit_admin_absences', 'Modificar ausencias', 'administracion:ausencia-editar', ('admin', 'administrador'), (('ausencia_id', 1),), False),
    PermissionDefinition('Administración', 'delete_admin_absences', 'Eliminar ausencias', 'administracion:ausencia-eliminar', ('admin', 'administrador'), (('ausencia_id', 1),), False),
    PermissionDefinition('Administración', 'access_admin_congratulations', 'Consultar felicitaciones', 'administracion:felicitaciones', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'create_admin_congratulations', 'Crear felicitaciones', 'administracion:felicitacion-nueva', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'edit_admin_congratulations', 'Modificar felicitaciones', 'administracion:felicitacion-editar', ('admin', 'administrador'), (('record_id', 1),), False),
    PermissionDefinition('Administración', 'delete_admin_congratulations', 'Eliminar felicitaciones', 'administracion:felicitacion-eliminar', ('admin', 'administrador'), (('record_id', 1),), False),
    PermissionDefinition('Administración', 'access_admin_complaints', 'Consultar reclamos', 'administracion:reclamos', ('admin', 'administrador')),
    PermissionDefinition('Administración', 'create_admin_complaints', 'Crear reclamos', 'administracion:reclamo-nuevo', ('admin', 'administrador'), show_in_menu=False),
    PermissionDefinition('Administración', 'edit_admin_complaints', 'Modificar reclamos', 'administracion:reclamo-editar', ('admin', 'administrador'), (('record_id', 1),), False),
    PermissionDefinition('Administración', 'delete_admin_complaints', 'Eliminar reclamos', 'administracion:reclamo-eliminar', ('admin', 'administrador'), (('record_id', 1),), False),
    PermissionDefinition('Administración', 'access_admin_milestones', 'Consultar hitos', 'administracion:hitos', ('admin', 'administrador', 'delegado')),
    PermissionDefinition('Administración', 'create_admin_milestones', 'Crear hitos', 'administracion:hito-nuevo', ('admin', 'administrador', 'delegado'), show_in_menu=False),
    PermissionDefinition('Administración', 'edit_admin_milestones', 'Modificar hitos', 'administracion:hito-editar', ('admin', 'administrador', 'delegado'), (('record_id', 1),), False),
    PermissionDefinition('Administración', 'delete_admin_milestones', 'Eliminar hitos', 'administracion:hito-eliminar', ('admin', 'administrador', 'delegado'), (('record_id', 1),), False),

    # =========================================================================
    # 2. MÓDULO: METAS Y SEGUIMIENTO (Ítems)
    # =========================================================================
    PermissionDefinition(view_name='administracion:items', codename='access_admin_items', label='Administrar y crear ítems', module='Metas y seguimiento', cargos=('coordinador', 'admin', 'administrador')),
    PermissionDefinition(view_name='administracion:buscar_items_ajax', codename='search_admin_items_ajax', label='Buscar ítems vía AJAX', module='Metas y seguimiento', cargos=('coordinador', 'admin', 'administrador')),
    PermissionDefinition(view_name='administracion:detalle_item_json', codename='view_admin_items_detail', label='Ver detalle JSON de ítems', module='Metas y seguimiento', cargos=('coordinador', 'admin', 'administrador'), route_kwargs=(('item_id', 1),), show_in_menu=False),
    PermissionDefinition(view_name='administracion:editar_item_ajax', codename='edit_admin_items_ajax', label='Editar ítems vía AJAX', module='Metas y seguimiento', cargos=('coordinador', 'admin', 'administrador'), route_kwargs=(('item_id', 1),), show_in_menu=False),
    PermissionDefinition(view_name='administracion:cambiar_estado_item_ajax', codename='toggle_admin_items_status', label='Activar o desactivar ítems', module='Metas y seguimiento', cargos=('coordinador', 'admin', 'administrador'), route_kwargs=(('item_id', 1),), show_in_menu=False),

    # =========================================================================
    # 3. MÓDULO: COORDINADOR (CoordinadorApp)
    # =========================================================================
    PermissionDefinition('Coordinador', 'manage_periods', 'Administrar períodos e indicadores', 'coordinador:home', ('coordinador', 'admin', 'administrador')),
    PermissionDefinition('Coordinador', 'manage_coordinator_periods', 'Administrar períodos del Coordinador', 'coordinador:periodos', ('coordinador', 'admin', 'administrador')),
    PermissionDefinition('Coordinador', 'manage_coordinator_goals', 'Administrar metas desde Coordinación', 'coordinador:metas', ('coordinador', 'admin', 'administrador')),
    PermissionDefinition('Coordinador', 'manage_coordinator_position_functions', 'Asignar funciones a cargos desde Coordinación', 'coordinador:cargos_funciones', ('coordinador', 'admin', 'administrador')),
    PermissionDefinition('Coordinador', 'view_coordinator_weights', 'Consultar ponderaciones por cargo o funcionario', 'coordinador:ponderaciones', ('coordinador', 'admin', 'administrador')),
    PermissionDefinition('Coordinador', 'view_coordinator_reports', 'Consultar informes consolidados', 'coordinador:informes', ('coordinador', 'admin', 'administrador')),
    PermissionDefinition('Coordinador', 'view_coordinator_trends', 'Consultar tendencias históricas de cumplimiento', 'coordinador:tendencias', ('coordinador', 'admin', 'administrador')),
    PermissionDefinition('Coordinador', 'view_coordinator_personal', 'Consultar desempeño personal de Coordinación', 'coordinador:personal', ('coordinador', 'admin', 'administrador')),
    PermissionDefinition('Coordinador', 'request_closed_period_authorization', 'Solicitar autorización para modificar períodos cerrados', 'coordinador:solicitudes_autorizacion', ('coordinador', 'admin', 'administrador')),

    # =========================================================================
    # 4. MÓDULO: FUNCIONARIO (FuncionarioApp)
    # =========================================================================

    # --- Registro de Actividades y Cumplimiento ---
    PermissionDefinition('Funcionario', 'access_employee_dashboard', 'Consultar registro de actividades', 'funcionario:home', ('funcionario',)),
    PermissionDefinition('Funcionario', 'manage_employee_activities', 'Gestionar actividades', 'funcionario:gestion_actividades', ('funcionario',)),
    PermissionDefinition('Funcionario', 'view_employee_record_detail', 'Consultar detalle de actividad', 'funcionario:detalle_registro_json', ('funcionario',), (('registro_id', 1),), False),
    PermissionDefinition('Funcionario', 'edit_employee_record_ajax', 'Editar actividad', 'funcionario:editar_registro_ajax', ('funcionario',), (('registro_id', 1),), False),
    PermissionDefinition('Funcionario', 'manage_employee_compliance', 'Consultar cumplimiento', 'funcionario:cumplimiento', ('funcionario',)),

    # --- Vecinos ---
    PermissionDefinition('Funcionario', 'access_funcionario_vecinos', 'Consultar vecinos', 'funcionario:vecinos', ('funcionario',)),
    PermissionDefinition('Funcionario', 'manage_vecinos', 'Gestionar vecinos', 'funcionario:vecino_form', ('funcionario',), (), False),
    PermissionDefinition('Funcionario', 'edit_vecinos', 'Modificar vecinos', 'funcionario:editar_vecino', ('funcionario',), (('vecino_id', 1),), False),
    PermissionDefinition('Funcionario', 'view_vecino_detail', 'Consultar detalle de vecino', 'funcionario:detalle_vecino_json', ('funcionario',), (('vecino_id', 1),), False),
    PermissionDefinition('Funcionario', 'edit_vecino_ajax', 'Editar vecino', 'funcionario:editar_vecino_ajax', ('funcionario',), (('vecino_id', 1),), False),
    PermissionDefinition('Funcionario', 'deactivate_vecinos', 'Desactivar vecinos', 'funcionario:vecino_desactivar', ('funcionario',), (('vecino_id', 1),), False),
    PermissionDefinition('Funcionario', 'delete_vecinos', 'Eliminar vecinos', 'funcionario:vecino_eliminar', ('funcionario',), (('vecino_id', 1),), False),
    PermissionDefinition('Funcionario', 'view_vecino_juntas_by_delegation', 'Consultar juntas por delegación para vecinos', 'funcionario:juntas_por_delegacion_vecino', ('funcionario',), (('delegacion_id', 1),), False),
    PermissionDefinition('Funcionario', 'view_vecino_cargos_by_junta', 'Consultar cargos JV por junta para vecinos', 'funcionario:cargos_por_junta_vecino', ('funcionario',), (('junta_id', 1),), False),
    PermissionDefinition('Funcionario', 'view_vecino_territorios_by_delegation', 'Consultar territorios por delegación para vecinos', 'funcionario:territorios_por_delegacion_vecino', ('funcionario',), (('delegacion_id', 1),), False),

    # --- Juntas de Vecinos ---
    PermissionDefinition('Funcionario', 'access_funcionario_juntas', 'Consultar juntas de vecinos', 'funcionario:juntas', ('funcionario',)),
    PermissionDefinition('Funcionario', 'edit_juntas', 'Modificar juntas de vecinos', 'funcionario:editar_junta', ('funcionario',), (('junta_id', 1),), False),
    PermissionDefinition('Funcionario', 'view_junta_detail', 'Consultar detalle de junta', 'funcionario:detalle_junta_json', ('funcionario',), (('junta_id', 1),), False),
    PermissionDefinition('Funcionario', 'edit_junta_ajax', 'Editar junta', 'funcionario:editar_junta_ajax', ('funcionario',), (('junta_id', 1),), False),
    PermissionDefinition('Funcionario', 'deactivate_juntas', 'Desactivar juntas de vecinos', 'funcionario:junta_desactivar', ('funcionario',), (('junta_id', 1),), False),
    PermissionDefinition('Funcionario', 'delete_juntas', 'Eliminar juntas de vecinos sin relaciones', 'funcionario:junta_eliminar', ('funcionario',), (('junta_id', 1),), False),

    # --- Atenciones Sociales y Casos Sociales ---
    PermissionDefinition('Funcionario', 'manage_social_care', 'Administrar atención social', 'funcionario:atencion_social', ('funcionario',)),
    PermissionDefinition('Funcionario', 'view_social_attention_detail', 'Consultar detalle de atención social', 'funcionario:detalle_atencion_json', ('funcionario',), (('atencion_id', 1),), False),
    PermissionDefinition('Funcionario', 'edit_social_attention_ajax', 'Editar atención social', 'funcionario:editar_atencion_ajax', ('funcionario',), (('atencion_id', 1),), False),
    PermissionDefinition('Funcionario', 'autocomplete_social_applicants', 'Autocompletar solicitantes sociales', 'funcionario:buscar_solicitantes', ('funcionario',), show_in_menu=False),
    PermissionDefinition('Funcionario', 'search_social_applicants', 'Buscar solicitantes', 'funcionario:buscar_solicitantes_vista', ('funcionario',)),
    PermissionDefinition('Funcionario', 'view_social_subattentions', 'Consultar subatenciones por tipo', 'funcionario:subatenciones_tipo', ('funcionario',), (('tipo_id', 1),), False),
    PermissionDefinition('Funcionario', 'access_social_cases', 'Gestionar casos y gestiones sociales', 'funcionario:casos_sociales', ('funcionario',)),
    PermissionDefinition('Funcionario', 'create_social_management_ajax', 'Crear gestión social', 'funcionario:crear_gestion_social_ajax', ('funcionario',), (), False),
    PermissionDefinition('Funcionario', 'view_social_management_detail', 'Consultar detalle de gestión social', 'funcionario:detalle_gestion_social_json', ('funcionario',), (('gestion_id', 1),), False),
    PermissionDefinition('Funcionario', 'edit_social_management_ajax', 'Editar gestión social', 'funcionario:editar_gestion_social_ajax', ('funcionario',), (('gestion_id', 1),), False),

    # --- Agenda Colectiva y Compromisos ---
    PermissionDefinition('Funcionario', 'manage_collective_agenda', 'Administrar agenda colectiva', 'funcionario:agenda_colectiva', ('funcionario',)),
    PermissionDefinition('Funcionario', 'search_collective_agenda', 'Buscar en agenda colectiva', 'funcionario:agenda_busqueda_json', ('funcionario',), (), False),
    PermissionDefinition('Funcionario', 'search_collective_commitments_ajax', 'Buscar compromisos de la agenda colectiva', 'funcionario:buscar_compromisos_ajax', ('funcionario',), (), False),
    PermissionDefinition('Funcionario', 'view_collective_commitment_detail', 'Consultar detalle de compromiso colectivo', 'funcionario:detalle_compromiso_json', ('funcionario',), (('compromiso_id', 1),), False),
    PermissionDefinition('Funcionario', 'edit_collective_commitment_ajax', 'Editar compromiso colectivo', 'funcionario:editar_compromiso_ajax', ('funcionario',), (('compromiso_id', 1),), False),
    PermissionDefinition('Funcionario', 'upload_commitment_evidence', 'Cargar evidencia de compromisos como Funcionario', 'funcionario:compromiso_evidencia', ('funcionario',), (('compromiso_id', 1),), False),

    # --- Tubo de Cartas (Funcionario y Delegado) ---
    PermissionDefinition('Funcionario', 'manage_letter_tube', 'Tubo de cartas y correspondencia', 'funcionario:tubo_cartas', ('funcionario', 'delegado')),
    PermissionDefinition('Funcionario', 'view_letter_detail', 'Consultar detalle de carta', 'funcionario:detalle_carta_json', ('funcionario', 'delegado'), (('carta_id', 1),), False),
    PermissionDefinition('Funcionario', 'edit_letter_ajax', 'Editar carta', 'funcionario:editar_carta_ajax', ('funcionario', 'delegado'), (('carta_id', 1),), False),

    # =========================================================================
    # 5. OTROS ROLES OPERATIVOS (Supervisor, Delegado, Consulta)
    # =========================================================================
    PermissionDefinition('Supervisor / Verificador', 'review_evidence', 'Revisar y validar evidencias', 'supervisor:home', ('supervisor', 'verificador')),
    PermissionDefinition('Delegado', 'manage_commitments', 'Administrar compromisos', 'delegado:home', ('delegado',)),
    PermissionDefinition('Delegado', 'manage_delegation_absences', 'Registrar ausencias justificadas', 'delegado:ausencias', ('delegado',)),
    PermissionDefinition('Delegado', 'manage_delegation_congratulations', 'Registrar y validar felicitaciones vecinales', 'delegado:felicitaciones', ('delegado',)),
    PermissionDefinition('Delegado', 'view_delegation_summary', 'Consultar resumen de delegación', 'delegado:resumen', ('delegado',)),
    PermissionDefinition('Consulta', 'view_public_reports', 'Consultar información', 'vistaf:home', ('vistaf', 'consulta', 'usuario de consulta')),
)


PERMISSION_DESCRIPTIONS = {
    # =========================================================================
    # 1. ADMINISTRACIÓN
    # =========================================================================

    # --- Panel, Usuarios y Parámetros ---
    'access_admin_dashboard': 'Consultar métricas generales y accesos rápidos de Administración.',
    'access_admin_users': 'Crear, editar y consultar cuentas de usuario.',
    'access_admin_parameters': 'Consultar y modificar parámetros generales del sistema.',

    # --- Delegaciones ---
    'access_admin_delegations': 'Crear, editar y administrar delegaciones.',
    'search_admin_delegations_ajax': 'Buscar delegaciones mediante AJAX.',
    'view_admin_delegations_detail': 'Consultar el detalle JSON de una delegación para edición.',
    'edit_admin_delegations_ajax': 'Modificar datos de una delegación mediante AJAX.',
    'delete_admin_delegations': 'Eliminar o desactivar delegaciones desde la administración.',

    # --- Territorios ---
    'access_admin_territories': 'Crear, editar y administrar territorios por delegación.',
    'search_admin_territories_ajax': 'Buscar territorios mediante AJAX.',
    'view_admin_territories_detail': 'Consultar el detalle JSON de un territorio para edición.',
    'edit_admin_territories_ajax': 'Modificar datos de un territorio mediante AJAX.',
    'delete_admin_territories': 'Eliminar territorios sin vecinos, juntas o compromisos asociados.',

    # --- Cargos y Funciones ---
    'access_admin_positions': 'Crear, editar y administrar cargos.',
    'search_admin_positions_ajax': 'Buscar cargos mediante AJAX en tiempo real.',
    'view_admin_positions_detail': 'Consultar el detalle JSON de un cargo, sus funciones e ítems vigentes.',
    'edit_admin_positions_ajax': 'Modificar un cargo y sus vigencias mediante AJAX.',
    'toggle_admin_positions_status': 'Activar o desactivar cargos mediante eliminado lógico.',
    'access_admin_functions': 'Crear, editar y administrar funciones.',
    'access_admin_position_functions': 'Asociar cargos con funciones.',

    # --- Roles y Permisos ---
    'access_admin_roles': 'Crear roles y administrar sus permisos.',
    'search_admin_roles_ajax': 'Buscar roles mediante AJAX en tiempo real.',
    'view_admin_roles_detail': 'Consultar el detalle JSON de un rol y sus permisos asignados.',
    'edit_admin_roles_ajax': 'Modificar un rol y sus permisos mediante AJAX.',
    'toggle_admin_roles_status': 'Activar o desactivar roles mediante eliminado lógico.',

    # --- Catálogos de Atención ---
    'access_admin_attention_types': 'Administrar tipos de atención.',
    'access_admin_subattentions': 'Administrar subatenciones.',

    # --- Metas, Informes y Autorizaciones ---
    'access_admin_goals': 'Crear y administrar metas.',
    'manage_admin_goal_adjustments': 'Modificar metas existentes; los períodos cerrados requieren autorización vigente.',
    'access_admin_generated_reports': 'Generar y consultar informes consolidados de todas las delegaciones.',
    'access_admin_delegation_summary': 'Consultar el resumen de cumplimiento de una o todas las delegaciones.',
    'review_closed_period_authorizations': 'Aprobar o rechazar solicitudes de cambios en períodos cerrados.',

    # --- Auditoría e Historial ---
    'access_admin_history': 'Consultar el historial de auditoría.',
    'access_admin_password_audit': 'Consultar la auditoría de recuperación de contraseñas.',

    # --- Beneficiados / Solicitantes ---
    'access_admin_beneficiados': 'Consultar beneficiados y solicitantes.',
    'create_admin_beneficiados': 'Crear beneficiados desde la administración.',
    'view_admin_beneficiados_detail': 'Consultar el detalle JSON de un beneficiado.',
    'edit_admin_beneficiados': 'Modificar beneficiados desde la administración.',
    'delete_admin_beneficiados': 'Eliminar beneficiados desde la administración.',

    # --- Vecinos y Juntas de Vecinos ---
    'access_admin_neighbors': 'Consultar y administrar vecinos por delegación.',
    'create_admin_neighbors': 'Crear vecinos desde la administración.',
    'edit_admin_neighbors': 'Modificar vecinos desde la administración.',
    'delete_admin_neighbors': 'Eliminar vecinos desde la administración.',
    'access_admin_neighborhood_associations': 'Consultar y administrar juntas de vecinos por delegación.',
    'create_admin_juntas': 'Crear juntas de vecinos desde la administración.',
    'edit_admin_juntas': 'Modificar juntas de vecinos desde la administración.',
    'delete_admin_juntas': 'Eliminar juntas de vecinos desde la administración.',
    'create_juntas': 'Crear juntas de vecinos.',

    # --- Registros, Atenciones Sociales y Compromisos ---
    'access_admin_records': 'Consultar registros de actividades por delegación.',
    'create_admin_records': 'Crear registros asociados a funcionarios y períodos abiertos.',
    'edit_admin_records': 'Modificar registros dentro de delegaciones autorizadas y períodos abiertos.',
    'access_admin_social_attentions': 'Consultar atenciones sociales por delegación.',
    'create_admin_social_attentions': 'Crear atenciones sociales asociadas a funcionarios.',
    'edit_admin_social_attentions': 'Modificar atenciones sociales dentro de delegaciones autorizadas.',
    'access_admin_commitments': 'Consultar compromisos por delegación.',
    'create_admin_commitments': 'Crear compromisos para una delegación y período abierto.',
    'edit_admin_commitments': 'Modificar compromisos dentro de delegaciones autorizadas y períodos abiertos.',

    # --- Ausencias, Felicitaciones, Reclamos e Hitos ---
    'access_admin_absences': 'Consultar ausencias por delegación.',
    'create_admin_absences': 'Crear ausencias asociadas a un desempeño.',
    'edit_admin_absences': 'Modificar ausencias dentro del alcance autorizado.',
    'delete_admin_absences': 'Eliminar ausencias cuando no existan referencias protegidas.',
    'access_admin_congratulations': 'Consultar felicitaciones por delegación.',
    'create_admin_congratulations': 'Crear felicitaciones asociadas a un desempeño.',
    'edit_admin_congratulations': 'Modificar felicitaciones dentro del alcance autorizado.',
    'delete_admin_congratulations': 'Eliminar felicitaciones protegidas por referencias.',
    'access_admin_complaints': 'Consultar reclamos por delegación.',
    'create_admin_complaints': 'Crear reclamos asociados a un desempeño.',
    'edit_admin_complaints': 'Modificar reclamos dentro del alcance autorizado.',
    'delete_admin_complaints': 'Eliminar reclamos protegidos por referencias.',
    'access_admin_milestones': 'Consultar hitos por delegación.',
    'create_admin_milestones': 'Crear hitos territoriales.',
    'edit_admin_milestones': 'Modificar hitos dentro del alcance autorizado.',
    'delete_admin_milestones': 'Eliminar hitos protegidos por referencias.',

    # =========================================================================
    # 2. METAS Y SEGUIMIENTO (Ítems)
    # =========================================================================
    'access_admin_items': 'Permite acceder al mantenedor de ítems, listar y registrar nuevos ítems.',
    'view_admin_items_detail': 'Permite consultar el detalle de un ítem para su edición.',
    'edit_admin_items_ajax': 'Permite modificar el nombre, descripción y estado de los ítems.',
    'toggle_admin_items_status': 'Permite activar o desactivar ítems mediante eliminado lógico.',

    # =========================================================================
    # 3. COORDINADOR
    # =========================================================================
    'manage_periods': 'Administrar períodos e indicadores.',
    'manage_coordinator_periods': 'Crear, editar, cerrar y reabrir períodos desde Coordinación.',
    'manage_coordinator_goals': 'Crear, modificar y eliminar metas desde Coordinación.',
    'manage_coordinator_position_functions': 'Asignar funciones a cargos desde Coordinación.',
    'view_coordinator_weights': 'Consultar ponderaciones por cargo o funcionario.',
    'view_coordinator_reports': 'Consultar informes consolidados por período, delegación, cargo y funcionario.',
    'view_coordinator_trends': 'Consultar la evolución histórica del cumplimiento por período, con filtros por delegación, cargo y funcionario.',
    'request_closed_period_authorization': 'Solicitar cambios acotados de metas en períodos cerrados.',

    # =========================================================================
    # 4. FUNCIONARIO
    # =========================================================================
    'access_employee_dashboard': 'Consultar el registro de actividades propio.',
    'manage_employee_activities': 'Crear, editar y eliminar actividades propias.',
    'view_employee_record_detail': 'Consultar el detalle JSON de una actividad para edición.',
    'edit_employee_record_ajax': 'Modificar datos de una actividad mediante AJAX.',
    'manage_employee_compliance': 'Consultar el cumplimiento de actividades.',
    'access_funcionario_vecinos': 'Consultar vecinos de la delegación.',
    'manage_vecinos': 'Crear, editar, desactivar y eliminar vecinos.',
    'edit_vecinos': 'Modificar datos de vecinos.',
    'view_vecino_detail': 'Consultar detalle JSON de un vecino.',
    'edit_vecino_ajax': 'Modificar vecino por AJAX.',
    'deactivate_vecinos': 'Desactivar vecinos sin eliminar sus datos.',
    'delete_vecinos': 'Eliminar vecinos sin registros asociados.',
    'access_funcionario_juntas': 'Consultar juntas de vecinos de la delegación.',
    'edit_juntas': 'Modificar los datos de juntas de vecinos.',
    'view_junta_detail': 'Consultar detalle JSON de una junta de vecinos.',
    'edit_junta_ajax': 'Modificar junta de vecinos por AJAX.',
    'deactivate_juntas': 'Desactivar juntas de vecinos sin eliminar sus relaciones.',
    'delete_juntas': 'Eliminar juntas de vecinos que no tengan vecinos relacionados.',
    'manage_social_care': 'Administrar registros de atención social.',
    'view_social_attention_detail': 'Consultar el detalle JSON de una atención social para edición.',
    'edit_social_attention_ajax': 'Modificar datos de una atención social mediante AJAX.',
    'search_social_applicants': 'Buscar solicitantes de atención social.',
    'view_social_subattentions': 'Consultar subatenciones por tipo.',
    'access_social_cases': 'Consultar y administrar la gestión de casos y gestiones sociales.',
    'create_social_management_ajax': 'Crear una nueva gestión social mediante modal emergente AJAX.',
    'view_social_management_detail': 'Consultar el detalle JSON de una gestión social para edición.',
    'edit_social_management_ajax': 'Modificar fecha u observaciones de una gestión social mediante AJAX.',
    'manage_collective_agenda': 'Administrar la agenda colectiva.',
    'search_collective_agenda': 'Buscar registros de la agenda colectiva.',
    'search_collective_commitments_ajax': 'Buscar compromisos de la agenda colectiva mediante AJAX.',
    'view_collective_commitment_detail': 'Consultar el detalle JSON de un compromiso colectivo.',
    'edit_collective_commitment_ajax': 'Editar un compromiso colectivo mediante AJAX.',
    'upload_commitment_evidence': 'Cargar evidencia para compromisos propios.',

    # =========================================================================
    # 5. OTROS ROLES OPERATIVOS
    # =========================================================================
    'review_evidence': 'Revisar y validar evidencias de actividades.',
    'manage_commitments': 'Administrar compromisos de la delegación.',
    'manage_delegation_absences': 'Registrar y consultar ausencias justificadas de la propia delegación.',
    'view_delegation_summary': 'Consultar el resumen de la delegación.',
    'view_public_reports': 'Consultar los paneles de información disponibles.',
}

PERMISSION_BY_CODENAME = {definition.codename: definition for definition in PERMISSION_CATALOG}
PERMISSION_BY_VIEW = {definition.view_name: definition for definition in PERMISSION_CATALOG}


def permission_name(codename):
    return f'AdminApp.{codename}'


def _normalize_role_or_cargo_name(name):
    return (name or '').strip().casefold()


def cargo_key_for_access(name):
    normalized = _normalize_role_or_cargo_name(name)
    if normalized in {
        'admin',
        'administrador',
        'administrador del sistema',
    } or normalized.startswith(('administrador ', 'admin ')):
        return 'admin'

    if (
        normalized in {'encargado social', 'encargado área social', 'encargado area social'}
        or normalized.startswith(
            ('encargado social', 'encargada social', 'encargado área social', 'encargado area social', 'funcionario ')
        )
    ):
        return 'funcionario'

    if normalized == 'funcionario':
        return 'funcionario'
    if normalized == 'coordinador' or normalized.startswith('coordinador '):
        return 'coordinador'
    if normalized == 'delegado' or normalized.startswith('delegado '):
        return 'delegado'
    if normalized in {'supervisor', 'verificador'}:
        return 'supervisor'
    if normalized in {'vistaf', 'consulta', 'usuario de consulta', 'vista funcional', 'usuario vista funcional'}:
        return 'vistaf'
    return None


def ids_cargos_funcionario():
    """IDs de los cargos que operan como funcionario (incluye Encargado Área Social).

    Usa la misma regla que el control de acceso, para que los listados de
    funcionarios (resumen, inactividad, responsables) no omitan esos cargos.
    """
    from AdminApp.models import Cargo
    return [
        cargo.pk
        for cargo in Cargo.objects.only('pk', 'nombre')
        if cargo_key_for_access(cargo.nombre) == 'funcionario'
    ]


def q_usuarios_funcionario():
    """Filtro de usuarios cuyo cargo **o rol** vigente opera como funcionario.

    El Encargado Área Social puede tenerse como cargo o como rol; el control de
    acceso (has_cargo_access) acepta ambos, así que los listados también.
    Usar siempre con .distinct().
    """
    rol_ids = [
        rol.pk
        for rol in Rol.objects.only('pk', 'nombre')
        if cargo_key_for_access(rol.nombre) == 'funcionario'
    ]
    return (
        Q(usuariocargo__cargo_id__in=ids_cargos_funcionario(), usuariocargo__fecha_fin__isnull=True)
        | Q(usuariorol__rol_id__in=rol_ids, usuariorol__fecha_fin__isnull=True)
    )


def _is_matching_cargo(name, cargos):
    cargo_key = cargo_key_for_access(name)
    accepted = {
        cargo_key_for_access(cargo) or _normalize_role_or_cargo_name(cargo)
        for cargo in cargos
    }
    return cargo_key in accepted


def roles_activos(user):
    """Roles vigentes del usuario que están activos: un rol desactivado no da acceso (D-11)."""
    roles = getattr(user, 'roles', None)
    if roles is None and hasattr(user, 'usuariorol_set'):
        return [
            user_role.rol
            for user_role in user.usuariorol_set.filter(
                fecha_fin__isnull=True,
            ).select_related('rol')
            if (getattr(user_role.rol, 'estado', '') or '').strip().casefold() == 'activo'
        ]
    if hasattr(roles, 'filter'):
        return list(roles.filter(estado__iexact='activo'))
    if hasattr(roles, 'all'):
        roles = roles.all()
    return [
        role for role in (roles or ())
        if (getattr(role, 'estado', 'activo') or '').strip().casefold() == 'activo'
    ]


def has_cargo_access(user, cargos):
    if not user or not getattr(user, 'is_authenticated', False):
        return False

    cargo = getattr(user, 'cargo', None)
    cargo_name = getattr(cargo, 'nombre', '') if cargo else ''
    if cargo_name:
        if _is_matching_cargo(cargo_name, cargos):
            return True
        if cargo_key_for_access(cargo_name) == 'admin':
            return True

    role_names = (getattr(role, 'nombre', '') for role in roles_activos(user))

    for r_name in role_names:
        if _is_matching_cargo(r_name, cargos):
            return True
        if cargo_key_for_access(r_name) == 'admin':
            return True

    accepted = {
        cargo_key_for_access(cargo) or _normalize_role_or_cargo_name(cargo)
        for cargo in cargos
    }
    if getattr(user, 'is_superuser', False) and 'admin' in accepted:
        return True

    return False


def can_access_permission(user, codename, cargos=()):
    if not user or not getattr(user, 'is_authenticated', False):
        return False

    if has_cargo_access(user, cargos):
        return True

    if getattr(user, 'is_superuser', False):
        return True

    if user.has_perm(permission_name(codename)) or user.has_perm(codename):
        return True

    roles = getattr(user, 'roles', None)
    if roles is not None:
        for role in roles_activos(user):
            raw_perms = getattr(role, 'permisos', '') or ''
            role_perms = {p.strip() for p in raw_perms.split(',') if p.strip()}
            if codename in role_perms:
                return True

    return False
