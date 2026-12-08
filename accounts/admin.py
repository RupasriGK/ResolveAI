
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        ("Additional Information", {
            "fields": ("role", "department", "phone_number")
        }),
    )

    readonly_fields = ("id",)

    list_display = (
        "id",
        "username",
        "email",
        "role",
        "department",
        "is_active",
    )

    list_filter = (
        "role",
        "department",
        "is_active",
    )

    search_fields = (
        "id",
        "username",
        "email",
    )


from django.contrib import admin
from .models import User, EmployeeNotificationPreference


@admin.register(EmployeeNotificationPreference)
class EmployeeNotificationPreferenceAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "ticket_updates",
        "agent_replies",
        "ticket_resolutions",
        "updated_at",
    )

    list_filter = (
        "ticket_updates",
        "agent_replies",
        "ticket_resolutions",
    )

    search_fields = (
        "user__username",
        "user__email",
    )

    readonly_fields = (
        "updated_at",
    )

    ordering = ("-updated_at",)