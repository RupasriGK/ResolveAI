
from django.conf import settings
from django.db import models


class ActivityLog(models.Model):

    class Category(models.TextChoices):
        AUTHENTICATION = "AUTHENTICATION", "Authentication"
        USER_MANAGEMENT = "USER_MANAGEMENT", "User Management"
        TICKET_MANAGEMENT = "TICKET_MANAGEMENT", "Ticket Management"
        SYSTEM = "SYSTEM", "System"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs"
    )

    category = models.CharField(
        max_length=30,
        choices=Category.choices
    )

    action = models.CharField(max_length=100)

    description = models.TextField()

    target_type = models.CharField(
        max_length=50,
        blank=True
    )

    target_id = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Activity Log"
        verbose_name_plural = "Activity Logs"

    def __str__(self):
        username = self.user.username if self.user else "System"
        return f"{username} - {self.action}"
