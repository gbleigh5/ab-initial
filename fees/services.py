from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils import timezone

from fees.models import FeeTransaction, TransactionFeeConfig


def calculate_fee(transaction_type: str, amount: Decimal) -> tuple[Decimal, Decimal, Decimal]:
    now = timezone.now()
    config = (
        TransactionFeeConfig.objects.filter(
            transaction_type=transaction_type,
            is_active=True,
            effective_from__lte=now,
        )
        .filter(models.Q(effective_to__isnull=True) | models.Q(effective_to__gte=now))
        .order_by("-effective_from")
        .first()
    )
    if not config:
        return Decimal("0"), Decimal("0"), Decimal("0")
    if config.fee_type == TransactionFeeConfig.FeeType.FLAT:
        fee_amount = config.fee_value
    else:
        fee_amount = (amount * config.fee_value) / Decimal("100")
    agent_share = (fee_amount * config.agent_share_ratio) / Decimal("100")
    bank_share = fee_amount - agent_share
    return fee_amount, agent_share, bank_share


def create_fee_transaction(*, transaction, posted_by) -> FeeTransaction | None:
    fee_amount, agent_share, bank_share = calculate_fee(transaction.transaction_type, transaction.amount)
    if fee_amount <= 0:
        return None
    return FeeTransaction.objects.create(
        transaction=transaction,
        fee_amount=fee_amount,
        agent_share_amount=agent_share,
        bank_share_amount=bank_share,
        currency=transaction.currency,
        posted_by=posted_by,
    )
