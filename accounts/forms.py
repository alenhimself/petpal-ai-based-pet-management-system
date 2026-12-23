from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import DoctorProfile, OwnerProfile, User


def _apply_input_classes(fields):
    for field in fields.values():
        css = 'pp-input'
        if isinstance(field.widget, forms.Textarea):
            field.widget.attrs['rows'] = 2
        field.widget.attrs['class'] = f'{field.widget.attrs.get("class", "")} {css}'.strip()


class LoginForm(forms.Form):
    identifier = forms.CharField(
        label='Email or username',
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'you@example.com or username', 'autocomplete': 'username'}),
    )
    password = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter your password', 'autocomplete': 'current-password'}),
    )

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user_cache = None
        _apply_input_classes(self.fields)

    def clean(self):
        cleaned = super().clean()
        identifier = (cleaned.get('identifier') or '').strip()
        password = cleaned.get('password')

        if identifier and password:
            username = identifier
            if '@' in identifier:
                matched = User.objects.filter(email__iexact=identifier).first()
                if matched:
                    username = matched.username

            user = authenticate(self.request, username=username, password=password)
            if user is None:
                raise forms.ValidationError('Invalid email/username or password.')
            if not user.is_active:
                raise forms.ValidationError('This account is currently inactive.')
            self.user_cache = user

        return cleaned

    def get_user(self):
        return self.user_cache


class OwnerRegistrationForm(UserCreationForm):
    full_name = forms.CharField(max_length=120, widget=forms.TextInput(attrs={'placeholder': 'Full name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'you@example.com'}))
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'placeholder': '+91 98765 43210'}))
    street = forms.CharField(
        label='Street / House',
        max_length=160,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'House / Flat, Street', 'autocomplete': 'street-address'}),
    )
    city = forms.CharField(
        max_length=80,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'City', 'autocomplete': 'address-level2'}),
    )
    state = forms.CharField(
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
    address = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = User
        fields = ('username', 'full_name', 'email', 'phone')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'
        self.fields['password1'].widget.attrs['placeholder'] = 'Create a password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Confirm password'
        _apply_input_classes(self.fields)

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def _composed_address(self):
        street = self.cleaned_data.get('street', '').strip()
        city = self.cleaned_data.get('city', '').strip()
        state = self.cleaned_data.get('state', '').strip()
        zip_code = self.cleaned_data.get('zip_code', '').strip()
        parts = [p for p in (street, city, state) if p]
        base = ', '.join(parts)
        if zip_code:
            base = f'{base} - {zip_code}' if base else zip_code
        return base or self.cleaned_data.get('address', '').strip()

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = User.Role.OWNER
        user.is_approved = True
        if commit:
            user.save()
            OwnerProfile.objects.create(
                user=user,
                full_name=self.cleaned_data['full_name'].strip(),
                phone=self.cleaned_data.get('phone', '').strip(),
                address=self._composed_address(),
            )
        return user


class DoctorRegistrationForm(UserCreationForm):
    full_name = forms.CharField(max_length=120, widget=forms.TextInput(attrs={'placeholder': 'Dr. Full Name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'doctor@clinic.com'}))
    specialization = forms.CharField(
        max_length=120,
        initial='General Veterinary Care',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Small Animal Medicine'}),
    )
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'placeholder': '+91 98765 43210'}))
    consultation_fee = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
        initial='500.00',
        widget=forms.NumberInput(attrs={'step': '0.01', 'placeholder': '500.00'}),
    )

    class Meta:
        model = User
        fields = ('username', 'full_name', 'email', 'specialization', 'phone', 'consultation_fee')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'
        self.fields['password1'].widget.attrs['placeholder'] = 'Create a password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Confirm password'
        _apply_input_classes(self.fields)

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = User.Role.DOCTOR
        user.is_approved = False
        if commit:
            user.save()
            DoctorProfile.objects.create(
                user=user,
                full_name=self.cleaned_data['full_name'].strip(),
                specialization=self.cleaned_data['specialization'].strip(),
                phone=self.cleaned_data.get('phone', '').strip(),
                consultation_fee=self.cleaned_data['consultation_fee'],
                is_approved=False,
            )
        return user
