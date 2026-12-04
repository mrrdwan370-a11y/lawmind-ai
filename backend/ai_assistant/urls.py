from django.urls import path
from . import views

urlpatterns = [path("ask/", views.ask), path("conversations/", views.conversations),
               path("conversations/<int:pk>/", views.conversation_detail)]
