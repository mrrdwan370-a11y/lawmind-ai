from django.conf import settings
from django.db import models


class Conversation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations")
    title = models.CharField(max_length=200, blank=True)
    jurisdiction = models.CharField(max_length=10, default="EG")
    case = models.ForeignKey("case_management.Case", null=True, blank=True, on_delete=models.SET_NULL)
    save_history = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10)  # user | assistant
    content = models.TextField()
    citations = models.JSONField(default=list, blank=True)
    mode = models.CharField(max_length=20, blank=True)  # llm | retrieval_only | no_sources
    flagged = models.BooleanField(default=False)  # failed/unsupported answer for admin review
    flag_reason = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
