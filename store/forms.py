from django import forms

from .models import Product


def _apply_input_classes(fields):
    for field in fields.values():
        if isinstance(field.widget, forms.CheckboxInput):
            field.widget.attrs['class'] = 'form-check-input'
            continue
        if isinstance(field.widget, forms.HiddenInput):
            continue
        if isinstance(field.widget, forms.Textarea):
            field.widget.attrs['rows'] = 2
        field.widget.attrs['class'] = f'{field.widget.attrs.get("class", "")} pp-input'.strip()


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
            'name',
            'brand',
            'category',
            'pet_type',
            'pack_size',
            'price',
            'stock_qty',
            'description',
            'image',
            'is_active',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].widget.attrs['placeholder'] = 'e.g. Royal Canin Maxi Adult'
        self.fields['brand'].widget.attrs['placeholder'] = 'e.g. Royal Canin'
        self.fields['pack_size'].widget.attrs['placeholder'] = 'e.g. 3 kg / 200 ml'
        self.fields['price'].widget.attrs.update({'step': '0.01', 'min': '0'})
        self.fields['stock_qty'].widget.attrs.update({'min': '0'})
        self.fields['description'].widget.attrs['placeholder'] = 'Short product description for pet owners'
        _apply_input_classes(self.fields)


class CheckoutForm(forms.Form):
    street = forms.CharField(
        label='Street / House',
        max_length=160,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'House / Flat, Street', 'autocomplete': 'street-address'}),
    )
    city = forms.CharField(
        label='City',
        max_length=80,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'City', 'autocomplete': 'address-level2'}),
    )
    state = forms.CharField(
        label='State',
        max_length=80,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'State', 'autocomplete': 'address-level1'}),
    )
    zip_code = forms.CharField(
        label='ZIP / PIN code',
        max_length=12,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '682016', 'autocomplete': 'postal-code', 'inputmode': 'numeric'}),
    )
    shipping_address = forms.CharField(required=False, widget=forms.HiddenInput())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_input_classes(self.fields)

    def clean(self):
        cleaned = super().clean()
        legacy = (cleaned.get('shipping_address') or '').strip()
        street = (cleaned.get('street') or '').strip()
        city = (cleaned.get('city') or '').strip()
        state = (cleaned.get('state') or '').strip()
        zip_code = (cleaned.get('zip_code') or '').strip()

        if legacy and not (street or city or zip_code):
            cleaned['shipping_address'] = legacy
            return cleaned

        if not street:
            self.add_error('street', 'Enter your house or street address.')
        if not city:
            self.add_error('city', 'Enter your city.')
        if not zip_code:
            self.add_error('zip_code', 'Enter your ZIP / PIN code.')

        parts = [p for p in (street, city, state) if p]
        composed = ', '.join(parts)
        if zip_code:
            composed = f'{composed} - {zip_code}' if composed else zip_code
        cleaned['shipping_address'] = composed
        return cleaned
