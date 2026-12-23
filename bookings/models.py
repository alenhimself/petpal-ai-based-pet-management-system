import uuid

from django.db import models
from django.db.models import Q

from accounts.models import DoctorProfile, OwnerProfile
from pets.models import Pet


class Appointment(models.Model):
    class ServiceType(models.TextChoices):
        CONSULTATION = 'consultation', 'General Consultation'
        VACCINATION = 'vaccination', 'Vaccination Visit'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        CONFIRMED = 'confirmed', 'Confirmed'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    owner = models.ForeignKey(
        OwnerProfile,
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    pet = models.ForeignKey(
        Pet,
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name='appointments',
    )
    slot = models.ForeignKey(
        'doctors.DoctorSlot',
        on_delete=models.PROTECT,
        related_name='appointments',
    )
    booking_code = models.CharField(max_length=24, unique=True, editable=False)
    service_type = models.CharField(
        max_length=20,
        choices=ServiceType.choices,
        default=ServiceType.CONSULTATION,
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )
    fee = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['slot__slot_date', 'slot__slot_time']
        constraints = [
            models.UniqueConstraint(
                fields=['slot'],
                condition=~Q(status='cancelled'),
                name='unique_active_slot_booking',
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.booking_code:
            self.booking_code = f'APT-{uuid.uuid4().hex[:7].upper()}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.booking_code} — {self.pet.name} with {self.doctor}'
