from django import forms
from django.utils import timezone

from .models import DoctorSlot, Prescription


def _style_fields(fields):
    for field in fields.values():
        if isinstance(field.widget, forms.Textarea):
            field.widget.attrs['rows'] = 3
        field.widget.attrs['class'] = f'{field.widget.attrs.get("class", "")} pp-input'.strip()


class DoctorSlotForm(forms.ModelForm):
    class Meta:
        model = DoctorSlot
        fields = ('slot_date', 'slot_time')
        widgets = {
            'slot_date': forms.DateInput(attrs={'type': 'date'}),
            'slot_time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['slot_date'].widget.attrs['min'] = timezone.localdate().isoformat()
        _style_fields(self.fields)

    def clean_slot_date(self):
        d = self.cleaned_data['slot_date']
        if d < timezone.localdate():
            raise forms.ValidationError('Choose today or a future date.')
        return d


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ('diagnosis', 'medications', 'instructions')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['diagnosis'].widget.attrs['placeholder'] = 'e.g. Seasonal skin allergy / Routine booster'
        self.fields['medications'].widget.attrs['placeholder'] = 'e.g. Tab. Apoquel 5.4mg — 1 tab daily for 7 days'
        self.fields['instructions'].widget.attrs['placeholder'] = 'Feeding, hydration, or follow-up notes (optional)'
        _style_fields(self.fields)
