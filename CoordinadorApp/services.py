#Importaciones de Django
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db.models import Count, Q, Sum
from django.utils import timezone
from AdminApp.audit import registrar_historial
#Importación de Modelos
from AdminApp.models import ParametroSistema
from CoordinadorApp.models import Desempeno, Periodo, SolicitudAutorizacionPeriodo
from FuncionarioApp.models import Registro, limite_diario_actividades
from SupervisorApp.models import Evidencia
from DelegadoApp.models import Ausencia, Licencia


ZERO = Decimal('0.00')
HUNDRED = Decimal('100')
DEFAULT_TOPE_CUMPLIMIENTO = Decimal('120')
DEFAULT_UMBRAL_ROJO = Decimal('60')
DEFAULT_UMBRAL_AMBAR = Decimal('80')
META_SCOPE = 'metas'


def periodo_vigente(queryset=None, hoy=None):
    """Retorna el período que contiene la fecha actual (HU-28).

    Si ningún período del queryset contiene la fecha, usa el último que ya
    comenzó y, como último recurso, el primero disponible. Así las vistas no
    abren por defecto un trimestre futuro sin datos.
    """
    periodos = Periodo.objects.all() if queryset is None else queryset
    hoy = hoy or timezone.localdate()
    return (
        periodos.filter(fecha_inicio__lte=hoy, fecha_fin__gte=hoy).order_by('-fecha_inicio', '-pk').first()
        or periodos.filter(fecha_inicio__lte=hoy).order_by('-fecha_inicio', '-pk').first()
        or periodos.order_by('fecha_inicio', 'pk').first()
    )

def max_dias_autorizacion():
    return int(ParametroSistema.obtener(ParametroSistema.Clave.MAX_DIAS_AUTORIZACION))

def _authorization_snapshot(request):
    return {
        'periodo': request.periodo_id,
        'vecino': request.vecino_id,
        'funcionarios': list(request.funcionarios.values_list('pk', flat=True)),
        'alcances': request.alcances,
        'estado': request.estado,
        'vence_en': request.vence_en.isoformat() if request.vence_en else None,
        'usada_en': request.usada_en.isoformat() if request.usada_en else None,
        'revocada_en': request.revocada_en.isoformat() if request.revocada_en else None,
    }

def expire_authorizations():
    now = timezone.now()
    queryset = SolicitudAutorizacionPeriodo.objects.filter(
        estado=SolicitudAutorizacionPeriodo.Estado.APROBADA,
        vence_en__lte=now).select_related('periodo', 'vecino', 'aprobador').prefetch_related('funcionarios')
    for authorization in queryset:
        before = _authorization_snapshot(authorization)
        authorization.estado = SolicitudAutorizacionPeriodo.Estado.VENCIDA
        authorization.save(update_fields=['estado'])
        registrar_historial(
            actor=(
                authorization.aprobador
                or get_user_model().objects.filter(
                    email__iexact=authorization.vecino.email,
                ).first()
            ),
            action='Vencer autorización de período',
            entity=f'SolicitudAutorizacionPeriodo:{authorization.pk}',
            before=before,
            after=_authorization_snapshot(authorization),
            period=authorization.periodo,
        )


def authorization_for(actor, period, scope=META_SCOPE, funcionario=None):
    expire_authorizations()
    now = timezone.now()
    candidates = SolicitudAutorizacionPeriodo.objects.filter(vecino__email__iexact=actor.email,periodo=period,estado=SolicitudAutorizacionPeriodo.Estado.APROBADA,vence_en__gt=now).prefetch_related('funcionarios')
    for authorization in candidates:
        if scope not in (authorization.alcances or []):
            continue
        if funcionario is not None and not authorization.funcionarios.filter(pk=funcionario.pk).exists():
            continue
        return authorization
    return None

def record_authorization_use(authorization, actor):
    if authorization.usada_en is None:
        before = _authorization_snapshot(authorization)
        authorization.usada_en = timezone.now()
        authorization.save(update_fields=['usada_en'])
        registrar_historial(
            actor=actor,
            action='Usar autorización de período por primera vez',
            entity=f'SolicitudAutorizacionPeriodo:{authorization.pk}',
            before=before,
            after=_authorization_snapshot(authorization),
            period=authorization.periodo,
        )


def validate_authorization_expiry(vence_en):
    if vence_en is None:
        return 'La fecha de vencimiento es obligatoria.'
    if vence_en <= timezone.now():
        return 'La fecha de vencimiento debe estar en el futuro.'
    maximum = timezone.now() + timedelta(days=max_dias_autorizacion())
    if vence_en > maximum:
        return f'La autorización no puede superar {max_dias_autorizacion()} días.'
    return ''


def _porcentaje(valor):
    texto = f'{Decimal(valor):.2f}'.rstrip('0').rstrip('.')
    return f'{texto} %'


def ponderaciones_incompletas(periodo):
    """Funcionarios con metas en el período cuya ponderación no suma exactamente 100 % (HU-05.2)."""
    filas = (
        Desempeno.objects.filter(periodo=periodo)
        .values('usuario_id', 'usuario__nombre', 'usuario__email')
        .annotate(total=Sum('ponderacion'))
        .order_by('usuario__nombre', 'usuario__email')
    )
    return [
        (fila['usuario__nombre'] or fila['usuario__email'], fila['total'] or Decimal('0'))
        for fila in filas
        if (fila['total'] or Decimal('0')) != Decimal('100')
    ]


def mensaje_ponderaciones_incompletas(periodo):
    """Texto para bloquear el cierre del período si alguna planificación no suma 100 %; vacío si todo cuadra."""
    pendientes = ponderaciones_incompletas(periodo)
    if not pendientes:
        return ''
    detalle = ', '.join(f'{nombre} ({_porcentaje(total)})' for nombre, total in pendientes)
    return (
        'No se puede cerrar el período: la ponderación de cada funcionario debe sumar 100 %. '
        f'Revisa: {detalle}.'
    )


def parametros_periodo(periodo=None):
    """Use live rules for open periods and frozen rules for closed periods."""
    if periodo is not None and periodo.estado == 'cerrado' and all(
        getattr(periodo, field, None) is not None
        for field in ('semaforo_rojo', 'semaforo_ambar', 'tope_cumplimiento')
    ):
        return {
            'rojo': Decimal(periodo.semaforo_rojo),
            'ambar': Decimal(periodo.semaforo_ambar),
            'tope': Decimal(periodo.tope_cumplimiento),
            'delegacion': Decimal(periodo.umbral_delegacion),
        }
    return {
        'rojo': Decimal(ParametroSistema.obtener(ParametroSistema.Clave.UMBRAL_ROJO) or DEFAULT_UMBRAL_ROJO),
        'ambar': Decimal(ParametroSistema.obtener(ParametroSistema.Clave.UMBRAL_AMBAR) or DEFAULT_UMBRAL_AMBAR),
        'tope': Decimal(ParametroSistema.obtener(ParametroSistema.Clave.TOPE_CUMPLIMIENTO) or DEFAULT_TOPE_CUMPLIMIENTO),
        'delegacion': Decimal(ParametroSistema.obtener(ParametroSistema.Clave.UMBRAL_DELEGACION)),
    }


def umbral_delegacion(periodo=None):
    return parametros_periodo(periodo)['delegacion']


def clasificar_umbral(cumplimiento, *, tiene_items=True, umbral=None):
    if not tiene_items:
        return None
    return 'sobre' if Decimal(cumplimiento) >= (umbral if umbral is not None else umbral_delegacion()) else 'bajo'


def dias_habiles(inicio, termino):
    if termino < inicio:
        return 0
    total = 0
    current = inicio
    while current <= termino:
        if current.weekday() < 5:
            total += 1
        current += timedelta(days=1)
    return total


def _dias_no_trabajados(periodo, usuario, inicio, termino):
    if usuario is None or termino < inicio:
        return 0

    inicio = max(inicio, periodo.fecha_inicio)
    termino = min(termino, periodo.fecha_fin)
    if termino < inicio:
        return 0

    no_trabajados = set()
    for licencia in Licencia.objects.filter(usuario=usuario):
        current = max(licencia.fecha_inicio.date(), inicio)
        end = min(licencia.fecha_fin.date(), termino)
        while current <= end:
            if current.weekday() < 5:
                no_trabajados.add(current)
            current += timedelta(days=1)

    for ausencia in Ausencia.objects.filter(usuario=usuario):
        absence_start = ausencia.fecha_inicio or ausencia.fecha.date()
        absence_end = ausencia.fecha_fin or absence_start
        current = max(absence_start, inicio)
        end = min(absence_end, termino)
        while current <= end:
            if current.weekday() < 5:
                no_trabajados.add(current)
            current += timedelta(days=1)
    return len(no_trabajados)


def porcentaje_esperado(periodo, fecha_corte=None, usuario=None, *, hoy=None):
    fecha_corte = fecha_corte or hoy or timezone.localdate()
    total = dias_habiles(periodo.fecha_inicio, periodo.fecha_fin)
    if usuario is not None:
        total -= (getattr(usuario, 'dias_adm', 0) or 0)
        total -= (getattr(usuario, 'dias_libres', 0) or 0)
        total -= _dias_no_trabajados(
            periodo,
            usuario,
            periodo.fecha_inicio,
            periodo.fecha_fin,
        )
        total = max(total, 1)
    if not total or fecha_corte < periodo.fecha_inicio:
        return ZERO
    transcurridos = dias_habiles(periodo.fecha_inicio,min(fecha_corte, periodo.fecha_fin))
    if usuario is not None:
        transcurridos -= _dias_no_trabajados(periodo,usuario,periodo.fecha_inicio,min(fecha_corte, periodo.fecha_fin))
        transcurridos = max(transcurridos, 0)
    # Los días administrativos/libres reducen el total pero no los días
    # transcurridos; sin tope, al final del período el esperado superaba 100%.
    esperado = min(Decimal(transcurridos) * HUNDRED / Decimal(total), HUNDRED)
    return esperado.quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)


def _semaforo(cumplimiento, esperado, *, umbral_rojo=None, umbral_ambar=None):
    if umbral_rojo is not None and umbral_ambar is not None:
        if cumplimiento >= esperado * Decimal(umbral_ambar) / HUNDRED:
            return 'verde'
        if cumplimiento >= esperado * Decimal(umbral_rojo) / HUNDRED:
            return 'ambar'
        return 'rojo'
    if cumplimiento >= esperado:
        return 'verde'
    if cumplimiento >= esperado * Decimal('0.60'):
        return 'ambar'
    return 'rojo'


def actividades_puntuables(user_ids, period_ids):
    """Devuelve las actividades que participan en el avance, respetando el tope diario."""
    if not user_ids or not period_ids:
        return []
    registros_qs = Registro.objects.filter(
        autor_id__in=user_ids,
        periodo_id__in=period_ids,
        estado=Registro.Estado.VALIDADA,
        evidencia__estado=Evidencia.Estado.APROBADA,
    ).filter(
        Q(genera_puntaje__iexact='SI') | Q(genera_puntaje__isnull=True) | Q(genera_puntaje='')
    ).select_related('autor', 'item', 'evidencia').order_by('autor_id', 'fecha', 'creado', 'pk')

    diarios_por_usuario = defaultdict(int)
    actividades = []
    for reg in registros_qs:
        limite = limite_diario_actividades(reg.autor)
        day_key = (reg.autor_id, reg.fecha)
        if diarios_por_usuario[day_key] >= limite:
            continue
        diarios_por_usuario[day_key] += 1
        actividades.append(reg)
    return actividades


def _conteo_actividades_puntaje(user_ids, period_ids):
    """Cuenta actividades y felicitaciones aprobadas que generan puntaje y descuenta reclamos (HU-35)."""
    counts = defaultdict(Decimal)

    for reg in actividades_puntuables(user_ids, period_ids):
        counts[(reg.autor_id, reg.item_id, reg.periodo_id)] += Decimal('1')

    from DelegadoApp.models import Felicitacion

    if user_ids and period_ids:
        registros = Felicitacion.objects.filter(
            usuario_id__in=user_ids,
            periodo_id__in=period_ids,
            estado=Felicitacion.Estado.APROBADA,
        ).order_by('fecha', 'pk').values_list(
            'usuario_id', 'item_id', 'periodo_id'
        )

        totales_por_periodo = defaultdict(int)

        for usuario_id, item_id, periodo_id in registros:
            clave_periodo = (usuario_id, periodo_id)

            if totales_por_periodo[clave_periodo] >= 3:
                continue

            counts[(usuario_id, item_id, periodo_id)] += Decimal('1')
            totales_por_periodo[clave_periodo] += 1

        # HU-35 / RF-025: cada reclamo completo descuenta los puntos fijados al
        # registrarlo. El avance nunca baja de 0.
        from DelegadoApp.models import Reclamo

        descuentos = Reclamo.objects.filter(
            usuario_id__in=user_ids,
            periodo_id__in=period_ids,
            descuento__gt=0,
        ).values_list('usuario_id', 'item_id', 'periodo_id', 'descuento')
        for usuario_id, item_id, periodo_id, descuento in descuentos:
            clave = (usuario_id, item_id, periodo_id)
            counts[clave] = max(counts[clave] - Decimal(descuento), Decimal('0'))

    return dict(counts)

# Updated 17.11
def resumen_cumplimiento(desempenos, *, hoy=None, counts=None, cap=None):
    desempenos = list(desempenos)
    if not desempenos:
        return {
            'items': [],
            'total_avance': ZERO,
            'total_meta': ZERO,
            'avance_real': ZERO,
            'avance_esperado': ZERO,
            'total_aporte': ZERO,
            'total_ponderacion': ZERO,
            'ponderacion_completa': False,
        }

    if counts is None:
        counts = _conteo_actividades_puntaje(
            {row.usuario_id for row in desempenos},
            {row.periodo_id for row in desempenos},
        )
    periodo = getattr(desempenos[0], 'periodo', None)
    rules = parametros_periodo(periodo)
    cap = Decimal(cap if cap is not None else rules['tope'])

    items = []
    total_avance = ZERO
    total_meta = ZERO
    total_esperado = ZERO
    total_aporte = ZERO
    total_ponderacion = ZERO  # <-- Añadido
    for desempenho in desempenos:
        avance = counts.get((desempenho.usuario_id, desempenho.item_id, desempenho.periodo_id),ZERO)
        meta = Decimal(desempenho.meta)
        cumplimiento = min(avance * HUNDRED / meta, cap).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)
        esperado = porcentaje_esperado(desempenho.periodo,fecha_corte=hoy,usuario=desempenho.usuario)
        ponderacion = desempenho.ponderacion
        aporte = ((Decimal(ponderacion) * cumplimiento / HUNDRED).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)
            if ponderacion is not None else None)
        expected_amount = meta * esperado / HUNDRED
        items.append({'desempeno': desempenho,'avance': avance,'meta': meta,'cumplimiento': cumplimiento,'esperado': esperado,'ponderacion': ponderacion,'aporte': aporte,'semaforo': _semaforo(cumplimiento, esperado, umbral_rojo=rules['rojo'], umbral_ambar=rules['ambar']),})
        total_avance += avance
        total_meta += meta
        total_esperado += expected_amount
        if aporte is not None:
            total_aporte += aporte
        if ponderacion is not None:
            total_ponderacion += Decimal(ponderacion)  # <-- Añadido

    avance_real = (min(total_avance * HUNDRED / total_meta, cap)
        if total_meta else ZERO).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    avance_esperado = (total_esperado * HUNDRED / total_meta if total_meta else ZERO).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return {
        'items': items,
        'total_avance': total_avance,
        'total_meta': total_meta,
        'avance_real': avance_real,
        'avance_esperado': avance_esperado,
        'total_aporte': total_aporte.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
        'total_ponderacion': total_ponderacion.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
        'ponderacion_completa': all(
            item['ponderacion'] is not None for item in items
        ),
    }


def cumplimiento_por_usuario(desempenos, *, hoy=None):
    all_items = resumen_cumplimiento(desempenos, hoy=hoy)['items']
    by_user = defaultdict(list)
    for item in all_items:
        by_user[item['desempeno'].usuario_id].append(item)
    return {
        user_id: _resumen_desde_items(items)
        for user_id, items in by_user.items()
    }


def consolidar_cumplimientos(summaries, *, threshold=None):
    """Consolida funcionarios usando una única fórmula de promedio simple."""
    summaries = list(summaries)
    with_items = [summary for summary in summaries if summary['items']]
    collective = (
        sum((summary['avance_real'] for summary in with_items), ZERO)
        / Decimal(len(with_items))
        if with_items else ZERO
    ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    counts = {'verde': 0, 'ambar': 0, 'rojo': 0, 'sin_items': 0}
    for summary in summaries:
        if not summary['items']:
            counts['sin_items'] += 1
            continue
        period = summary['items'][0]['desempeno'].periodo
        rules = parametros_periodo(period)
        state = _semaforo(
            summary['avance_real'],
            summary['avance_esperado'],
            umbral_rojo=rules['rojo'],
            umbral_ambar=rules['ambar'],
        )
        counts[state] += 1
    total = Decimal(len(summaries))
    distribution = {
        state: {
            'count': count,
            'percentage': ((Decimal(count) * HUNDRED / total).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP,) if total else ZERO)} for state, count in counts.items()}
    below = sum(1 for summary in with_items if threshold is not None and summary['avance_real'] < threshold)
    return {
        'total_funcionarios': len(summaries),
        'cumplimiento_colectivo': collective,
        'distribucion_semaforo': distribution,
        'cantidad_bajo_umbral': below,
    }


def _resumen_desde_items(items):
    total_avance = sum((item['avance'] for item in items), ZERO)
    total_meta = sum((item['meta'] for item in items), ZERO)
    total_esperado = sum((item['meta'] * item['esperado'] / HUNDRED for item in items),ZERO)
    total_aporte = sum((item['aporte'] for item in items if item['aporte'] is not None),ZERO)
    periodo = items[0]['desempeno'].periodo if items else None
    cap = parametros_periodo(periodo)['tope']
    avance_real = min(total_avance * HUNDRED / total_meta, cap) if total_meta else ZERO
    avance_esperado = total_esperado * HUNDRED / total_meta if total_meta else ZERO
    return {
        'items': items,
        'total_avance': total_avance,
        'total_meta': total_meta,
        'avance_real': avance_real.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
        'avance_esperado': avance_esperado.quantize(Decimal('0.01'),rounding=ROUND_HALF_UP),
        'total_aporte': total_aporte.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
        'ponderacion_completa': all(item['ponderacion'] is not None for item in items),}


def tendencias_cumplimiento(usuarios, periodos, *, cap, umbral):
    usuarios = list(usuarios)
    periodos = list(periodos)
    if not usuarios or not periodos:
        return []

    user_ids = {usuario.pk for usuario in usuarios}
    period_ids = {periodo.pk for periodo in periodos}
    desempenos = list(Desempeno.objects.filter(usuario_id__in=user_ids,periodo_id__in=period_ids,).select_related('item', 'periodo', 'usuario'))
    counts = _conteo_actividades_puntaje(user_ids, period_ids)

    performances_by_user_period = defaultdict(list)
    for desempenho in desempenos:
        performances_by_user_period[(desempenho.usuario_id, desempenho.periodo_id)].append(desempenho)

    series = []
    for periodo in periodos:
        total_avance_real = ZERO
        total_avance_esperado = ZERO
        considerados = 0
        sobre_umbral = 0
        rules = parametros_periodo(periodo)
        # HU-22: un trimestre cerrado se evalúa con el umbral congelado al cerrarlo.
        umbral_periodo = rules['delegacion'] if periodo.estado == Periodo.Estado.CERRADO else umbral
        for usuario in usuarios:
            summary = resumen_cumplimiento(performances_by_user_period.get((usuario.pk, periodo.pk), ()),counts=counts,cap=(rules['tope'] if cap is None else cap))
            if not summary['items']:
                continue
            considerados += 1
            total_avance_real += summary['avance_real']
            total_avance_esperado += summary['avance_esperado']
            if clasificar_umbral(
                summary['avance_real'],
                tiene_items=True,
                umbral=umbral_periodo,
            ) == 'sobre':
                sobre_umbral += 1

        promedio = (
            total_avance_real / Decimal(considerados)
            if considerados else ZERO
        ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        promedio_esperado = (
            total_avance_esperado / Decimal(considerados)
            if considerados else ZERO
        ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        porcentaje_sobre = (
            Decimal(sobre_umbral) * HUNDRED / Decimal(considerados)
            if considerados else ZERO
        ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        series.append({
            'periodo': periodo,
            'funcionarios_considerados': considerados,
            'promedio_avance_real': promedio,
            'promedio_esperado': promedio_esperado,
            'porcentaje_sobre_umbral': porcentaje_sobre,
            'funcionarios_sin_items': len(usuarios) - considerados,
            'umbral': umbral_periodo,
            'congelado': periodo.estado == Periodo.Estado.CERRADO,
        })
    return series


# ---------------------------------------------------------------------------
# HU-22 / RF-031: evolución semanal o mensual dentro de un trimestre.
# ---------------------------------------------------------------------------

def eventos_puntaje(user_ids, period_ids):
    """
    Mismos puntos que _conteo_actividades_puntaje, pero con su fecha:
    [((usuario_id, item_id, periodo_id), fecha, delta), ...].
    Así se puede reconstruir el avance acumulado a cualquier fecha de corte.
    """
    from DelegadoApp.models import Felicitacion, Reclamo

    eventos = []
    if not user_ids or not period_ids:
        return eventos
    for reg in actividades_puntuables(user_ids, period_ids):
        eventos.append(((reg.autor_id, reg.item_id, reg.periodo_id), reg.fecha, Decimal('1')))

    aprobadas_por_periodo = defaultdict(int)
    for usuario_id, item_id, periodo_id, fecha in Felicitacion.objects.filter(
        usuario_id__in=user_ids, periodo_id__in=period_ids, estado=Felicitacion.Estado.APROBADA,
    ).order_by('fecha', 'pk').values_list('usuario_id', 'item_id', 'periodo_id', 'fecha'):
        if aprobadas_por_periodo[(usuario_id, periodo_id)] >= 3:
            continue
        aprobadas_por_periodo[(usuario_id, periodo_id)] += 1
        eventos.append(((usuario_id, item_id, periodo_id), fecha, Decimal('1')))

    for usuario_id, item_id, periodo_id, fecha, descuento in Reclamo.objects.filter(
        usuario_id__in=user_ids, periodo_id__in=period_ids, descuento__gt=0,
    ).values_list('usuario_id', 'item_id', 'periodo_id', 'fecha', 'descuento'):
        if fecha is None:
            continue
        fecha = timezone.localtime(fecha).date() if timezone.is_aware(fecha) else fecha.date()
        eventos.append(((usuario_id, item_id, periodo_id), fecha, -Decimal(descuento)))
    return eventos


def cortes_periodo(periodo, granularidad='semanal', hoy=None):
    """Fechas de corte (fin de cada semana o mes) desde el inicio del período hasta hoy o su término."""
    hoy = hoy or timezone.localdate()
    fin = min(periodo.fecha_fin, hoy)
    if fin < periodo.fecha_inicio:
        return []
    cortes = []
    if granularidad == 'mensual':
        actual = periodo.fecha_inicio
        while actual <= fin:
            siguiente_mes = (actual.replace(day=28) + timedelta(days=4)).replace(day=1)
            corte = min(siguiente_mes - timedelta(days=1), fin)
            cortes.append((f'{corte:%m/%Y}', corte))
            actual = siguiente_mes
    else:
        actual = periodo.fecha_inicio
        numero = 1
        while actual <= fin:
            corte = min(actual + timedelta(days=6 - actual.weekday()), fin)
            cortes.append((f'Semana {numero} (al {corte:%d/%m})', corte))
            actual = corte + timedelta(days=1)
            numero += 1
    return cortes


def evolucion_periodo(periodo, desempenos, *, granularidad='semanal', hoy=None, cap=None):
    """
    Promedio de avance real de los funcionarios con ítems al cierre de cada semana/mes,
    con la misma fórmula del tablero (puntos acumulados / meta total, con tope).
    """
    desempenos = [row for row in desempenos if row.periodo_id == periodo.pk]
    if not desempenos:
        return []
    rules = parametros_periodo(periodo)
    cap = Decimal(cap if cap is not None else rules['tope'])
    user_ids = {row.usuario_id for row in desempenos}
    eventos = sorted(eventos_puntaje(user_ids, {periodo.pk}), key=lambda evento: evento[1])
    metas_por_usuario = defaultdict(Decimal)
    claves_por_usuario = defaultdict(set)
    for row in desempenos:
        metas_por_usuario[row.usuario_id] += Decimal(row.meta)
        claves_por_usuario[row.usuario_id].add((row.usuario_id, row.item_id, row.periodo_id))

    filas = []
    acumulado = defaultdict(Decimal)
    indice = 0
    for etiqueta, corte in cortes_periodo(periodo, granularidad, hoy):
        puntos_periodo = Decimal('0')
        while indice < len(eventos) and eventos[indice][1] <= corte:
            clave, _, delta = eventos[indice]
            acumulado[clave] += delta
            puntos_periodo += delta
            indice += 1
        avances = []
        puntos_total = Decimal('0')
        for usuario_id, meta_total in metas_por_usuario.items():
            puntos = sum((max(acumulado[clave], Decimal('0')) for clave in claves_por_usuario[usuario_id]), Decimal('0'))
            puntos_total += puntos
            avances.append(min(puntos * HUNDRED / meta_total, cap) if meta_total else ZERO)
        promedio = (sum(avances, ZERO) / Decimal(len(avances))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        filas.append({
            'etiqueta': etiqueta,
            'fecha_corte': corte,
            'puntos_periodo': puntos_periodo,
            'puntos_acumulados': puntos_total,
            'meta_total': sum(metas_por_usuario.values(), Decimal('0')),
            'promedio_avance_real': promedio,
            'promedio_esperado': porcentaje_esperado(periodo, fecha_corte=corte),
        })
    return filas
