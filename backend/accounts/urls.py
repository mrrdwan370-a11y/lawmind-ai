from django.urls import path
from . import views

urlpatterns = [
    path("register/", views.register),
    path("login/", views.login),
    path("me/", views.me),
    path("consent/", views.consent),
    path("export/", views.export_data),
    path("delete/", views.delete_account),
]
