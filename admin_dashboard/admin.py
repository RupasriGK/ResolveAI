
from django.contrib import admin
from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "category",
        "action",
        "target_type",
        "target_id",
        "created_at",
    )

    list_filter = (
        "category",
        "created_at",
    )

    search_fields = (
        "user__username",
        "action",
        "description",
        "target_type",
        "target_id",
    )

    readonly_fields = (
        "user",
        "category",
        "action",
        "description",
        "target_type",
        "target_id",
        "created_at",
    )

    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
