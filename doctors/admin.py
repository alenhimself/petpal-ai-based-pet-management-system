from django.contrib import admin

from .models import DoctorSlot, Prescription


@admin.register(DoctorSlot)
class DoctorSlotAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'slot_date', 'slot_time', 'is_available')
    list_filter = ('is_available', 'slot_date')


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ('appointment', 'doctor', 'diagnosis', 'issued_at')
