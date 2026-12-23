from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import DoctorProfile, OwnerProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'is_approved', 'is_active', 'date_joined')
    list_filter = ('role', 'is_approved', 'is_active')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Petpal Role & Approval', {'fields': ('role', 'is_approved')}),
    )


@admin.register(OwnerProfile)
class OwnerProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user', 'phone', 'created_at')
    search_fields = ('full_name', 'user__username', 'user__email', 'phone')


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user', 'specialization', 'consultation_fee', 'is_approved', 'created_at')
    list_filter = ('is_approved', 'specialization')
    search_fields = ('full_name', 'user__username', 'user__email', 'specialization')
