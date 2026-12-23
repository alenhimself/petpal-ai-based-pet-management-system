from django import forms

from .models import Pet


class PetForm(forms.ModelForm):
    class Meta:
        model = Pet
        fields = ('name', 'species', 'breed', 'gender', 'date_of_birth', 'weight_kg', 'photo')
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].widget.attrs['placeholder'] = 'e.g. Milo'
        self.fields['breed'].widget.attrs['placeholder'] = 'Leave blank if unsure — AI Breed Detector coming soon'
        self.fields['weight_kg'].widget.attrs.update({'step': '0.1', 'min': '0', 'placeholder': 'e.g. 6.5'})
        for field in self.fields.values():
            field.widget.attrs['class'] = f'{field.widget.attrs.get("class", "")} pp-input'.strip()
