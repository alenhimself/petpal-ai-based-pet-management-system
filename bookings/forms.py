from django import forms

from pets.models import Pet

from .models import Appointment


class AppointmentBookingForm(forms.Form):
    pet = forms.ModelChoiceField(queryset=Pet.objects.none(), label='Select Pet')
    service_type = forms.ChoiceField(
        choices=Appointment.ServiceType.choices,
        label='Visit Type',
        initial=Appointment.ServiceType.CONSULTATION,
    )
    notes = forms.CharField(
        label='Reason / Symptoms (optional)',
        required=False,
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Describe symptoms, checkup request, or vaccine needed'}),
    )

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner is not None:
            self.fields['pet'].queryset = Pet.objects.filter(owner=owner).order_by('name')
        for field in self.fields.values():
            field.widget.attrs['class'] = f'{field.widget.attrs.get("class", "")} pp-input'.strip()
