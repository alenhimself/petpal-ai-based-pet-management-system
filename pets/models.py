from django.db import models

from accounts.models import OwnerProfile


class Pet(models.Model):
    class Species(models.TextChoices):
        DOG = 'dog', 'Dog'
        CAT = 'cat', 'Cat'

    class Gender(models.TextChoices):
        MALE = 'male', 'Male'
        FEMALE = 'female', 'Female'
        UNKNOWN = 'unknown', 'Not specified'

    owner = models.ForeignKey(
        OwnerProfile,
        on_delete=models.CASCADE,
        related_name='pets',
    )
    name = models.CharField(max_length=80)
    species = models.CharField(
        max_length=10,
        choices=Species.choices,
        default=Species.DOG,
    )
    breed = models.CharField(
        max_length=100,
        blank=True,
        help_text='Leave blank if unsure — AI Breed Detector is coming soon.',
    )
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        default=Gender.UNKNOWN,
    )
    weight_kg = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )
    photo = models.ImageField(upload_to='pets/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        breed_label = self.breed or 'Breed pending (AI detector coming soon)'
        return f'{self.name} ({self.get_species_display()} · {breed_label})'
