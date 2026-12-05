from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path("", TemplateView.as_view(template_name="landing.html"), name="landing"),
    path("admin/", admin.site.urls),
    path("panel/", TemplateView.as_view(template_name="panel.html")),
    path("api/v1/", include([
        path("auth/", include("accounts.urls")),
        path("auth/refresh/", TokenRefreshView.as_view()),
        path("library/", include("legal_library.urls")),
        path("assistant/", include("ai_assistant.urls")),
        path("cases/", include("case_management.urls")),
        path("documents/", include("document_processing.urls")),
        path("reports/", include("legal_reports.urls")),
        path("notifications/", include("notifications.urls")),
        path("subscription/", include("subscriptions.urls")),
        path("admin-api/", include("audit_logs.urls")),
        path("health/", include("rag_engine.urls")),
    ])),
]
