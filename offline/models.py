import uuid

from django.conf import settings
from django.db import models

from core.models import BaseModel


class OfflineQueueItem(BaseModel):
    class ItemType(models.TextChoices):
        ACCOUNT_OPENING = "ACCOUNT_OPENING", "Account Opening"
        CUSTOMER_PROFILE = "CUSTOMER_PROFILE", "Customer Profile"
        TRANSACTION = "TRANSACTION", "Transaction"

    class Status(models.TextChoices):
        RECEIVED = "RECEIVED", "Received"
        PROCESSED = "PROCESSED", "Processed"
        FAILED = "FAILED", "Failed"

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="offline_items"
    )
    item_type = models.CharField(max_length=32, choices=ItemType.choices)
    local_reference = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    idempotency_key = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    payload = models.JSONField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.RECEIVED)
    response_payload = models.JSONField(blank=True, null=True)
    failure_reason = models.TextField(blank=True, null=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    last_attempt_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(fields=["item_type", "status"]),
            models.Index(fields=["agent", "created_at"]),
        ]

    @staticmethod
    def new_local_reference() -> uuid.UUID:
        return uuid.uuid4()

    def __str__(self) -> str:
        return f"{self.item_type} {self.local_reference} ({self.status})"
