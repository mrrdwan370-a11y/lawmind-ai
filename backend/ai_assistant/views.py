from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from audit_logs.util import log
from subscriptions.models import check_and_record
from . import service
from .models import Conversation, Message


class AIThrottle(UserRateThrottle):
    scope = "ai"


def _conv(c):
    return {"id": c.id, "title": c.title, "updated_at": c.updated_at}


def _msg(m):
    return {"id": m.id, "role": m.role, "content": m.content, "citations": m.citations, "mode": m.mode,
            "created_at": m.created_at}


@api_view(["GET"])
def conversations(request):
    return Response([_conv(c) for c in Conversation.objects.filter(user=request.user)[:50]])


@api_view(["GET", "DELETE"])
def conversation_detail(request, pk):
    c = Conversation.objects.get(pk=pk, user=request.user)  # per-user isolation
    if request.method == "DELETE":
        c.delete()
        return Response(status=204)
    return Response({**_conv(c), "messages": [_msg(m) for m in c.messages.all()]})


@api_view(["POST"])
@throttle_classes([AIThrottle])
def ask(request):
    q = (request.data.get("question") or "").strip()
    if not q or len(q) > 4000:
        return Response({"detail": "invalid_question"}, status=400)
    if not check_and_record(request.user, "ai_question"):
        return Response({"detail": "quota_exceeded"}, status=402)
    cid = request.data.get("conversation_id")
    conv = (Conversation.objects.get(pk=cid, user=request.user) if cid else
            Conversation.objects.create(user=request.user, title=q[:60],
                                        save_history=request.data.get("save_history", True) is not False))
    history = [{"role": m.role, "content": m.content} for m in conv.messages.all()]
    filters = {k: request.data[k] for k in ("category", "jurisdiction") if request.data.get(k)}
    res = service.answer(q, history, request.user, filters, request.user.language)
    Message.objects.create(conversation=conv, role="user", content=q)
    m = Message.objects.create(conversation=conv, role="assistant", content=res["content"], citations=res["citations"],
                               mode=res["mode"], flagged=res["flagged"], flag_reason=res["flag_reason"])
    conv.save()
    if not conv.save_history:
        pass  # kept only for the current exchange when the client opted out; deleted below
    log(request, "ai.ask", conv.id, mode=res["mode"])
    out = {"conversation_id": conv.id, "message": _msg(m)}
    if not conv.save_history:
        conv.delete()
        out["conversation_id"] = None
    return Response(out)
