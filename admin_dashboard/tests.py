
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.test import Client
from admin_dashboard.models import ActivityLog

User = get_user_model()


class AdminUserManagementTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="test_admin",
            password="testpassword123",
            role="ADMIN"
        )

        self.employee = User.objects.create_user(
            username="test_employee",
            password="testpassword123",
            role="EMPLOYEE",
            email="employee@example.com"
        )

        self.agent = User.objects.create_user(
            username="test_agent",
            password="testpassword123",
            role="IT_AGENT"
        )

        self.client.force_login(self.admin)

    def test_admin_can_access_dashboard(self):
        response = self.client.get(
            reverse("admin_dashboard:admin_dashboard")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_users"], 3)

    def test_admin_can_view_user_list(self):
        response = self.client.get(
            reverse("admin_dashboard:users")
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["total_users"],
            3
        )

        self.assertContains(response, "test_employee")

    def test_admin_can_search_users(self):
        response = self.client.get(
            reverse("admin_dashboard:users"),
            {"search": "test_employee"}
        )

        self.assertEqual(response.status_code, 200)

        users = response.context["users"]

        self.assertEqual(users.count(), 1)
        self.assertEqual(users.first(), self.employee)

    def test_admin_can_filter_users_by_role(self):
        response = self.client.get(
            reverse("admin_dashboard:users"),
            {"role": "IT_AGENT"}
        )

        self.assertEqual(response.status_code, 200)

        users = response.context["users"]

        self.assertEqual(users.count(), 1)
        self.assertEqual(users.first(), self.agent)

    def test_admin_can_view_user_details(self):
        response = self.client.get(
            reverse(
                "admin_dashboard:user_detail",
                kwargs={"user_id": self.employee.id}
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["user_detail"],
            self.employee
        )

    def test_admin_can_update_user_details(self):
        response = self.client.post(
            reverse(
                "admin_dashboard:edit_user",
                kwargs={"user_id": self.employee.id}
            ),
            {
                "first_name": "Rupa",
                "last_name": "G K",
                "email": "rupa@example.com",
                "role": "EMPLOYEE"
            }
        )

        self.assertEqual(response.status_code, 302)

        self.employee.refresh_from_db()

        self.assertEqual(self.employee.first_name, "Rupa")
        self.assertEqual(self.employee.last_name, "G K")
        self.assertEqual(self.employee.email, "rupa@example.com")

        self.assertTrue(
            ActivityLog.objects.filter(
                action="USER_UPDATED"
            ).exists()
        )

    def test_admin_cannot_assign_invalid_user_role(self):
        response = self.client.post(
            reverse(
                "admin_dashboard:edit_user",
                kwargs={"user_id": self.employee.id}
            ),
            {
                "first_name": "Test",
                "last_name": "User",
                "email": "test@example.com",
                "role": "INVALID_ROLE"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.employee.refresh_from_db()

        self.assertEqual(
            self.employee.role,
            User.Role.EMPLOYEE
        )

    def test_admin_can_deactivate_employee(self):
        response = self.client.post(
            reverse(
                "admin_dashboard:toggle_user_status",
                kwargs={"user_id": self.employee.id}
            )
        )

        self.assertEqual(response.status_code, 302)

        self.employee.refresh_from_db()

        self.assertFalse(self.employee.is_active)

        self.assertTrue(
            ActivityLog.objects.filter(
                action="USER_DEACTIVATED"
            ).exists()
        )

    def test_admin_can_reactivate_employee(self):
        self.employee.is_active = False
        self.employee.save()

        response = self.client.post(
            reverse(
                "admin_dashboard:toggle_user_status",
                kwargs={"user_id": self.employee.id}
            )
        )

        self.assertEqual(response.status_code, 302)

        self.employee.refresh_from_db()

        self.assertTrue(self.employee.is_active)

        self.assertTrue(
            ActivityLog.objects.filter(
                action="USER_ACTIVATED"
            ).exists()
        )

    def test_admin_cannot_deactivate_own_account(self):
        response = self.client.post(
            reverse(
                "admin_dashboard:toggle_user_status",
                kwargs={"user_id": self.admin.id}
            )
        )

        self.assertEqual(response.status_code, 302)

        self.admin.refresh_from_db()

        self.assertTrue(self.admin.is_active)

    
from tickets.models import Ticket


class AdminAgentAndTicketTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_test",
            password="testpassword123",
            role="ADMIN"
        )

        self.employee = User.objects.create_user(
            username="employee_test",
            password="testpassword123",
            role="EMPLOYEE"
        )

        self.agent = User.objects.create_user(
            username="agent_test",
            password="testpassword123",
            role="IT_AGENT"
        )

        self.client.force_login(self.admin)

        self.ticket = Ticket.objects.create(
            title="VPN connection problem",
            description="Unable to connect to company VPN.",
            category="Network",
            priority=Ticket.Priority.HIGH,
            created_by=self.employee
        )

    def test_admin_can_view_it_agent_list(self):
        response = self.client.get(
            reverse("admin_dashboard:it_agents")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_agents"], 1)

    def test_admin_can_view_agent_details(self):
        self.ticket.assigned_to = self.agent
        self.ticket.save()

        response = self.client.get(
            reverse(
                "admin_dashboard:agent_detail",
                kwargs={"user_id": self.agent.id}
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["agent"], self.agent)
        self.assertEqual(response.context["total_tickets"], 1)

    def test_admin_can_view_all_tickets(self):
        response = self.client.get(
            reverse("admin_dashboard:all_tickets")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_tickets"], 1)
        self.assertContains(response, "VPN connection problem")

    def test_admin_can_search_tickets(self):
        response = self.client.get(
            reverse("admin_dashboard:all_tickets"),
            {"search": "VPN"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["tickets"].count(), 1)

    def test_admin_can_filter_tickets_by_status(self):
        response = self.client.get(
            reverse("admin_dashboard:all_tickets"),
            {"status": Ticket.Status.OPEN}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["tickets"].count(), 1)

    def test_admin_can_filter_tickets_by_priority(self):
        response = self.client.get(
            reverse("admin_dashboard:all_tickets"),
            {"priority": Ticket.Priority.HIGH}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["tickets"].count(), 1)

    def test_admin_can_view_ticket_details(self):
        response = self.client.get(
            reverse(
                "admin_dashboard:ticket_detail",
                kwargs={"ticket_id": self.ticket.id}
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["ticket"], self.ticket)

    def test_admin_can_assign_ticket_to_agent(self):
        response = self.client.post(
            reverse(
                "admin_dashboard:update_ticket",
                kwargs={"ticket_id": self.ticket.id}
            ),
            {
                "status": Ticket.Status.IN_PROGRESS,
                "assigned_to": str(self.agent.id),
                "resolution_notes": ""
            }
        )

        self.assertEqual(response.status_code, 302)

        self.ticket.refresh_from_db()

        self.assertEqual(self.ticket.assigned_to, self.agent)
        self.assertEqual(
            self.ticket.status,
            Ticket.Status.IN_PROGRESS
        )

    def test_admin_can_unassign_ticket(self):
        self.ticket.assigned_to = self.agent
        self.ticket.save()

        response = self.client.post(
            reverse(
                "admin_dashboard:update_ticket",
                kwargs={"ticket_id": self.ticket.id}
            ),
            {
                "status": Ticket.Status.OPEN,
                "assigned_to": "",
                "resolution_notes": ""
            }
        )

        self.assertEqual(response.status_code, 302)

        self.ticket.refresh_from_db()

        self.assertIsNone(self.ticket.assigned_to)

    def test_admin_can_resolve_ticket(self):
        response = self.client.post(
            reverse(
                "admin_dashboard:update_ticket",
                kwargs={"ticket_id": self.ticket.id}
            ),
            {
                "status": Ticket.Status.RESOLVED,
                "assigned_to": str(self.agent.id),
                "resolution_notes": "VPN configuration corrected."
            }
        )

        self.assertEqual(response.status_code, 302)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.status,
            Ticket.Status.RESOLVED
        )

        self.assertEqual(
            self.ticket.resolution_notes,
            "VPN configuration corrected."
        )

        self.assertIsNotNone(self.ticket.resolved_at)

    def test_admin_cannot_update_ticket_with_invalid_status(self):
        response = self.client.post(
            reverse(
                "admin_dashboard:update_ticket",
                kwargs={"ticket_id": self.ticket.id}
            ),
            {
                "status": "INVALID_STATUS",
                "assigned_to": "",
                "resolution_notes": ""
            }
        )

        self.assertEqual(response.status_code, 302)

        self.ticket.refresh_from_db()

        self.assertEqual(
            self.ticket.status,
            Ticket.Status.OPEN
        )




class AdminActivityLogsTests(TestCase):

    def setUp(self):
        self.client = Client()

        self.admin = User.objects.create_user(
            username="activity_admin",
            password="testpass123",
            role=User.Role.ADMIN
        )

        self.employee = User.objects.create_user(
            username="activity_employee",
            password="testpass123",
            role=User.Role.EMPLOYEE
        )

        self.agent = User.objects.create_user(
            username="activity_agent",
            password="testpass123",
            role=User.Role.IT_AGENT
        )

        self.client.force_login(self.admin)

    def create_log(self, user, category, action, description, target_type="", target_id=""):
        return ActivityLog.objects.create(
            user=user,
            category=category,
            action=action,
            description=description,
            target_type=target_type,
            target_id=target_id
        )

    def test_admin_can_view_activity_logs(self):
        response = self.client.get(
            reverse("admin_dashboard:activity_logs")
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "admin_dashboard/activity_logs.html"
        )

    def test_activity_logs_statistics_are_displayed(self):
        self.create_log(
            self.employee,
            ActivityLog.Category.AUTHENTICATION,
            "USER_LOGIN",
            "Employee logged in"
        )

        self.create_log(
            self.employee,
            ActivityLog.Category.USER_MANAGEMENT,
            "USER_UPDATED",
            "Employee profile updated"
        )

        self.create_log(
            self.agent,
            ActivityLog.Category.TICKET_MANAGEMENT,
            "TICKET_CREATED",
            "Ticket created"
        )

        response = self.client.get(
            reverse("admin_dashboard:activity_logs")
        )

        self.assertEqual(response.context["total_logs"], 3)
        self.assertEqual(response.context["authentication_logs"], 1)
        self.assertEqual(response.context["user_management_logs"], 1)
        self.assertEqual(response.context["ticket_management_logs"], 1)

    def test_activity_logs_search_by_username(self):
        self.create_log(
            self.employee,
            ActivityLog.Category.AUTHENTICATION,
            "USER_LOGIN",
            "Employee logged in"
        )

        response = self.client.get(
            reverse("admin_dashboard:activity_logs"),
            {"search": "activity_employee"}
        )

        self.assertEqual(len(response.context["logs"]), 1)

    def test_activity_logs_search_by_action(self):
        self.create_log(
            self.employee,
            ActivityLog.Category.AUTHENTICATION,
            "USER_LOGIN",
            "Employee logged in"
        )

        self.create_log(
            self.agent,
            ActivityLog.Category.TICKET_MANAGEMENT,
            "TICKET_CREATED",
            "Ticket created"
        )

        response = self.client.get(
            reverse("admin_dashboard:activity_logs"),
            {"search": "TICKET_CREATED"}
        )

        self.assertEqual(len(response.context["logs"]), 1)
        self.assertEqual(
            response.context["logs"][0].action,
            "TICKET_CREATED"
        )

    def test_activity_logs_search_by_description(self):
        self.create_log(
            self.employee,
            ActivityLog.Category.AUTHENTICATION,
            "USER_LOGIN",
            "Employee logged in successfully"
        )

        response = self.client.get(
            reverse("admin_dashboard:activity_logs"),
            {"search": "successfully"}
        )

        self.assertEqual(len(response.context["logs"]), 1)

    def test_activity_logs_filter_by_category(self):
        self.create_log(
            self.employee,
            ActivityLog.Category.AUTHENTICATION,
            "USER_LOGIN",
            "Employee logged in"
        )

        self.create_log(
            self.employee,
            ActivityLog.Category.USER_MANAGEMENT,
            "USER_UPDATED",
            "Employee updated"
        )

        response = self.client.get(
            reverse("admin_dashboard:activity_logs"),
            {"category": ActivityLog.Category.AUTHENTICATION}
        )

        self.assertEqual(len(response.context["logs"]), 1)
        self.assertEqual(
            response.context["selected_category"],
            ActivityLog.Category.AUTHENTICATION
        )

    def test_invalid_category_is_ignored(self):
        self.create_log(
            self.employee,
            ActivityLog.Category.AUTHENTICATION,
            "USER_LOGIN",
            "Employee logged in"
        )

        response = self.client.get(
            reverse("admin_dashboard:activity_logs"),
            {"category": "INVALID_CATEGORY"}
        )

        self.assertEqual(len(response.context["logs"]), 1)
        self.assertEqual(response.context["selected_category"], "")

    def test_activity_logs_filter_by_start_date(self):
        self.create_log(
            self.employee,
            ActivityLog.Category.AUTHENTICATION,
            "USER_LOGIN",
            "Employee logged in"
        )

        response = self.client.get(
            reverse("admin_dashboard:activity_logs"),
            {"start_date": "2099-01-01"}
        )

        self.assertEqual(len(response.context["logs"]), 0)

    def test_activity_logs_filter_by_end_date(self):
        self.create_log(
            self.employee,
            ActivityLog.Category.AUTHENTICATION,
            "USER_LOGIN",
            "Employee logged in"
        )

        response = self.client.get(
            reverse("admin_dashboard:activity_logs"),
            {"end_date": "2000-01-01"}
        )

        self.assertEqual(len(response.context["logs"]), 0)

    def test_activity_logs_pagination(self):
        for index in range(20):
            self.create_log(
                self.employee,
                ActivityLog.Category.AUTHENTICATION,
                "USER_LOGIN",
                f"Login activity {index}"
            )

        response = self.client.get(
            reverse("admin_dashboard:activity_logs")
        )

        self.assertEqual(len(response.context["logs"]), 15)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 2)

    def test_employee_cannot_access_activity_logs(self):
        self.client.force_login(self.employee)

        response = self.client.get(
            reverse("admin_dashboard:activity_logs")
        )

        self.assertRedirects(
            response,
            reverse("login"),
            fetch_redirect_response=False
        )

    def test_agent_cannot_access_activity_logs(self):
        self.client.force_login(self.agent)

        response = self.client.get(
            reverse("admin_dashboard:activity_logs")
        )

        self.assertRedirects(
            response,
            reverse("login"),
            fetch_redirect_response=False
        )

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()

        response = self.client.get(
            reverse("admin_dashboard:activity_logs")
        )

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('admin_dashboard:activity_logs')}",
            fetch_redirect_response=False
        )
