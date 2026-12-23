from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('booking_code', 'pet', 'owner', 'doctor', 'slot', 'service_type', 'status', 'fee')
    list_filter = ('status', 'service_type')
    search_fields = ('booking_code', 'pet__name', 'owner__full_name', 'doctor__full_name')
