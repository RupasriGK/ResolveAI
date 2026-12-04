
from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect

urlpatterns = [
    path('admin/', admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path('dashboard/', include('dashboard.urls')),
    path("", lambda request: redirect("login")),

    path("knowledge/", include("knowledge.urls")),

    path("tickets/", include("tickets.urls")),

    path("admin-dashboard/", include("admin_dashboard.urls")),

    path("support/", include("support.urls")),
]
