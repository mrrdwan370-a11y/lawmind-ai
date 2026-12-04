from django.conf import settings
from django.db import models


class UserDocument(models.Model):
    """A private uploaded file (contract, evidence). Only the owner can access it."""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="documents")
    case = models.ForeignKey("case_management.Case", null=True, blank=True, on_delete=models.CASCADE)
    name = models.CharField(max_length=250)
    ext = models.CharField(max_length=5)
    file = models.FileField(upload_to="user_docs/")
    text = models.TextField(blank=True)
    status = models.CharField(max_length=20, default="ready")  # ready | needs_ocr
    entities = models.JSONField(default=dict, blank=True)
    suspicious_instructions = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
