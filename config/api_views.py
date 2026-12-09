from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models.deletion import ProtectedError
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from AdminApp.models import Delegacion
from FuncionarioApp.models import Vecino
from DelegadoApp.models import Compromiso
from .api_permissions import (
    EsAdminParaEscrituraEnMantenedor,
    PermisoTransaccionCompromiso,
    es_administrador_api,
)
from .api_serializers import (
    CompromisoAdminSerializer,
    CompromisoPublicoSerializer,
    DelegacionSerializer,
    VecinoAdminSerializer,
    VecinoPublicoSerializer,
)


class ManejoErroresSeguroMixin:
    """Estandariza errores de dominio y llaves foráneas protegidas en respuestas JSON limpias."""

    def perform_create(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)

    def perform_update(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as exc:
            raise DRFValidationError(exc.message_dict if hasattr(exc, 'message_dict') else exc.messages)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {'detail': 'No se puede eliminar el registro porque tiene otros registros asociados en el sistema.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except DjangoValidationError as exc:
            return Response(
                {'detail': exc.messages},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {'detail': 'Registro eliminado correctamente.'},
            status=status.HTTP_200_OK,
        )


@extend_schema_view(
    list=extend_schema(summary='Listar delegaciones', tags=['Mantenedor 1 - Delegaciones']),
    create=extend_schema(summary='Crear delegación (Solo Admin)', tags=['Mantenedor 1 - Delegaciones']),
    retrieve=extend_schema(summary='Obtener detalle de delegación', tags=['Mantenedor 1 - Delegaciones']),
    update=extend_schema(summary='Actualizar delegación completa (Solo Admin)', tags=['Mantenedor 1 - Delegaciones']),
    partial_update=extend_schema(summary='Actualizar delegación parcial (Solo Admin)', tags=['Mantenedor 1 - Delegaciones']),
    delete=extend_schema(summary='Eliminar delegación (Solo Admin)', tags=['Mantenedor 1 - Delegaciones']),
)
class DelegacionViewSet(ManejoErroresSeguroMixin, viewsets.ModelViewSet):
    queryset = Delegacion.objects.all().order_by('nombre')
    serializer_class = DelegacionSerializer
    permission_classes = [IsAuthenticated, EsAdminParaEscrituraEnMantenedor]


@extend_schema_view(
    list=extend_schema(summary='Listar vecinos (campos filtrados según rol)', tags=['Mantenedor 2 - Vecinos']),
    create=extend_schema(summary='Registrar vecino (Solo Admin)', tags=['Mantenedor 2 - Vecinos']),
    retrieve=extend_schema(summary='Detalle de vecino (campos filtrados según rol)', tags=['Mantenedor 2 - Vecinos']),
    update=extend_schema(summary='Actualizar vecino (Solo Admin)', tags=['Mantenedor 2 - Vecinos']),
    partial_update=extend_schema(summary='Actualizar vecino parcial (Solo Admin)', tags=['Mantenedor 2 - Vecinos']),
    delete=extend_schema(summary='Eliminar vecino (Solo Admin)', tags=['Mantenedor 2 - Vecinos']),
)
class VecinoViewSet(ManejoErroresSeguroMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, EsAdminParaEscrituraEnMantenedor]

    def get_queryset(self):
        qs = Vecino.objects.select_related('delegacion', 'territorio', 'junta_vecino').order_by('nombre')
        user = self.request.user
        if es_administrador_api(user):
            return qs
        # Aislamiento horizontal: usuarios no admin solo ven vecinos de su delegación activa.
        delegacion_id = getattr(user, 'delegacion_id', None)
        if delegacion_id:
            return qs.filter(delegacion_id=delegacion_id)
        return qs.none()

    def get_serializer_class(self):
        if es_administrador_api(self.request.user):
            return VecinoAdminSerializer
        return VecinoPublicoSerializer


@extend_schema_view(
    list=extend_schema(summary='Listar compromisos (Transacción)', tags=['Transacción - Compromisos']),
    create=extend_schema(summary='Registrar nuevo compromiso', tags=['Transacción - Compromisos']),
    retrieve=extend_schema(summary='Detalle de compromiso', tags=['Transacción - Compromisos']),
    update=extend_schema(summary='Actualizar compromiso existente', tags=['Transacción - Compromisos']),
    partial_update=extend_schema(summary='Actualizar estado/campos de compromiso', tags=['Transacción - Compromisos']),
    delete=extend_schema(summary='Eliminar compromiso (Solo Admin)', tags=['Transacción - Compromisos']),
)
class CompromisoViewSet(ManejoErroresSeguroMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, PermisoTransaccionCompromiso]

    def get_queryset(self):
        qs = Compromiso.objects.select_related(
            'agenda',
            'agenda__delegacion',
            'agenda__periodo',
            'solicitante',
            'territorio',
            'tipo',
            'subtipo',
        ).prefetch_related('responsable').order_by('-fecha_compromiso', 'id')

        user = self.request.user
        if es_administrador_api(user):
            return qs
        delegacion_id = getattr(user, 'delegacion_id', None)
        if delegacion_id:
            return qs.filter(agenda__delegacion_id=delegacion_id)
        return qs.none()

    def get_serializer_class(self):
        if es_administrador_api(self.request.user):
            return CompromisoAdminSerializer
        return CompromisoPublicoSerializer