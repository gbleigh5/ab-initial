from __future__ import annotations

from typing import Any

from django.http import HttpRequest

from audit.models import AuditLog


def log_action(
    *,
    action: str,
    entity_type: str,
    entity_id,
    actor,
    request: HttpRequest | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    ip_address = None
    device_id = None
    if request is not None:
        ip_address = request.META.get("REMOTE_ADDR")
        if hasattr(request, "user") and getattr(request.user, "device_id", None):
            device_id = request.user.device_id

    return AuditLog.objects.create(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        actor=actor,
        ip_address=ip_address,
        device_id=device_id,
        metadata=metadata or {},
    )
