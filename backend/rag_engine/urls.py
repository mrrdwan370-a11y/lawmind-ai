from django.urls import path
from . import views

urlpatterns = [path("", views.health), path("coverage/", views.coverage)]
