from django.conf import settings
from django.db import models

from core.models import BaseModel


class AuditLog(BaseModel):
    action = models.CharField(max_length=128)
    entity_type = models.CharField(max_length=128)
    entity_id = models.UUIDField(blank=True, null=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    device_id = models.CharField(max_length=128, blank=True, null=True)
    metadata = models.JSONField(blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(fields=["entity_type", "entity_id"]),
            models.Index(fields=["action", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.action} {self.entity_type} ({self.created_at:%Y-%m-%d %H:%M:%S})"
