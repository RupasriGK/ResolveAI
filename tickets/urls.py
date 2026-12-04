from django.urls import path
from . import views

app_name = "tickets"

urlpatterns = [
    # IT Agent
    path("agent/queue/", views.agent_ticket_queue, name="agent_ticket_queue"),
    path("agent/assign/<uuid:ticket_uuid>/", views.assign_ticket_to_self, name="assign_ticket_to_self"),
    path("agent/assigned/", views.my_assigned_tickets, name="my_assigned_tickets"),
    path("agent/ticket/<uuid:ticket_uuid>/", views.agent_ticket_detail, name="agent_ticket_detail"),
    path("agent/resolve/<uuid:ticket_uuid>/", views.resolve_ticket, name="resolve_ticket"),

    # Ticket Communication
    path("message/<uuid:ticket_uuid>/", views.send_ticket_message, name="send_ticket_message"),

    path(
        "escalate/<uuid:conversation_id>/",
        views.escalate_conversation,
        name="escalate_conversation"
    ),

    path(
        "feedback/<uuid:ticket_uuid>/",
        views.submit_ticket_feedback,
        name="submit_ticket_feedback"
    ),
]