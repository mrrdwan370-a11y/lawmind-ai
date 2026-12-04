from django.db.models import Q
from rest_framework.decorators import api_view
from rest_framework.response import Response

from audit_logs.permissions import IsAdminRole
from .models import DeviceToken, Notification


@api_view(["GET"])
def list_(request):
    qs = Notification.objects.filter(Q(user=request.user) | Q(user__isnull=True))[:50]
    return Response([{"id": n.id, "title": n.title, "body": n.body, "kind": n.kind, "created_at": n.created_at,
                      "read": n.read_by.filter(pk=request.user.pk).exists()} for n in qs])


@api_view(["POST"])
def read(request, pk):
    n = Notification.objects.filter(Q(user=request.user) | Q(user__isnull=True)).get(pk=pk)
    n.read_by.add(request.user)
    return Response({"ok": True})


@api_view(["POST"])
def device(request):
    DeviceToken.objects.update_or_create(token=request.data["token"], defaults={"user": request.user, "platform": request.data.get("platform", "")})
    return Response({"ok": True})


@api_view(["POST"])
def broadcast(request):
    if not IsAdminRole().has_permission(request, None):
        return Response(status=403)
    n = Notification.objects.create(title=request.data["title"], body=request.data.get("body", ""), kind=request.data.get("kind", "legislation_update"))
    return Response({"id": n.id}, status=201)
