
import json

from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from support.models import Conversation, Message

User = get_user_model()


class SupportConversationViewTests(TestCase):

    def setUp(self):
        self.employee = User.objects.create_user(
            username="employee1",
            password="testpassword123"
        )

        self.other_employee = User.objects.create_user(
            username="employee2",
            password="testpassword123"
        )

        self.client.force_login(self.employee)

    @patch("support.views.generate_answer")
    @patch("support.views.retrieve_relevant_chunks")
    def test_employee_can_create_conversation_and_send_message(
        self, mock_retrieve, mock_generate
    ):
        """A new employee message should create a conversation and AI response."""

        mock_retrieve.return_value = [
            {
                "metadata": {
                    "document_title": "Network Troubleshooting"
                }
            }
        ]

        mock_generate.return_value = "Please restart your network router."

        response = self.client.post(
            reverse("support:send_message"),
            data=json.dumps({
                "message": "My internet is not working."
            }),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertTrue(data["success"])
        self.assertIn("conversation_id", data)

        conversation = Conversation.objects.get(
            id=data["conversation_id"]
        )

        self.assertEqual(conversation.employee, self.employee)
        self.assertEqual(
            conversation.title,
            "My internet is not working."
        )

        self.assertEqual(conversation.messages.count(), 2)

        self.assertEqual(
            conversation.messages.filter(
                role=Message.Role.EMPLOYEE
            ).count(),
            1
        )

        self.assertEqual(
            conversation.messages.filter(
                role=Message.Role.AI
            ).count(),
            1
        )

        self.assertEqual(
            data["ai_message"]["content"],
            "Please restart your network router."
        )

        self.assertEqual(
            data["sources"][0]["title"],
            "Network Troubleshooting"
        )

    @patch("support.views.generate_answer")
    @patch("support.views.retrieve_relevant_chunks")
    def test_employee_can_continue_existing_conversation(
        self, mock_retrieve, mock_generate
    ):
        """Employee can continue an existing active conversation."""

        conversation = Conversation.objects.create(
            employee=self.employee,
            title="Network issue"
        )

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.EMPLOYEE,
            content="My internet is slow."
        )

        mock_retrieve.return_value = []
        mock_generate.return_value = "Please check your router."

        response = self.client.post(
            reverse("support:send_message"),
            data=json.dumps({
                "message": "I already restarted it.",
                "conversation_id": str(conversation.id)
            }),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)

        conversation.refresh_from_db()

        self.assertEqual(conversation.messages.count(), 3)

        self.assertTrue(
            conversation.messages.filter(
                content="I already restarted it.",
                role=Message.Role.EMPLOYEE
            ).exists()
        )

        self.assertTrue(
            conversation.messages.filter(
                content="Please check your router.",
                role=Message.Role.AI
            ).exists()
        )

    def test_employee_cannot_access_another_employees_conversation(self):
        """An employee cannot send messages in another employee's conversation."""

        conversation = Conversation.objects.create(
            employee=self.other_employee,
            title="Private conversation"
        )

        response = self.client.post(
            reverse("support:send_message"),
            data=json.dumps({
                "message": "Trying to access another conversation.",
                "conversation_id": str(conversation.id)
            }),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(conversation.messages.count(), 0)

    def test_empty_message_is_rejected(self):
        """Empty employee messages should not be accepted."""

        response = self.client.post(
            reverse("support:send_message"),
            data=json.dumps({
                "message": "   "
            }),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["success"])

        self.assertEqual(Conversation.objects.count(), 0)

    def test_inactive_conversation_rejects_new_message(self):
        """Resolved conversations must not accept new messages."""

        conversation = Conversation.objects.create(
            employee=self.employee,
            title="Resolved issue",
            status=Conversation.Status.RESOLVED
        )

        response = self.client.post(
            reverse("support:send_message"),
            data=json.dumps({
                "message": "New question",
                "conversation_id": str(conversation.id)
            }),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(conversation.messages.count(), 0)

    def test_employee_can_view_ai_assistant_page(self):
        """Employee can open the AI assistant page."""

        response = self.client.get(
            reverse("support:ai_assistant")
        )

        self.assertEqual(response.status_code, 200)

    def test_employee_can_view_own_conversation_history(self):
        """Employee can load their own conversation and messages."""

        conversation = Conversation.objects.create(
            employee=self.employee,
            title="VPN problem"
        )

        Message.objects.create(
            conversation=conversation,
            role=Message.Role.EMPLOYEE,
            content="VPN is not connecting."
        )

        response = self.client.get(
            reverse("support:ai_assistant"),
            {"conversation_id": str(conversation.id)}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["selected_conversation"],
            conversation
        )

        self.assertEqual(
            len(response.context["chat_messages"]),
            1
        )

    def test_employee_cannot_view_another_employees_conversation_history(self):
        """Employee cannot load another employee's conversation history."""

        conversation = Conversation.objects.create(
            employee=self.other_employee,
            title="Private conversation"
        )

        response = self.client.get(
            reverse("support:ai_assistant"),
            {"conversation_id": str(conversation.id)}
        )

        self.assertEqual(response.status_code, 404)

    def test_employee_can_rename_own_conversation(self):
        """Employee can successfully rename their conversation."""

        conversation = Conversation.objects.create(
            employee=self.employee,
            title="Old title"
        )

        response = self.client.post(
            reverse(
                "support:rename_conversation",
                kwargs={"conversation_id": conversation.id}
            ),
            data=json.dumps({
                "title": "Updated network issue"
            }),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)

        conversation.refresh_from_db()

        self.assertEqual(
            conversation.title,
            "Updated network issue"
        )

        self.assertTrue(response.json()["success"])

    def test_employee_cannot_rename_another_employees_conversation(self):
        """Employee cannot rename another employee's conversation."""

        conversation = Conversation.objects.create(
            employee=self.other_employee,
            title="Original title"
        )

        response = self.client.post(
            reverse(
                "support:rename_conversation",
                kwargs={"conversation_id": conversation.id}
            ),
            data=json.dumps({
                "title": "Unauthorized title change"
            }),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 404)

        conversation.refresh_from_db()

        self.assertEqual(
            conversation.title,
            "Original title"
        )

    def test_empty_conversation_title_is_rejected(self):
        """Conversation title cannot be empty."""

        conversation = Conversation.objects.create(
            employee=self.employee,
            title="Original title"
        )

        response = self.client.post(
            reverse(
                "support:rename_conversation",
                kwargs={"conversation_id": conversation.id}
            ),
            data=json.dumps({
                "title": "   "
            }),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)

        conversation.refresh_from_db()

        self.assertEqual(
            conversation.title,
            "Original title"
        )
