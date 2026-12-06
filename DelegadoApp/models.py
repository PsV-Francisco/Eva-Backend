import secrets
from datetime import timedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.html import format_html
from FuncionarioApp.models import Tipo, Subtipo, Vecino, Territorio 
from django.utils import timezone
from django.urls import reverse

#Modelo : Agenda (OK)
class Agenda(models.Model):

	delegacion = models.ForeignKey('AdminApp.Delegacion',on_delete=models.PROTECT,related_name='agendas',)
	periodo = models.ForeignKey('CoordinadorApp.Periodo',on_delete=models.PROTECT,related_name='agendas',)

	class Meta:
		constraints = [
			models.UniqueConstraint(fields=['delegacion', 'periodo'], name='agenda_unica_por_delegacion_periodo'),
		]
		db_table = "agenda"
		verbose_name = "Agenda"
		verbose_name_plural = "Agendas"
		ordering = ['delegacion']

	def __str__(self):
		return f'{self.delegacion} - {self.periodo}'


#Modelo : Compromiso (OK)
class Compromiso(models.Model):
	class Estado(models.TextChoices):
		INGRESADO = 'ingresado', 'Ingresado'
		PENDIENTE = 'pendiente', 'Pendiente'
		EN_PROCESO = 'en_proceso', 'En proceso'
		REALIZADO = 'realizado', 'Realizado'
		CERRADO = 'cerrado', 'Cerrado'
		NO_APLICA = 'no_aplica', 'No aplica'
		VENCIDO = 'vencido', 'Vencido'

	class Ambito(models.TextChoices):
		INTERNO = 'interno','Interno'
		EXTERNO = 'externo','Externo'


	# Identificador público y no secuencial para seguimiento sin login.
	seguimiento_token = models.CharField(max_length=64, unique=True, null=True, blank=True, db_index=True)
	seguimiento_activo = models.BooleanField(default=True)
	seguimiento_expira = models.DateTimeField(null=True, blank=True)
	seguimiento_ultima_vista = models.DateTimeField(null=True, blank=True)

	#Atributos del Compromiso
	agenda = models.ForeignKey(Agenda, on_delete=models.PROTECT, related_name='compromisos')
	fecha_solicitud = models.DateTimeField(default=timezone.now, db_column='FECHA_SOLICITUD')
	fecha_compromiso = models.DateTimeField(default=timezone.now, db_column='FECHA_COMPROMISO')
	descripcion = models.CharField(max_length=240,db_column='DESCRIPCION')
	ambito = models.CharField(max_length=10,choices=Ambito.choices,default=Ambito.EXTERNO,db_column='AMBITO')
	solicitante = models.ForeignKey(Vecino,on_delete=models.PROTECT,related_name='compromisos',null=True,blank=True,verbose_name='Solicitante/Vecino',db_column='VECINO')
	territorio = models.ForeignKey(Territorio,on_delete=models.PROTECT,db_column='TERRITORIO',related_name='compromisos',null=True,blank=True,verbose_name='Territorio')
	responsable = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='compromisos',db_column="RESPONSABLE")
	mes = models.IntegerField(default=1, db_column='MES')
	area_apoyo = models.CharField(max_length=100, default='', blank=True, db_column='AREA_APOYO')
	observaciones = models.TextField(blank=True,db_column="OBSERVACIONES")
	estado = models.CharField(max_length=16, choices=Estado.choices, default=Estado.INGRESADO,db_column='ESTADO')
	genera_puntaje = models.DecimalField(max_digits=3, decimal_places=1, default=0, db_column='GENERA_PUNTAJE')
	tipo = models.ForeignKey(Tipo,on_delete=models.PROTECT,db_column='TIPO',related_name='Compromiso')
	subtipo = models.ForeignKey(Subtipo,on_delete=models.PROTECT,db_column='SUBTIPO',related_name='Compromiso')
	evidencia = models.ForeignKey('SupervisorApp.Evidencia',on_delete=models.SET_NULL,db_column='EVIDENCIA',related_name='compromisos',null=True,blank=True,verbose_name='Evidencia principal')
	creado = models.DateTimeField(auto_now_add=True)
	actualizado = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['-fecha_compromiso', 'descripcion']
		db_table = "compromiso"
		verbose_name = "Compromiso"
		verbose_name_plural = "Compromisos"

	@property
	def codigo_publico(self):
		return f'COM-{self.pk:06d}'
	
	@property
	def esta_vencido(self):
		# HU-14: vence si la fecha comprometida pasó sin quedar Realizado, Cerrado o No aplica.
		if self.estado == self.Estado.VENCIDO:
			return True
		if self.estado in (self.Estado.REALIZADO, self.Estado.CERRADO, self.Estado.NO_APLICA) or not self.fecha_compromiso:
			return False
		return self.fecha_compromiso < timezone.now()

	def generar_token_seguimiento(self):
		if self.seguimiento_token and self.seguimiento_activo:
			return self.seguimiento_token
		while True:
			token = secrets.token_urlsafe(32)
			if not Compromiso.objects.filter(seguimiento_token=token).exclude(pk=self.pk).exists():
				self.seguimiento_token = token
				self.seguimiento_activo = True
				self.seguimiento_expira = None
				return token

	def activar_seguimiento(self):
		if not self.seguimiento_token:
			self.generar_token_seguimiento()
		self.seguimiento_activo = True
		return self.seguimiento_token

	def desactivar_seguimiento(self):
		self.seguimiento_activo = False
		return self.seguimiento_token

	def __str__(self):
		return self.descripcion

	def save(self, *args, **kwargs):
		return super().save(*args, **kwargs)

	
class Felicitacion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente'
        APROBADA = 'aprobada', 'Aprobada'
        RECHAZADA = 'rechazada', 'Rechazada'

    class Destinatario(models.TextChoices):
        DELEGADO = 'delegado', 'Delegado'
        DELEGACION = 'delegacion', 'Delegación'

    evidencia = models.CharField(max_length=1000, db_column='EVIDENCIA')
    fecha = models.DateField(db_column='FECHA')
    ubicacion = models.CharField(max_length=100, db_column='UBICACION')

    estado = models.CharField(
        max_length=50,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
        db_column='ESTADO',
    )

    destinatario = models.CharField(
        max_length=20,
        choices=Destinatario.choices,
        default=Destinatario.DELEGACION,
    )

    vecino = models.ForeignKey(
        'FuncionarioApp.Vecino',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='felicitaciones',
    )

    evidencia_adjunto = models.ForeignKey(
        'SupervisorApp.Evidencia',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='felicitaciones',
    )

    validado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='felicitaciones_validadas',
    )

    fecha_validacion = models.DateTimeField(null=True, blank=True)
    observaciones_validacion = models.TextField(blank=True, default='')

    desempeno = models.ForeignKey(
        'CoordinadorApp.Desempeno',
        on_delete=models.PROTECT,
        db_column='DESEMPEÑO',
        related_name='felicitaciones',
    )

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        db_column='USUARIO',
        related_name='felicitaciones',
    )

    item = models.ForeignKey(
        'CoordinadorApp.Item',
        on_delete=models.PROTECT,
        db_column='ITEM',
        related_name='felicitaciones',
    )

    periodo = models.ForeignKey(
        'CoordinadorApp.Periodo',
        on_delete=models.PROTECT,
        db_column='PERIODO',
        related_name='felicitaciones',
    )

    class Meta:
        db_table = 'felicitacion'
        ordering = ['-fecha']
        verbose_name = 'felicitación'
        verbose_name_plural = 'felicitaciones'

    def save(self, *args, **kwargs):
        if self.desempeno_id:
            self.usuario_id = self.desempeno.usuario_id
            self.item_id = self.desempeno.item_id
            self.periodo_id = self.desempeno.periodo_id

            update_fields = kwargs.get('update_fields')
            if update_fields is not None:
                kwargs['update_fields'] = set(update_fields) | {
                    'usuario', 'item', 'periodo'
                }

        return super().save(*args, **kwargs)

    def clean(self):
        super().clean()

        if self.desempeno_id:
            if self.usuario_id and self.usuario_id != self.desempeno.usuario_id:
                raise ValidationError({
                    'usuario': 'El funcionario debe corresponder al desempeño seleccionado.'
                })

            if self.item_id and self.item_id != self.desempeno.item_id:
                raise ValidationError({
                    'item': 'El ítem debe corresponder al desempeño seleccionado.'
                })

            if self.periodo_id and self.periodo_id != self.desempeno.periodo_id:
                raise ValidationError({
                    'periodo': 'El período debe corresponder al desempeño seleccionado.'
                })

#Modelo : Ausencia (OK)
class Ausencia(models.Model):
    class Tipo(models.TextChoices):
        DIAS_LIBRES = 'dias_libres', 'Días libres'
        VACACIONES = 'vacaciones', 'Vacaciones'
        DIAS_ADMINISTRATIVOS = 'dias_administrativos', 'Días administrativos'
        LICENCIAS = 'licencias', 'Licencias'
        OTRA_JUSTIFICADA = 'otra_justificada', 'Otra ausencia justificada'

    fecha = models.DateTimeField(db_column='FECHA')
    tipo = models.CharField(
        max_length=32,
        choices=Tipo.choices,
        default=Tipo.OTRA_JUSTIFICADA,
        db_column='TIPO'
    )
    fecha_inicio = models.DateField(null=True, blank=True, db_column='FECHA_INICIO')
    fecha_fin = models.DateField(null=True, blank=True, db_column='FECHA_FIN')
    descripcion = models.CharField(max_length=800, db_column='DESCRIPCION')

    desempeno = models.ForeignKey(
        'CoordinadorApp.Desempeno',
        on_delete=models.PROTECT,
        db_column='DESEMPEÑO',
        related_name='ausencias'
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        db_column='USUARIO',
        related_name='ausencias'
    )
    item = models.ForeignKey(
        'CoordinadorApp.Item',
        on_delete=models.PROTECT,
        db_column='ITEM',
        related_name='ausencias'
    )
    periodo = models.ForeignKey(
        'CoordinadorApp.Periodo',
        on_delete=models.PROTECT,
        db_column='PERIODO',
        related_name='ausencias'
    )

    class Meta:
        db_table = 'ausencia'
        ordering = ['-fecha']
        verbose_name = 'ausencia'
        verbose_name_plural = 'ausencias'

    def save(self, *args, **kwargs):
        if self.fecha_inicio is None and self.fecha:
            self.fecha_inicio = self.fecha.date()
        if self.fecha_fin is None:
            self.fecha_fin = self.fecha_inicio
        if self.fecha_inicio:
            from datetime import datetime, time
            self.fecha = timezone.make_aware(
                datetime.combine(self.fecha_inicio, time.min)
            )
        return super().save(*args, **kwargs)

#Modelo : Reclamo (OK)
class Reclamo(models.Model):
	class Estado(models.TextChoices):
		ABIERTO = 'abierto','Abierto'
		CERRADO = 'cerrado','Cerrado'

	evidencia = models.CharField(max_length=100, db_column='EVIDENCIA')
	fecha = models.DateTimeField(null=True, blank=True, db_column='FECHA')
	ubicacion = models.CharField(max_length=100, null=True, blank=True, db_column='UBICACION')
	descripcion = models.TextField(blank=True, default='', db_column='DESCRIPCION')
	estado = models.CharField(max_length=16, choices=Estado.choices, default=Estado.ABIERTO)
	# HU-35: descuento al avance fijado al registrar el reclamo (parámetro vigente en ese
	# momento). Si después cambia el parámetro, los reclamos ya registrados no cambian.
	descuento = models.DecimalField(max_digits=5, decimal_places=2, default=0, editable=False, db_column='DESCUENTO')
	desempeno = models.ForeignKey('CoordinadorApp.Desempeno',on_delete=models.PROTECT,db_column='DESEMPEÑO',related_name='reclamos')
	usuario = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,db_column='USUARIO',related_name='reclamos')
	item = models.ForeignKey('CoordinadorApp.Item',on_delete=models.PROTECT,db_column='ITEM',related_name='reclamos')
	periodo = models.ForeignKey('CoordinadorApp.Periodo',on_delete=models.PROTECT,db_column='PERIODO',related_name='reclamos')

	class Meta:
		db_table = 'reclamo'
		ordering = ['-fecha']
		verbose_name = 'reclamo'
		verbose_name_plural = 'reclamos'

	@property
	def completo(self):
		return bool(self.fecha and (self.ubicacion or '').strip() and (self.descripcion or '').strip()
			and (self.evidencia or '').strip() and self.desempeno_id)

#Modelo : Licencia (OK)
class Licencia(models.Model):
	fecha_inicio = models.DateTimeField(db_column='FECHA_INICIO')
	fecha_fin = models.DateTimeField(db_column='FECHA_FIN')
	tipo = models.CharField(max_length=45, null=True, blank=True, db_column='TIPO')
	descripcion = models.CharField(max_length=500, null=True, blank=True, db_column='DESCRIPCION')
	archivo = models.CharField(max_length=1000, db_column='ARCHIVO')
	desempeno = models.ForeignKey('CoordinadorApp.Desempeno',on_delete=models.PROTECT,db_column='DESEMPEÑO',related_name='licencias')
	usuario = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,db_column='USUARIO',related_name='licencias')
	item = models.ForeignKey('CoordinadorApp.Item',on_delete=models.PROTECT,db_column='ITEM',related_name='licencias')

	class Meta:
		db_table = 'licencia'
		ordering = ['-fecha_inicio']
		verbose_name = 'licencia'
		verbose_name_plural = 'licencias'

#Modelo : Hito (OK)
class Hito(models.Model):
	# HU-34: hitos territoriales de la delegación.
	class Estado(models.TextChoices):
		ABIERTO = 'operativo','Operativo'
		FINALIZADO = 'finalizado','Finalizado'
		CERRADO = 'cancelado','Cancelado'

	# Días de anticipación con que un hito se marca como "Próximo".
	DIAS_PROXIMO = 7
	SITUACIONES = {
		'proximo': ('Próximo', 'traffic-ambar'),
		'vencido': ('Vencido', 'traffic-rojo'),
		'finalizado': ('Finalizado', 'traffic-verde'),
		'en_curso': ('En curso', ''),
		'cancelado': ('Cancelado', ''),
	}

	nombre = models.CharField(max_length=100, db_column='NOMBRE')
	descripcion = models.CharField(max_length=500, null=True, blank=True, db_column='DESCRIPCION')
	fecha_inicio = models.DateTimeField(default=timezone.now, db_column='FECHA_INICIO')
	fecha_termino = models.DateTimeField(null=True, blank=True, db_column='FECHA_TERMINO')
	recursos_asociados = models.IntegerField(db_column='RECURSOS_ASOCIADOS')
	territorio = models.ForeignKey('FuncionarioApp.Territorio',on_delete=models.PROTECT,db_column='TERRITORIO',related_name='hitos')
	estado = models.CharField(max_length=16, choices=Estado.choices, default=Estado.ABIERTO)
	evento_recurrente = models.SmallIntegerField(db_column='EVENTO_RECURRENTE')
	incluir_agenda = models.SmallIntegerField(db_column='INCLUIR_AGENDA')
	periodicidad = models.CharField(max_length=100, db_column='PERIODICIDAD',null=True,blank=True)
	delegacion = models.ForeignKey('AdminApp.Delegacion',on_delete=models.PROTECT,db_column='DELEGACION',related_name='hitos')
	responsables = models.ManyToManyField(settings.AUTH_USER_MODEL,related_name='hitos_responsables',db_table='hito_responsables')

	class Meta:
		db_table = 'hito'
		ordering = ['fecha_inicio', 'nombre']
		verbose_name = 'hito'
		verbose_name_plural = 'hitos'

	def __str__(self):
		return self.nombre

	def clean(self):
		super().clean()
		if self.fecha_inicio and self.fecha_termino and self.fecha_termino < self.fecha_inicio:
			raise ValidationError({'fecha_termino': 'La fecha de término no puede ser anterior a la fecha de inicio.'})

	@property
	def situacion(self):
		if self.estado == self.Estado.CERRADO:
			return 'cancelado'
		if self.estado == self.Estado.FINALIZADO:
			return 'finalizado'
		ahora = timezone.now()
		if self.fecha_termino and self.fecha_termino < ahora:
			return 'vencido'
		limite = ahora + timedelta(days=self.DIAS_PROXIMO)
		if self.fecha_inicio and self.fecha_inicio > ahora:
			return 'proximo'
		if self.fecha_termino and self.fecha_termino <= limite:
			return 'proximo'
		return 'en_curso'

	@property
	def situacion_display(self):
		return self.SITUACIONES[self.situacion][0]

	@property
	def situacion_badge(self):
		label, css_class = self.SITUACIONES[self.situacion]
		if css_class:
			return format_html('<span class="traffic-light {}">{}</span>', css_class, label)
		return format_html('<span class="tag">{}</span>', label)

	@property
	def responsables_display(self):
		return ', '.join(
			usuario.get_full_name() or usuario.email
			for usuario in self.responsables.all()
		)

#Modelo : Informe (OK)
class Informe(models.Model):
	tipo = models.CharField(max_length=100, db_column='TIPO')
	filtros = models.CharField(max_length=200, db_column='FILTROS')
	fecha_generacion = models.DateTimeField(db_column='FECHA_GENERACION')
	formato = models.CharField(max_length=100, db_column='FORMATO')
	autor = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,db_column='AUTOR',related_name='informes')

	class Meta:
		db_table = 'informe'
		ordering = ['-fecha_generacion']
		verbose_name = 'informe'
		verbose_name_plural = 'informes'

#
class HistorialEstadoCompromiso(models.Model):
	compromiso = models.ForeignKey(Compromiso,on_delete=models.CASCADE,related_name='historial_estados')
	estado_anterior = models.CharField(max_length=16, blank=True)
	estado_nuevo = models.CharField(max_length=16, choices=Compromiso.Estado.choices)
	autor = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='cambios_estado_compromiso')
	fecha = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = 'delegadoapp_historialestadocompromiso'
		ordering = ['-fecha']
		verbose_name = 'historial de estado de compromiso'
		verbose_name_plural = 'historiales de estado de compromiso'


class HistorialReasignacionCompromiso(models.Model):
	compromiso = models.ForeignKey(Compromiso, on_delete=models.CASCADE, related_name='historial_reasignaciones')
	responsables_anteriores = models.JSONField(default=list)
	responsables_nuevos = models.JSONField(default=list)
	autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='reasignaciones_compromisos')
	fecha_hora = models.DateTimeField(auto_now_add=True)
	motivo = models.TextField()

	class Meta:
		ordering = ['-fecha_hora']
		verbose_name = 'historial de reasignación de compromiso'
		verbose_name_plural = 'historiales de reasignación de compromisos'

	def _responsables_display(self, value):
		ids = value if isinstance(value, list) else []
		users = self.autor.__class__.objects.in_bulk(ids)
		return ', '.join(
			users[user_id].get_full_name() or users[user_id].email
			for user_id in ids
			if user_id in users
		) or 'Sin responsables'

	@property
	def responsables_anteriores_display(self):
		return self._responsables_display(self.responsables_anteriores)

	@property
	def responsables_nuevos_display(self):
		return self._responsables_display(self.responsables_nuevos)

#
class SeguimientoAcceso(models.Model):
	compromiso = models.ForeignKey(Compromiso,on_delete=models.SET_NULL,related_name='seguimiento_accesos',null=True,blank=True)
	token = models.CharField(max_length=64, blank=True, db_index=True)
	ip_address = models.GenericIPAddressField(null=True, blank=True)
	user_agent = models.CharField(max_length=255, blank=True)
	exito = models.BooleanField(default=False)
	motivo = models.CharField(max_length=32, choices=(
		('valido', 'Válido'),
		('invalido', 'Inválido'),
		('desactivado', 'Desactivado'),
		('vencido', 'Vencido'),
		('limitado', 'Limitado por IP'),
	), default='valido')
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = 'delegadoapp_seguimientoacceso'
		ordering = ['-created_at']
		verbose_name = 'acceso a seguimiento público'
		verbose_name_plural = 'accesos a seguimiento público'

	def get_seguimiento_url(self, request=None):
			if not self.seguimiento_token:
				self.generar_token_seguimiento()
				self.save()
			
			path = reverse('delegado:seguimiento_publico', kwargs={'token': self.seguimiento_token})
			if request:
				return request.build_absolute_uri(path)
			return path
