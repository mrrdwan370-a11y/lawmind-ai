from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from audit_logs.permissions import IsAdminRole
from .models import Plan, Subscription, ensure_plans, get_plan, used


def _plan(p):
    return {"code": p.code, "name": p.name, "ai_questions_per_month": p.ai_questions_per_month,
            "uploads_per_month": p.uploads_per_month, "case_analysis": p.case_analysis,
            "document_comparison": p.document_comparison, "reports": p.reports, "max_seats": p.max_seats}


@api_view(["GET"])
def plans(request):
    ensure_plans()
    return Response([_plan(p) for p in Plan.objects.all()])


@api_view(["GET"])
def current(request):
    p = get_plan(request.user)
    return Response({"plan": _plan(p), "usage": {"ai_question": used(request.user, "ai_question"),
                                                 "upload": used(request.user, "upload")}})


@api_view(["POST"])
@permission_classes([IsAdminRole])
def webhook(request):
    """Provider-agnostic: a payment provider adapter (or admin) sets a user's plan."""
    from django.contrib.auth import get_user_model
    u = get_user_model().objects.get(email=request.data["email"])
    plan = Plan.objects.get(code=request.data["plan"])
    Subscription.objects.update_or_create(user=u, defaults={
        "plan": plan, "provider": request.data.get("provider", "manual"),
        "provider_ref": request.data.get("provider_ref", ""), "status": request.data.get("status", "active")})
    return Response({"ok": True})
