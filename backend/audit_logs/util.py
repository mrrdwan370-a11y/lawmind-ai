from .models import AuditLog


def log(request, action, target="", **meta):
    user = getattr(request, "user", None)
    ip = request.META.get("REMOTE_ADDR") if request is not None else None
    AuditLog.objects.create(user=user if user and user.is_authenticated else None,
                            action=action, target=str(target)[:200], ip=ip, meta=meta)
