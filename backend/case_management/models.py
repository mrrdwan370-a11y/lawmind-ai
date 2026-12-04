from django.conf import settings
from django.db import models


class Case(models.Model):
    STATUS = [("active", "Active"), ("pending", "Pending"), ("closed", "Closed")]
    PRIORITY = [("low", "Low"), ("medium", "Medium"), ("high", "High")]
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cases")
    title = models.CharField(max_length=250)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=40, blank=True)
    court = models.CharField(max_length=150, blank=True)
    case_number = models.CharField(max_length=60, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="active")
    priority = models.CharField(max_length=10, choices=PRIORITY, default="medium")
    next_session = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class Party(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="parties")
    name = models.CharField(max_length=200)
    role = models.CharField(max_length=60, blank=True)


class CaseEvent(models.Model):
    CERT = [("alleged", "Alleged"), ("documented", "Documented")]
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="events")
    date = models.DateField(null=True, blank=True)
    description = models.TextField()
    certainty = models.CharField(max_length=10, choices=CERT, default="alleged")
    document = models.ForeignKey("document_processing.UserDocument", null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["date", "id"]


class CaseNote(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="notes")
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class SavedResearch(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="research")
    title = models.CharField(max_length=250)
    citation = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)


class CaseAnalysis(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="analyses")
    result = models.JSONField(default=dict)
    mode = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
