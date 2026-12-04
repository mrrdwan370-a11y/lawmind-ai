from django.urls import path
from . import views
urlpatterns = [path("types/", views.types), path("generate/", views.generate)]
