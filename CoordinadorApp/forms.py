from django import forms

from CoordinadorApp.models import Periodo
from config.forms import BootstrapFormMixin


class PeriodoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Periodo
        fields = ('nombre', 'fecha_inicio', 'fecha_fin', 'estado')
        labels = {
            'nombre': 'Nombre del período',
            'fecha_inicio': 'Fecha de inicio',
            'fecha_fin': 'Fecha de término',
            'estado': 'Estado',
        }
        widgets = {
            # El input type=date solo acepta AAAA-MM-DD; sin formato aparecía vacío al editar.
            'fecha_inicio': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'fecha_fin': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('fecha_inicio')
        end = cleaned_data.get('fecha_fin')
        if start and end and end < start:
            self.add_error('fecha_fin', 'La fecha de término debe ser igual o posterior al inicio.')
        elif start and end:
            overlapping_periods = Periodo.objects.filter(
                fecha_inicio__lte=end,
                fecha_fin__gte=start,
            )
            if self.instance.pk:
                overlapping_periods = overlapping_periods.exclude(pk=self.instance.pk)
            if overlapping_periods.exists():
                self.add_error(
                    'fecha_inicio',
                    'Las fechas se superponen con otro período configurado.',
                )
        # HU-05.2: cerrar desde el formulario exige la misma validación que el botón "Cerrar".
        if (
            self.instance.pk
            and cleaned_data.get('estado') == Periodo.Estado.CERRADO
            and self.instance.estado != Periodo.Estado.CERRADO
        ):
            from CoordinadorApp.services import mensaje_ponderaciones_incompletas
            mensaje = mensaje_ponderaciones_incompletas(self.instance)
            if mensaje:
                self.add_error('estado', mensaje)
        return cleaned_data