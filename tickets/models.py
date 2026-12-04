
import uuid

from django.conf import settings
from django.db import models


class Ticket(models.Model):

    # Public ticket reference
    uuid = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        RESOLVED = "RESOLVED", "Resolved"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    title = models.CharField(max_length=200)

    description = models.TextField()

    category = models.CharField(max_length=100)

    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN
    )

    # Employee who reported the issue
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_tickets"
    )

    # IT agent assigned to the ticket
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tickets"
    )

    # Ticket resolution information
    resolution_notes = models.TextField(
        blank=True,
        default=""
    )

    resolved_at = models.DateTimeField(
        null=True,
        blank=True
    )

        # SLA policy assigned to this ticket
    sla_policy = models.ForeignKey(
        "SLAPolicy",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets"
    )

    # SLA deadlines
    response_deadline = models.DateTimeField(
        null=True,
        blank=True
    )

    resolution_deadline = models.DateTimeField(
        null=True,
        blank=True
    )

    # Actual first response time from IT agent
    first_response_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.status}"


class TicketMessage(models.Model):

    # Public message reference
    uuid = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    # Ticket associated with this message
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="communication_messages"
    )

    # User who sent the message
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ticket_messages"
    )

    # Message content
    message = models.TextField()

    # Message creation time
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Message from {self.sender} - Ticket {self.ticket.uuid}"



class TicketFeedback(models.Model):

    class Rating(models.IntegerChoices):
        VERY_POOR = 1, "Very Poor"
        POOR = 2, "Poor"
        AVERAGE = 3, "Average"
        GOOD = 4, "Good"
        EXCELLENT = 5, "Excellent"

    ticket = models.OneToOneField(
        Ticket,
        on_delete=models.CASCADE,
        related_name="feedback"
    )

    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ticket_feedback"
    )

    rating = models.PositiveSmallIntegerField(
        choices=Rating.choices
    )

    comments = models.TextField(
        blank=True,
        default=""
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Ticket Feedback"
        verbose_name_plural = "Ticket Feedback"

    def __str__(self):
        return f"{self.employee.username} - {self.ticket.uuid} - {self.rating}/5"



class SLAPolicy(models.Model):

    priority = models.CharField(
        max_length=20,
        choices=Ticket.Priority.choices,
        unique=True
    )

    response_time_minutes = models.PositiveIntegerField()

    resolution_time_minutes = models.PositiveIntegerField()

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["priority"]
        verbose_name = "SLA Policy"
        verbose_name_plural = "SLA Policies"

    def __str__(self):
        return f"{self.priority} SLA Policy"