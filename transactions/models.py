import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models

from core.models import BaseModel
from customers.models import Customer
from otp.models import OTPTransaction


class Transaction(BaseModel):
    class Type(models.TextChoices):
        DEPOSIT = "DEPOSIT", "Deposit"
        WITHDRAWAL = "WITHDRAWAL", "Withdrawal"
        TRANSFER = "TRANSFER", "Transfer"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="transactions"
    )
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    transaction_type = models.CharField(max_length=16, choices=Type.choices)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    currency = models.CharField(max_length=8, default="KES")
    source_account = models.CharField(max_length=64, db_index=True)
    destination_account = models.CharField(max_length=64, blank=True, null=True, db_index=True)
    local_reference = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    idempotency_key = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    instafin_reference = models.CharField(max_length=128, blank=True, null=True)
    otp_transaction = models.ForeignKey(
        OTPTransaction, on_delete=models.SET_NULL, null=True, blank=True
    )
    failure_reason = models.TextField(blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(fields=["agent", "created_at"]),
            models.Index(fields=["transaction_type", "status"]),
            models.Index(fields=["source_account", "destination_account"]),
        ]

    def __str__(self) -> str:
        return f"{self.transaction_type} {self.amount} ({self.status})"

    @staticmethod
    def new_local_reference() -> uuid.UUID:
        return uuid.uuid4()

    @staticmethod
    def new_idempotency_key() -> uuid.UUID:
        return uuid.uuid4()