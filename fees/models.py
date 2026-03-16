from decimal import Decimal

from django.conf import settings
from django.db import models

from core.models import BaseModel
from transactions.models import Transaction


class TransactionFeeConfig(BaseModel):
    class TransactionType(models.TextChoices):
        DEPOSIT = "DEPOSIT", "Deposit"
        WITHDRAWAL = "WITHDRAWAL", "Withdrawal"
        TRANSFER = "TRANSFER", "Transfer"

    class FeeType(models.TextChoices):
        FLAT = "FLAT", "Flat"
        PERCENTAGE = "PERCENTAGE", "Percentage"

    transaction_type = models.CharField(max_length=16, choices=TransactionType.choices)
    fee_type = models.CharField(max_length=16, choices=FeeType.choices)
    fee_value = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    agent_share_ratio = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00")
    )
    bank_share_ratio = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00")
    )
    is_active = models.BooleanField(default=True)
    effective_from = models.DateTimeField()
    effective_to = models.DateTimeField(blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(fields=["transaction_type", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.transaction_type} {self.fee_type} {self.fee_value}"


class FeeTransaction(BaseModel):
    transaction = models.OneToOneField(
        Transaction, on_delete=models.CASCADE, related_name="fee_transaction"
    )
    fee_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    agent_share_amount = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    bank_share_amount = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    currency = models.CharField(max_length=8, default="KES")
    instafin_reference = models.CharField(max_length=128, blank=True, null=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="fee_posts"
    )

    def __str__(self) -> str:
        return f"Fee {self.fee_amount} for {self.transaction_id}"
