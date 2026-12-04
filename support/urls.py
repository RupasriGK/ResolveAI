
from django.urls import path

from support import views


app_name = "support"

urlpatterns = [
    path(
        "send-message/",
        views.send_message,
        name="send_message"
    ),

    path("ai-assistant/", views.ai_assistant_page, name="ai_assistant"),

    path(
        "rename-conversation/<uuid:conversation_id>/",
        views.rename_conversation,
        name="rename_conversation"
    ),
]
