from django.contrib import admin
from .models import BathStatus, BathStateLog


@admin.register(BathStatus)
class BathStatusAdmin(admin.ModelAdmin):
    list_display = ["state", "get_state_display", "updated_at"]
    list_filter = ["state", "updated_at"]
    readonly_fields = ["updated_at"]


@admin.register(BathStateLog)
class BathStateLogAdmin(admin.ModelAdmin):
    list_display = ["from_state", "to_state", "timestamp", "duration_seconds"]
    list_filter = ["from_state", "to_state", "timestamp"]
    readonly_fields = ["timestamp"]
    ordering = ["-timestamp"]
