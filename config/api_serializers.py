from rest_framework import serializers
from AdminApp.models import Delegacion
from FuncionarioApp.models import Vecino
from DelegadoApp.models import Compromiso


# =========================================================
# MANTENEDOR N° 1: DELEGACIÓN
# =========================================================
class DelegacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Delegacion
        fields = ['id', 'nombre', 'direccion', 'estado']

    def validate_nombre(self, value):
        limpio = (value or '').strip()
        if len(limpio) < 3:
            raise serializers.ValidationError('El nombre de la delegación debe tener al menos 3 caracteres.')
        return limpio


# =========================================================
# MANTENEDOR N° 2: VECINO (Serializers diferenciados)
# =========================================================
class VecinoPublicoSerializer(serializers.ModelSerializer):
    """Perfil Usuario: oculta RUT, teléfono, correo electrónico y dirección privada."""
    delegacion_nombre = serializers.CharField(source='delegacion.nombre', read_only=True)
    territorio_nombre = serializers.CharField(source='territorio.nombre', read_only=True)
    junta_vecino_nombre = serializers.CharField(source='junta_vecino.nombre', read_only=True)

    class Meta:
        model = Vecino
        fields = [
            'id',
            'nombre',
            'apellido',
            'territorio',
            'territorio_nombre',
            'delegacion',
            'delegacion_nombre',
            'junta_vecino',
            'junta_vecino_nombre',
            'estado',
            'activo',
        ]
        read_only_fields = ['activo']


class VecinoAdminSerializer(serializers.ModelSerializer):
    """Perfil Administrador: acceso completo incluyendo datos personales sensibles."""
    delegacion_nombre = serializers.CharField(source='delegacion.nombre', read_only=True)
    territorio_nombre = serializers.CharField(source='territorio.nombre', read_only=True)
    junta_vecino_nombre = serializers.CharField(source='junta_vecino.nombre', read_only=True)

    class Meta:
        model = Vecino
        fields = [
            'id',
            'rut',
            'nombre',
            'apellido',
            'telefono',
            'email',
            'direccion',
            'territorio',
            'territorio_nombre',
            'delegacion',
            'delegacion_nombre',
            'junta_vecino',
            'junta_vecino_nombre',
            'estado',
            'activo',
            'creado',
            'actualizado',
        ]
        read_only_fields = ['activo', 'creado', 'actualizado']

    def validate(self, attrs):
        delegacion = attrs.get('delegacion', getattr(self.instance, 'delegacion', None))
        territorio = attrs.get('territorio', getattr(self.instance, 'territorio', None))
        junta = attrs.get('junta_vecino', getattr(self.instance, 'junta_vecino', None))

        if delegacion and territorio and territorio.delegacion_id != delegacion.id:
            raise serializers.ValidationError({'territorio': 'El territorio debe pertenecer a la misma delegación.'})
        if delegacion and junta and junta.delegacion_id != delegacion.id:
            raise serializers.ValidationError({'junta_vecino': 'La junta de vecinos debe pertenecer a la misma delegación.'})
        return attrs


# =========================================================
# TRANSACCIÓN DE NEGOCIO: COMPROMISO (Serializers diferenciados)
# =========================================================
class CompromisoPublicoSerializer(serializers.ModelSerializer):
    """Perfil Usuario: datos operacionales sin token privado de seguimiento ni observaciones internas."""
    codigo_publico = serializers.CharField(read_only=True)
    delegacion = serializers.CharField(source='agenda.delegacion.nombre', read_only=True)
    periodo = serializers.CharField(source='agenda.periodo.nombre', read_only=True)
    solicitante_nombre = serializers.CharField(source='solicitante.nombre', read_only=True)
    territorio_nombre = serializers.CharField(source='territorio.nombre', read_only=True)
    tipo_nombre = serializers.CharField(source='tipo.nombre', read_only=True)
    subtipo_nombre = serializers.CharField(source='subtipo.nombre', read_only=True)

    class Meta:
        model = Compromiso
        fields = [
            'id',
            'codigo_publico',
            'agenda',
            'delegacion',
            'periodo',
            'fecha_solicitud',
            'fecha_compromiso',
            'descripcion',
            'ambito',
            'solicitante',
            'solicitante_nombre',
            'territorio',
            'territorio_nombre',
            'responsable',
            'mes',
            'area_apoyo',
            'estado',
            'genera_puntaje',
            'tipo',
            'tipo_nombre',
            'subtipo',
            'subtipo_nombre',
            'creado',
            'actualizado',
        ]
        read_only_fields = ['creado', 'actualizado']


class CompromisoAdminSerializer(CompromisoPublicoSerializer):
    """Perfil Administrador: incluye campos sensibles de seguimiento y observaciones."""
    class Meta(CompromisoPublicoSerializer.Meta):
        fields = CompromisoPublicoSerializer.Meta.fields + [
            'observaciones',
            'seguimiento_token',
            'seguimiento_activo',
            'seguimiento_expira',
        ]