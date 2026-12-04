from django.urls import path
from . import views

urlpatterns = [
    path("stats/", views.stats),
    path("audit/", views.audit_list),
    path("users/", views.users_list),
    path("users/<int:pk>/role/", views.set_role),
    path("reindex/", views.reindex),
]
