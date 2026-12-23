from django import forms

from .models import Product


def _apply_input_classes(fields):
    for field in fields.values():
        if isinstance(field.widget, forms.CheckboxInput):
            field.widget.attrs['class'] = 'form-check-input'
            continue
        if isinstance(field.widget, forms.Textarea):
            field.widget.attrs.setdefault('rows', 2)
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
    shipping_address = forms.CharField(
        label='Delivery Address',
        required=True,
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'House / flat, street, city, PIN code'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_input_classes(self.fields)
