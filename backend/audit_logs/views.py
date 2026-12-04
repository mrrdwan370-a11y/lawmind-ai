from django.contrib.auth import get_user_model
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from ai_assistant.models import Conversation, Message
from case_management.models import Case
from legal_library.models import LegalDocument, Passage
from rag_engine.indexing import reindex_all
from .models import AuditLog
from .permissions import IsAdminRole
from .util import log

User = get_user_model()


@api_view(["GET"])
@permission_classes([IsAdminRole])
def stats(request):
    return Response({
        "users": User.objects.count(),
        "documents": LegalDocument.objects.count(),
        "documents_verified": LegalDocument.objects.filter(source_verified=True).count(),
        "passages": Passage.objects.count(),
        "documents_by_status": {s: LegalDocument.objects.filter(processing_status=s).count()
                                for s in ("pending", "processing", "ready", "failed")},
        "cases": Case.objects.count(),
        "conversations": Conversation.objects.count(),
        "unanswered_or_flagged": Message.objects.filter(role="assistant", flagged=True).count(),
    })


@api_view(["GET"])
@permission_classes([IsAdminRole])
def audit_list(request):
    rows = AuditLog.objects.select_related("user")[:200]
    return Response([{"id": r.id, "user": r.user.email if r.user else None, "action": r.action,
                      "target": r.target, "ip": r.ip, "at": r.created_at} for r in rows])


@api_view(["GET"])
@permission_classes([IsAdminRole])
def users_list(request):
    return Response([{"id": u.id, "email": u.email, "role": u.role, "active": u.is_active}
                     for u in User.objects.all()[:500]])


@api_view(["POST"])
@permission_classes([IsAdminRole])
def set_role(request, pk):
    role = request.data.get("role")
    if role not in dict(User.ROLES):
        return Response({"detail": "invalid role"}, status=400)
    u = User.objects.get(pk=pk)
    u.role = role
    u.save(update_fields=["role"])
    log(request, "user.role_change", u.email, role=role)
    return Response({"id": u.id, "role": u.role})


@api_view(["POST"])
@permission_classes([IsAdminRole])
def reindex(request):
    n = reindex_all()
    log(request, "index.rebuild", n)
    return Response({"reindexed_passages": n})
