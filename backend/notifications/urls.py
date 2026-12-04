from django.urls import path
from . import views
urlpatterns = [path("", views.list_), path("<int:pk>/read/", views.read), path("device/", views.device), path("broadcast/", views.broadcast)]
