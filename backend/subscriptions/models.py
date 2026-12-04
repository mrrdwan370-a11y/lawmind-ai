from django.conf import settings
from django.db import models
from django.utils import timezone


class Plan(models.Model):
    code = models.SlugField(unique=True)  # free | pro_lawyer | law_firm
    name = models.CharField(max_length=60)
    ai_questions_per_month = models.IntegerField(default=20)
    uploads_per_month = models.IntegerField(default=5)
    case_analysis = models.BooleanField(default=False)
    document_comparison = models.BooleanField(default=False)
    reports = models.BooleanField(default=False)
    max_seats = models.IntegerField(default=1)

    def __str__(self):
        return self.name


class Subscription(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscription")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    # Provider-agnostic billing hooks: any payment provider can set these via webhook.
    provider = models.CharField(max_length=30, blank=True)
    provider_ref = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, default="active")
    current_period_end = models.DateTimeField(null=True, blank=True)


class UsageEvent(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    kind = models.CharField(max_length=30, db_index=True)  # ai_question | upload
    created_at = models.DateTimeField(auto_now_add=True)


DEFAULT_PLANS = [
    dict(code="free", name="Free", ai_questions_per_month=20, uploads_per_month=5),
    dict(code="pro_lawyer", name="Pro Lawyer", ai_questions_per_month=1000, uploads_per_month=500,
         case_analysis=True, document_comparison=True, reports=True),
    dict(code="law_firm", name="Law Firm", ai_questions_per_month=10000, uploads_per_month=5000,
         case_analysis=True, document_comparison=True, reports=True, max_seats=50),
]


def ensure_plans():
    for p in DEFAULT_PLANS:
        Plan.objects.get_or_create(code=p["code"], defaults=p)


def get_plan(user):
    ensure_plans()
    sub = Subscription.objects.filter(user=user).select_related("plan").first()
    if sub is None:
        sub = Subscription.objects.create(user=user, plan=Plan.objects.get(code="free"))
    return sub.plan


def month_start():
    n = timezone.now()
    return n.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def used(user, kind):
    return UsageEvent.objects.filter(user=user, kind=kind, created_at__gte=month_start()).count()


def check_and_record(user, kind):
    """Returns True and records usage if under quota."""
    plan = get_plan(user)
    limit = plan.ai_questions_per_month if kind == "ai_question" else plan.uploads_per_month
    if used(user, kind) >= limit:
        return False
    UsageEvent.objects.create(user=user, kind=kind)
    return True
