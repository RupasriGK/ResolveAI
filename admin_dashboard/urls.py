
from django.urls import path
from . import views

app_name = "admin_dashboard"

urlpatterns = [
    path("", views.admin_dashboard, name="admin_dashboard"),

    path("analytics/", views.admin_analytics, name="analytics"),

    path("users/", views.admin_users, name="users"),

    path("users/<uuid:user_id>/", views.admin_user_detail, name="user_detail"),
    path("users/<uuid:user_id>/edit/", views.admin_edit_user, name="edit_user"),

     path(
        "users/<uuid:user_id>/toggle-status/",
        views.toggle_user_status,
        name="toggle_user_status",
    ),

    path("agents/", views.admin_it_agents, name="it_agents"),

    path("agents/<uuid:user_id>/", views.admin_agent_detail, name="agent_detail"),

    path("tickets/", views.admin_all_tickets, name="all_tickets"),

    path(
        "tickets/<int:ticket_id>/",
        views.admin_ticket_detail,
        name="ticket_detail"
    ),
    path(
        "tickets/<int:ticket_id>/update/",
        views.admin_update_ticket,
        name="update_ticket"
    ),
        path(
        "knowledge-base/",
        views.admin_knowledge_base,
        name="knowledge_base"
    ),

    path(
        "knowledge-base/create/",
        views.admin_create_knowledge_article,
        name="create_knowledge_article"
    ),

    path(
        "knowledge-base/<uuid:article_id>/",
        views.admin_view_knowledge_article,
        name="view_knowledge_article"
    ),
    path(
        "knowledge-base/<uuid:article_id>/edit/",
        views.admin_edit_knowledge_article,
        name="edit_knowledge_article",
    ),

    path(
        "knowledge-base/<uuid:article_id>/delete/",
        views.admin_delete_knowledge_article,
        name="delete_knowledge_article",
    ),

    path("activity-logs/", views.admin_activity_logs, name="activity_logs"),
]
