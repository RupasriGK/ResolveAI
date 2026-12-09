
from django.test import TestCase
from django.contrib.auth import get_user_model

from .models import Ticket, TicketMessage, TicketFeedback, SLAPolicy

User = get_user_model()


class TicketModelTests(TestCase):

    def setUp(self):
        self.employee = User.objects.create_user(
            username="test_employee",
            password="Test@123",
            role="EMPLOYEE"
        )

        self.agent = User.objects.create_user(
            username="test_agent",
            password="Test@123",
            role="IT_AGENT"
        )

        self.ticket = Ticket.objects.create(
            title="Unable to connect to Wi-Fi",
            description="Wi-Fi connection is not working.",
            category="Network",
            created_by=self.employee
        )

    def test_ticket_creation(self):
        """Check whether a ticket is created successfully."""

        self.assertEqual(Ticket.objects.count(), 1)
        self.assertEqual(self.ticket.title, "Unable to connect to Wi-Fi")
        self.assertEqual(self.ticket.created_by, self.employee)

    def test_ticket_default_status(self):
        """New tickets should have OPEN status."""

        self.assertEqual(self.ticket.status, Ticket.Status.OPEN)

    def test_ticket_default_priority(self):
        """New tickets should have MEDIUM priority."""

        self.assertEqual(self.ticket.priority, Ticket.Priority.MEDIUM)

    def test_ticket_uuid_generation(self):
        """Every ticket should have a unique UUID."""

        self.assertIsNotNone(self.ticket.uuid)

        another_ticket = Ticket.objects.create(
            title="Printer issue",
            description="Printer is not responding.",
            category="Hardware",
            created_by=self.employee
        )

        self.assertNotEqual(self.ticket.uuid, another_ticket.uuid)

    def test_ticket_assignment(self):
        """A ticket can be assigned to an IT agent."""

        self.ticket.assigned_to = self.agent
        self.ticket.save()

        self.ticket.refresh_from_db()

        self.assertEqual(self.ticket.assigned_to, self.agent)

    def test_ticket_message_creation(self):
        """Messages should be associated with the correct ticket."""

        message = TicketMessage.objects.create(
            ticket=self.ticket,
            sender=self.agent,
            message="We are checking your network connection."
        )

        self.assertEqual(message.ticket, self.ticket)
        self.assertEqual(message.sender, self.agent)
        self.assertEqual(
            self.ticket.communication_messages.count(), 1
        )

    def test_ticket_feedback_creation(self):
        """Feedback should be associated with the ticket."""

        feedback = TicketFeedback.objects.create(
            ticket=self.ticket,
            employee=self.employee,
            rating=5,
            comments="Excellent support."
        )

        self.assertEqual(feedback.rating, 5)
        self.assertEqual(feedback.employee, self.employee)
        self.assertEqual(feedback.ticket, self.ticket)
