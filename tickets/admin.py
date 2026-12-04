
from django.contrib import admin
from .models import Ticket, TicketMessage, TicketFeedback, SLAPolicy


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "uuid",
        "title",
        "category",
        "priority",
        "status",
        "created_by",
        "assigned_to",
        "created_at",
        "resolved_at",
    )

    list_filter = (
        "status",
        "priority",
        "category",
        "created_at",
        "resolved_at",
    )

    search_fields = (
        "id",
        "uuid",
        "title",
        "description",
        "resolution_notes",
        "created_by__username",
        "assigned_to__username",
    )

    readonly_fields = (
        "id",
        "uuid",
        "created_at",
        "updated_at",
        "resolved_at",
    )

    fieldsets = (
        ("Ticket Information", {
            "fields": (
                "uuid",
                "title",
                "description",
                "category",
                "priority",
                "status",
            )
        }),
        ("Assignment", {
            "fields": (
                "created_by",
                "assigned_to",
            )
        }),
        ("Resolution", {
            "fields": (
                "resolution_notes",
                "resolved_at",
            )
        }),
        ("Timestamps", {
            "fields": (
                "created_at",
                "updated_at",
            )
        }),
    )

    ordering = ("-created_at",)

    list_per_page = 20


@admin.register(TicketMessage)
class TicketMessageAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "uuid",
        "ticket",
        "sender",
        "short_message",
        "created_at",
    )

    list_filter = (
        "created_at",
    )

    search_fields = (
        "uuid",
        "message",
        "sender__username",
        "ticket__title",
        "ticket__uuid",
    )

    readonly_fields = (
        "uuid",
        "created_at",
    )

    fieldsets = (
        ("Message Information", {
            "fields": (
                "uuid",
                "ticket",
                "sender",
                "message",
            )
        }),
        ("Timestamp", {
            "fields": (
                "created_at",
            )
        }),
    )

    ordering = ("-created_at",)

    list_per_page = 20

    @admin.display(description="Message")
    def short_message(self, obj):
        return obj.message[:75] + "..." if len(obj.message) > 75 else obj.message



@admin.register(TicketFeedback)
class TicketFeedbackAdmin(admin.ModelAdmin):
    list_display = (
        "ticket",
        "employee",
        "rating",
        "created_at",
    )
    list_filter = ("rating", "created_at")
    search_fields = (
        "employee__username",
        "ticket__title",
        "comments",
    )
    readonly_fields = ("created_at",)



@admin.register(SLAPolicy)
class SLAPolicyAdmin(admin.ModelAdmin):

    list_display = (
        "priority",
        "response_time_minutes",
        "resolution_time_minutes",
        "is_active",
        "created_at",
    )

    list_filter = (
        "priority",
        "is_active",
    )

    search_fields = (
        "priority",
    )

    list_editable = (
        "response_time_minutes",
        "resolution_time_minutes",
        "is_active",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "priority",
    )
