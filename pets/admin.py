from django.contrib import admin

from .models import Pet


@admin.register(Pet)
class PetAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'species', 'breed', 'gender', 'weight_kg', 'created_at')
    list_filter = ('species', 'gender')
    search_fields = ('name', 'breed', 'owner__full_name')
