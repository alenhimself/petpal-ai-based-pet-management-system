from django.db import models

from accounts.models import DoctorProfile


class DoctorSlot(models.Model):
    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name='slots',
    )
    slot_date = models.DateField()
    slot_time = models.TimeField()
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['slot_date', 'slot_time']
        constraints = [
            models.UniqueConstraint(
                fields=['doctor', 'slot_date', 'slot_time'],
                name='unique_doctor_date_time_slot',
            ),
        ]

    def __str__(self):
        return f'{self.doctor} — {self.slot_date:%d %b %Y} at {self.slot_time:%I:%M %p}'


class Prescription(models.Model):
    appointment = models.OneToOneField(
        'bookings.Appointment',
        on_delete=models.CASCADE,
        related_name='prescription',
    )
    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name='prescriptions',
    )
    diagnosis = models.CharField(max_length=255)
    medications = models.TextField()
    instructions = models.TextField(blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-issued_at']

    def __str__(self):
        return f'Rx for {self.appointment.pet.name} ({self.issued_at:%d %b %Y})'
