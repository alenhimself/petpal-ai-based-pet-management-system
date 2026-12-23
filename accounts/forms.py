import re

from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from pets.models import Pet

from .models import DoctorProfile, OwnerProfile, User


def _apply_input_classes(fields):
    for field in fields.values():
        if isinstance(field.widget, forms.HiddenInput):
            continue
        css = 'pp-input'
        if isinstance(field.widget, forms.Textarea):
            field.widget.attrs['rows'] = 2
        field.widget.attrs['class'] = f'{field.widget.attrs.get("class", "")} {css}'.strip()


def _generate_unique_username(email):
    local = (email.split('@', 1)[0] if '@' in email else email).lower()
    base = re.sub(r'[^a-z0-9_]+', '', local)[:24] or 'petpal'
    candidate = base
    counter = 2
    while User.objects.filter(username__iexact=candidate).exists():
        candidate = f'{base[:20]}_{counter}'
        counter += 1
    return candidate


class LoginForm(forms.Form):
    identifier = forms.CharField(
        label='Email',
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'you@example.com', 'autocomplete': 'email'}),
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
                raise forms.ValidationError('Invalid email or password.')
            if not user.is_active:
                raise forms.ValidationError('This account is currently inactive.')
            self.user_cache = user

        return cleaned

    def get_user(self):
        return self.user_cache


class OwnerRegistrationForm(UserCreationForm):
    full_name = forms.CharField(max_length=120, widget=forms.TextInput(attrs={'placeholder': 'Full name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'you@example.com', 'autocomplete': 'email'}))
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
    pet_name = forms.CharField(
        label='Pet name (optional)',
        max_length=80,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Milo'}),
    )
    pet_species = forms.ChoiceField(
        label='Species',
        choices=Pet.Species.choices,
        required=False,
        initial=Pet.Species.DOG,
    )
    pet_breed = forms.CharField(
        label='Breed (optional)',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Unsure? Leave blank (AI detector coming soon)'}),
    )
    address = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = User
        fields = ('full_name', 'email', 'phone')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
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
        user.username = _generate_unique_username(user.email)
        user.role = User.Role.OWNER
        user.is_approved = True
        if commit:
            user.save()
            profile = OwnerProfile.objects.create(
                user=user,
                full_name=self.cleaned_data['full_name'].strip(),
                phone=self.cleaned_data.get('phone', '').strip(),
                address=self._composed_address(),
            )
            pet_name = (self.cleaned_data.get('pet_name') or '').strip()
            if pet_name:
                Pet.objects.create(
                    owner=profile,
                    name=pet_name,
                    species=self.cleaned_data.get('pet_species') or Pet.Species.DOG,
                    breed=(self.cleaned_data.get('pet_breed') or '').strip(),
                )
        return user


class DoctorRegistrationForm(UserCreationForm):
    full_name = forms.CharField(max_length=120, widget=forms.TextInput(attrs={'placeholder': 'Dr. Full Name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'doctor@clinic.com', 'autocomplete': 'email'}))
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
        fields = ('full_name', 'email', 'specialization', 'phone', 'consultation_fee')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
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
        user.username = _generate_unique_username(user.email)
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


class OwnerProfileForm(forms.Form):
    full_name = forms.CharField(max_length=120, widget=forms.TextInput(attrs={'placeholder': 'Full name'}))
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'placeholder': '+91 98765 43210'}))
    street = forms.CharField(
        label='Street / House',
        max_length=160,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'House / Flat, Street'}),
    )
    city = forms.CharField(max_length=80, required=False, widget=forms.TextInput(attrs={'placeholder': 'City'}))
    state = forms.CharField(max_length=80, required=False, widget=forms.TextInput(attrs={'placeholder': 'State'}))
    zip_code = forms.CharField(
        label='ZIP / PIN code',
        max_length=12,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '682016', 'inputmode': 'numeric'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_input_classes(self.fields)

    def composed_address(self):
        street = self.cleaned_data.get('street', '').strip()
        city = self.cleaned_data.get('city', '').strip()
        state = self.cleaned_data.get('state', '').strip()
        zip_code = self.cleaned_data.get('zip_code', '').strip()
        parts = [p for p in (street, city, state) if p]
        base = ', '.join(parts)
        if zip_code:
            base = f'{base} - {zip_code}' if base else zip_code
        return base
