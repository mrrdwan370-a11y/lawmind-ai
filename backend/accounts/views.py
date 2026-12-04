from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, AnonRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken

from audit_logs.util import log
from .serializers import RegisterSerializer, UserSerializer


class AuthThrottle(AnonRateThrottle):
    scope = "auth"


def _tokens(user):
    r = RefreshToken.for_user(user)
    return {"access": str(r.access_token), "refresh": str(r)}


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def register(request):
    s = RegisterSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    user = s.save()
    log(request, "auth.register", user.email)
    return Response({"user": UserSerializer(user).data, **_tokens(user)}, status=201)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def login(request):
    user = authenticate(request, username=request.data.get("email", "").lower(),
                        password=request.data.get("password", ""))
    if not user:
        log(request, "auth.login_failed", request.data.get("email", ""))
        return Response({"detail": "invalid_credentials"}, status=401)
    log(request, "auth.login", user.email)
    return Response({"user": UserSerializer(user).data, **_tokens(user)})


@api_view(["GET", "PATCH"])
def me(request):
    if request.method == "PATCH":
        s = UserSerializer(request.user, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
    return Response(UserSerializer(request.user).data)


@api_view(["POST"])
def consent(request):
    """Explicit consent to AI processing; required before the assistant uses an external LLM."""
    given = bool(request.data.get("ai_consent"))
    u = request.user
    u.ai_consent = given
    u.ai_consent_at = timezone.now() if given else None
    u.save(update_fields=["ai_consent", "ai_consent_at"])
    log(request, "consent.ai", u.email, given=given)
    return Response({"ai_consent": u.ai_consent})


@api_view(["GET"])
def export_data(request):
    from case_management.models import Case
    from ai_assistant.models import Conversation
    u = request.user
    data = {
        "user": UserSerializer(u).data,
        "cases": [{"title": c.title, "description": c.description, "category": c.category,
                   "notes": [n.text for n in c.notes.all()]} for c in Case.objects.filter(owner=u)],
        "conversations": [{"title": c.title, "messages": [{"role": m.role, "content": m.content}
                          for m in c.messages.all()]} for c in Conversation.objects.filter(user=u)],
    }
    log(request, "account.export", u.email)
    return Response(data)


@api_view(["POST"])
def delete_account(request):
    if not request.user.check_password(request.data.get("password", "")):
        return Response({"detail": "invalid_password"}, status=403)
    log(request, "account.delete", request.user.email)
    request.user.delete()
    return Response(status=204)
