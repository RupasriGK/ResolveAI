
from django.test import TestCase
from django.contrib.auth import get_user_model
from unittest.mock import patch
from .models import Ticket, TicketMessage, TicketFeedback, SLAPolicy
from support.models import Conversation, Message
from django.test import Client

User = get_user_model()

from datetime import timedelta
from types import SimpleNamespace

from django.test import SimpleTestCase
from django.utils import timezone

from tickets.services.sla_monitor import (
    calculate_sla_status,
    get_ticket_sla_status,
)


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


from django.urls import reverse
from django.utils import timezone
from datetime import timedelta


class TicketViewTests(TestCase):

    def setUp(self):
        self.employee = User.objects.create_user(
            username="view_employee",
            password="Test@123",
            role="EMPLOYEE"
        )

        self.other_employee = User.objects.create_user(
            username="other_employee",
            password="Test@123",
            role="EMPLOYEE"
        )

        self.agent = User.objects.create_user(
            username="view_agent",
            password="Test@123",
            role="IT_AGENT"
        )

        self.ticket = Ticket.objects.create(
            title="Network connection issue",
            description="Unable to connect to office network.",
            category="Network",
            priority=Ticket.Priority.HIGH,
            created_by=self.employee
        )

    def test_employee_can_create_ticket(self):
        """Employee should be able to create a ticket."""

        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "dashboard:create_ticket",
                kwargs={"user_uuid": self.employee.id}
            ),
            {
                "title": "Laptop is not starting",
                "description": "My laptop does not turn on.",
                "category": "Hardware",
                "priority": "HIGH",
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Ticket.objects.filter(
                title="Laptop is not starting",
                created_by=self.employee
            ).exists()
        )

    def test_employee_cannot_create_ticket_for_another_user(self):
        """Employee must not access another employee's create-ticket URL."""

        self.client.force_login(self.employee)

        response = self.client.get(
            reverse(
                "dashboard:create_ticket",
                kwargs={"user_uuid": self.other_employee.id}
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_employee_can_view_own_tickets(self):
        """Employee should see their own tickets."""

        self.client.force_login(self.employee)

        response = self.client.get(
            reverse(
                "dashboard:my_tickets",
                kwargs={"user_uuid": self.employee.id}
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.ticket.title)

    def test_employee_cannot_view_another_employee_tickets(self):
        """Employee must not access another employee's ticket list."""

        self.client.force_login(self.employee)

        response = self.client.get(
            reverse(
                "dashboard:my_tickets",
                kwargs={"user_uuid": self.other_employee.id}
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_employee_cannot_view_another_employee_ticket_detail(self):
        """Employee must not access another employee's ticket details."""

        self.client.force_login(self.other_employee)

        response = self.client.get(
            reverse(
                "dashboard:ticket_detail",
                kwargs={
                    "user_uuid": self.other_employee.id,
                    "ticket_uuid": self.ticket.uuid,
                }
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_agent_can_assign_unassigned_ticket(self):
        """IT Agent should be able to claim an unassigned ticket."""

        self.client.force_login(self.agent)

        response = self.client.post(
            reverse(
                "tickets:assign_ticket_to_self",
                kwargs={"ticket_uuid": self.ticket.uuid}
            )
        )

        self.assertEqual(response.status_code, 302)

        self.ticket.refresh_from_db()

        self.assertEqual(self.ticket.assigned_to, self.agent)
        self.assertEqual(
            self.ticket.status,
            Ticket.Status.IN_PROGRESS
        )

    def test_agent_can_resolve_assigned_ticket(self):
        """Assigned IT Agent should be able to resolve a ticket."""

        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.IN_PROGRESS
        self.ticket.save()

        self.client.force_login(self.agent)

        response = self.client.post(
            reverse(
                "tickets:resolve_ticket",
                kwargs={"ticket_uuid": self.ticket.uuid}
            ),
            {
                "resolution_notes": "Network adapter restarted and connection restored."
            }
        )

        self.assertEqual(response.status_code, 302)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.status,
            Ticket.Status.RESOLVED
        )

        self.assertTrue(self.ticket.resolved_at)
        self.assertEqual(
            self.ticket.resolution_notes,
            "Network adapter restarted and connection restored."
        )

    def test_agent_cannot_resolve_another_agents_ticket(self):
        """IT Agent must not resolve a ticket assigned to another agent."""

        another_agent = User.objects.create_user(
            username="another_agent",
            password="Test@123",
            role="IT_AGENT"
        )

        self.ticket.assigned_to = another_agent
        self.ticket.status = Ticket.Status.IN_PROGRESS
        self.ticket.save()

        self.client.force_login(self.agent)

        response = self.client.post(
            reverse(
                "tickets:resolve_ticket",
                kwargs={"ticket_uuid": self.ticket.uuid}
            ),
            {
                "resolution_notes": "Attempted unauthorized resolution."
            }
        )

        self.assertEqual(response.status_code, 404)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.status,
            Ticket.Status.IN_PROGRESS
        )

        self.assertEqual(
            self.ticket.status,
            Ticket.Status.IN_PROGRESS
        )

    def test_ticket_creation_assigns_correct_sla_policy(self):
        policy = SLAPolicy.objects.create(
            priority=Ticket.Priority.HIGH,
            response_time_minutes=30,
            resolution_time_minutes=480,
            is_active=True
        )

        fixed_now = timezone.now()

        self.client.force_login(self.employee)

        with patch("tickets.views.timezone.now", return_value=fixed_now):
            response = self.client.post(
                reverse(
                    "dashboard:create_ticket",
                    kwargs={"user_uuid": self.employee.id}
                ),
                {
                    "title": "New VPN issue",
                    "description": "VPN is not connecting.",
                    "category": "Network",
                    "priority": "HIGH",
                }
            )

        self.assertEqual(response.status_code, 302)

        ticket = Ticket.objects.get(title="New VPN issue")

        self.assertEqual(ticket.sla_policy, policy)
        self.assertEqual(
            ticket.response_deadline,
            fixed_now + timedelta(minutes=30)
        )
        self.assertEqual(
            ticket.resolution_deadline,
            fixed_now + timedelta(minutes=480)
        )

    def test_ticket_creation_without_sla_policy(self):
        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "dashboard:create_ticket",
                kwargs={"user_uuid": self.employee.id}
            ),
            {
                "title": "Printer issue without SLA",
                "description": "Printer is not responding.",
                "category": "Hardware",
                "priority": "LOW",
            }
        )

        self.assertEqual(response.status_code, 302)

        ticket = Ticket.objects.get(
            title="Printer issue without SLA"
        )

        self.assertIsNone(ticket.sla_policy)
        self.assertIsNone(ticket.response_deadline)
        self.assertIsNone(ticket.resolution_deadline)

    def test_ticket_creation_ignores_inactive_sla_policy(self):
        SLAPolicy.objects.create(
            priority=Ticket.Priority.HIGH,
            response_time_minutes=30,
            resolution_time_minutes=480,
            is_active=False
        )

        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "dashboard:create_ticket",
                kwargs={"user_uuid": self.employee.id}
            ),
            {
                "title": "VPN issue without active SLA",
                "description": "VPN connection failed.",
                "category": "Network",
                "priority": "HIGH",
            }
        )

        self.assertEqual(response.status_code, 302)

        ticket = Ticket.objects.get(
            title="VPN issue without active SLA"
        )

        self.assertIsNone(ticket.sla_policy)
        self.assertIsNone(ticket.response_deadline)
        self.assertIsNone(ticket.resolution_deadline)



    def test_employee_can_send_message_on_own_ticket(self):
        """Employee can send a message on their own ticket."""

        self.client.force_login(self.employee)
        response = self.client.post(
            reverse(
                "tickets:send_ticket_message",
                kwargs={"ticket_uuid": self.ticket.uuid}
            ),
            {
                "message": "I am still facing this network issue."
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            TicketMessage.objects.filter(
                ticket=self.ticket,
                sender=self.employee,
                message="I am still facing this network issue."
            ).exists()
        )

    def test_assigned_agent_can_send_message(self):
        """Assigned IT agent can reply to a ticket."""

        self.ticket.assigned_to = self.agent
        self.ticket.status = Ticket.Status.IN_PROGRESS
        self.ticket.save()

        self.client.force_login(self.agent)

        response = self.client.post(
            reverse(
                "tickets:send_ticket_message",
                kwargs={"ticket_uuid": self.ticket.uuid}
            ),
            {
                "message": "We are checking your network connection."
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            TicketMessage.objects.filter(
                ticket=self.ticket,
                sender=self.agent
            ).exists()
        )

        self.ticket.refresh_from_db()

        self.assertIsNotNone(self.ticket.first_response_at)

    def test_unassigned_agent_cannot_send_message(self):
        """An agent who is not assigned cannot message the ticket."""

        self.client.force_login(self.agent)

        response = self.client.post(
            reverse(
                "tickets:send_ticket_message",
                kwargs={"ticket_uuid": self.ticket.uuid}
            ),
            {
                "message": "Unauthorized message."
            }
        )

        self.assertEqual(response.status_code, 404)

        self.assertFalse(
            TicketMessage.objects.filter(
                ticket=self.ticket,
                sender=self.agent
            ).exists()
        )

    def test_resolved_ticket_rejects_new_messages(self):
        """Resolved tickets must not accept new messages."""

        self.ticket.status = Ticket.Status.RESOLVED
        self.ticket.save()

        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "tickets:send_ticket_message",
                kwargs={"ticket_uuid": self.ticket.uuid}
            ),
            {
                "message": "Can I send another message?"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            TicketMessage.objects.filter(
                ticket=self.ticket
            ).exists()
        )

    def test_empty_ticket_message_is_rejected(self):
        """Empty messages must not be saved."""

        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "tickets:send_ticket_message",
                kwargs={"ticket_uuid": self.ticket.uuid}
            ),
            {
                "message": "   "
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            TicketMessage.objects.filter(
                ticket=self.ticket
            ).exists()
        )

    
    def test_employee_can_escalate_ai_conversation(self):
        """Employee can convert an active AI conversation into a ticket."""

        conversation = Conversation.objects.create(
            employee=self.employee,
            title="Internet connectivity problem"
        )

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.EMPLOYEE,
            content="My office internet is not working."
        )

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.AI,
            content="Please check your network connection."
        )

        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "dashboard:escalate_conversation",
                kwargs={"conversation_id": conversation.id}
            )
        )

        self.assertEqual(response.status_code, 302)

        conversation.refresh_from_db()

        self.assertEqual(
            conversation.status,
            Conversation.Status.ESCALATED
        )

        self.assertIsNotNone(conversation.ticket)

        self.assertTrue(
            Ticket.objects.filter(
                created_by=self.employee,
                title="Internet connectivity problem"
            ).exists()
        )

    def test_escalated_ticket_contains_conversation_transcript(self):
        """Created ticket should contain the original conversation transcript."""

        conversation = Conversation.objects.create(
            employee=self.employee,
            title="Email login problem"
        )

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.EMPLOYEE,
            content="I cannot log in to my email."
        )

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.AI,
            content="Please verify your email credentials."
        )

        self.client.force_login(self.employee)

        self.client.post(
            reverse(
                "dashboard:escalate_conversation",
                kwargs={"conversation_id": conversation.id}
            )
        )

        conversation.refresh_from_db()
        ticket = conversation.ticket

        self.assertIn(
            "I cannot log in to my email.",
            ticket.description
        )

        self.assertIn(
            "Please verify your email credentials.",
            ticket.description
        )

        self.assertIn("Employee:", ticket.description)
        self.assertIn("ITResolve AI:", ticket.description)

    def test_duplicate_escalation_does_not_create_another_ticket(self):
        """Escalating the same conversation twice must not duplicate tickets."""

        conversation = Conversation.objects.create(
            employee=self.employee,
            title="Printer problem"
        )

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.EMPLOYEE,
            content="My printer is not responding."
        )

        self.client.force_login(self.employee)

        escalation_url = reverse(
            "dashboard:escalate_conversation",
            kwargs={"conversation_id": conversation.id}
        )

        first_response = self.client.post(escalation_url)

        conversation.refresh_from_db()
        original_ticket_id = conversation.ticket_id

        second_response = self.client.post(escalation_url)

        conversation.refresh_from_db()

        self.assertEqual(first_response.status_code, 302)
        self.assertEqual(second_response.status_code, 302)

        self.assertEqual(
            conversation.ticket_id,
            original_ticket_id
        )

        self.assertEqual(
            Ticket.objects.filter(
                created_by=self.employee,
                title="Printer problem"
            ).count(),
            1
        )

    def test_employee_cannot_escalate_another_employees_conversation(self):
        """Employee cannot escalate a conversation belonging to another user."""

        conversation = Conversation.objects.create(
            employee=self.other_employee,
            title="Private conversation"
        )

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.EMPLOYEE,
            content="This is another employee's conversation."
        )

        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "dashboard:escalate_conversation",
                kwargs={"conversation_id": conversation.id}
            )
        )

        self.assertEqual(response.status_code, 404)

        self.assertFalse(Ticket.objects.filter(
            created_by=self.other_employee
        ).exists())

    def test_conversation_without_employee_message_cannot_be_escalated(self):
        """Conversation without an employee message cannot create a ticket."""

        conversation = Conversation.objects.create(
            employee=self.employee,
            title="Empty conversation"
        )

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.AI,
            content="How can I help you?"
        )

        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "dashboard:escalate_conversation",
                kwargs={"conversation_id": conversation.id}
            )
        )

        self.assertEqual(response.status_code, 302)

        conversation.refresh_from_db()

        self.assertIsNone(conversation.ticket)
        self.assertEqual(
            conversation.status,
            Conversation.Status.ACTIVE
        )

        self.assertFalse(
            Ticket.objects.filter(
                created_by=self.employee,
                title="Empty conversation"
            ).exists()
        )



class SLAMonitorTests(SimpleTestCase):

    def setUp(self):
        self.now = timezone.now()

        self.sla_policy = SimpleNamespace(
            response_time_minutes=30,
            resolution_time_minutes=120,
        )

        self.ticket = SimpleNamespace(
            sla_policy=self.sla_policy,
            response_deadline=self.now + timedelta(minutes=30),
            first_response_at=None,
            resolution_deadline=self.now + timedelta(minutes=120),
            resolved_at=None,
        )

    def test_sla_not_configured(self):
        self.ticket.sla_policy = None

        result = calculate_sla_status(self.ticket, "response")

        self.assertEqual(result, "NOT_CONFIGURED")

    def test_response_sla_on_track(self):
        self.ticket.response_deadline = self.now + timedelta(minutes=20)

        result = calculate_sla_status(self.ticket, "response")

        self.assertEqual(result, "ON_TRACK")

    def test_response_sla_at_risk(self):
        # 25% of 30 minutes = 7.5 minutes
        self.ticket.response_deadline = self.now + timedelta(minutes=5)

        result = calculate_sla_status(self.ticket, "response")

        self.assertEqual(result, "AT_RISK")

    def test_response_sla_breached(self):
        self.ticket.response_deadline = self.now - timedelta(minutes=5)

        result = calculate_sla_status(self.ticket, "response")

        self.assertEqual(result, "BREACHED")

    def test_response_sla_met(self):
        self.ticket.first_response_at = self.now - timedelta(minutes=5)
        self.ticket.response_deadline = self.now + timedelta(minutes=10)

        result = calculate_sla_status(self.ticket, "response")

        self.assertEqual(result, "MET")

    def test_response_sla_breached_when_completed_late(self):
        self.ticket.response_deadline = self.now - timedelta(minutes=10)
        self.ticket.first_response_at = self.now

        result = calculate_sla_status(self.ticket, "response")

        self.assertEqual(result, "BREACHED")

    def test_resolution_sla_met(self):
        self.ticket.resolved_at = self.now - timedelta(minutes=30)
        self.ticket.resolution_deadline = self.now + timedelta(minutes=30)

        result = calculate_sla_status(self.ticket, "resolution")

        self.assertEqual(result, "MET")

    def test_invalid_sla_type(self):
        with self.assertRaises(ValueError):
            calculate_sla_status(self.ticket, "invalid")

    def test_get_ticket_sla_status(self):
        result = get_ticket_sla_status(self.ticket)

        self.assertIn("response_status", result)
        self.assertIn("resolution_status", result)
        self.assertEqual(result["response_status"], "ON_TRACK")
        self.assertEqual(result["resolution_status"], "ON_TRACK")


























class TicketCreationSLATests(TestCase):

    def setUp(self):
        self.client = Client()

        self.employee = User.objects.create_user(
            username="sla_employee",
            password="testpass123",
            role=User.Role.EMPLOYEE
        )

    def test_ticket_creation_assigns_correct_sla_policy(self):
        policy = SLAPolicy.objects.create(
            priority=Ticket.Priority.HIGH,
            response_time_minutes=30,
            resolution_time_minutes=480,
            is_active=True
        )

        fixed_now = timezone.now()

        self.client.force_login(self.employee)

        with patch("tickets.views.timezone.now", return_value=fixed_now):
            response = self.client.post(
                reverse(
                    "dashboard:create_ticket",
                    kwargs={"user_uuid": self.employee.id}
                ),
                {
                    "title": "New VPN issue",
                    "description": "VPN is not connecting.",
                    "category": "Network",
                    "priority": "HIGH",
                }
            )

        self.assertEqual(response.status_code, 302)

        ticket = Ticket.objects.get(title="New VPN issue")

        self.assertEqual(ticket.sla_policy, policy)
        self.assertEqual(
            ticket.response_deadline,
            fixed_now + timedelta(minutes=30)
        )
        self.assertEqual(
            ticket.resolution_deadline,
            fixed_now + timedelta(minutes=480)
        )

    def test_ticket_creation_without_sla_policy(self):
        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "dashboard:create_ticket",
                kwargs={"user_uuid": self.employee.id}
            ),
            {
                "title": "Printer issue without SLA",
                "description": "Printer is not responding.",
                "category": "Hardware",
                "priority": "LOW",
            }
        )

        self.assertEqual(response.status_code, 302)

        ticket = Ticket.objects.get(
            title="Printer issue without SLA"
        )

        self.assertIsNone(ticket.sla_policy)
        self.assertIsNone(ticket.response_deadline)
        self.assertIsNone(ticket.resolution_deadline)

    def test_ticket_creation_ignores_inactive_sla_policy(self):
        SLAPolicy.objects.create(
            priority=Ticket.Priority.HIGH,
            response_time_minutes=30,
            resolution_time_minutes=480,
            is_active=False
        )

        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                "dashboard:create_ticket",
                kwargs={"user_uuid": self.employee.id}
            ),
            {
                "title": "VPN issue without active SLA",
                "description": "VPN connection failed.",
                "category": "Network",
                "priority": "HIGH",
            }
        )

        self.assertEqual(response.status_code, 302)

        ticket = Ticket.objects.get(
            title="VPN issue without active SLA"
        )

        self.assertIsNone(ticket.sla_policy)
        self.assertIsNone(ticket.response_deadline)
        self.assertIsNone(ticket.resolution_deadline)
