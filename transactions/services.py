from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import transaction as db_transaction
from django.db.models import Sum
from django.utils import timezone

from agents.models import Agent, AgentOperationalAccount
from audit.services import log_action
from fees.services import create_fee_transaction
from integrations.services import InstafinService
from otp.models import OTPTransaction
from otp.services import verify_otp
from transactions.models import Transaction


def _get_agent_profile(agent_user) -> Agent:
    try:
        return Agent.objects.select_related("user").get(user=agent_user)
    except Agent.DoesNotExist as exc:
        raise ValueError("Agent profile not found") from exc


def _check_daily_limit(agent_profile: Agent, amount: Decimal) -> None:
    if agent_profile.daily_limit <= 0:
        return
    start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    total = (
        Transaction.objects.filter(
            agent=agent_profile.user,
            status=Transaction.Status.SUCCESS,
            created_at__gte=start,
        ).aggregate(total=Sum("amount"))
    )["total"] or Decimal("0")
    if total + amount > agent_profile.daily_limit:
        raise ValueError("Daily transaction limit exceeded")


def _check_minimum_float(
    agent_profile: Agent,
    amount: Decimal,
    transaction_type: str,
    operational_account: AgentOperationalAccount | None = None,
) -> None:
    if operational_account is None:
        try:
            operational_account = AgentOperationalAccount.objects.get(agent=agent_profile)
        except AgentOperationalAccount.DoesNotExist as exc:
            if transaction_type == Transaction.Type.WITHDRAWAL:
                raise ValueError("Agent operational account not configured") from exc
            return
    if transaction_type == Transaction.Type.WITHDRAWAL:
        if not operational_account.has_minimum_float(amount):
            raise ValueError("Agent minimum float balance not met for withdrawal")
        return
    if operational_account.current_balance < agent_profile.minimum_float_balance:
        raise ValueError("Agent minimum float balance not met")


def _verify_otp(reference: str, code: str, purpose: str) -> OTPTransaction:
    if not reference or not code:
        raise ValueError("OTP reference and code are required")
    try:
        otp = OTPTransaction.objects.get(reference=reference)
    except OTPTransaction.DoesNotExist as exc:
        raise ValueError("OTP not found") from exc
    if otp.purpose != purpose:
        raise ValueError("OTP purpose mismatch")
    if not verify_otp(otp, code):
        raise ValueError("Invalid or expired OTP")
    return otp


def _post_fee(
    *,
    service: InstafinService,
    transaction: Transaction,
    posted_by,
    request=None,
) -> None:
    fee_transaction = create_fee_transaction(transaction=transaction, posted_by=posted_by)
    if not fee_transaction:
        return
    response = service.debit_account(
        transaction.source_account,
        str(fee_transaction.fee_amount),
        idempotency_key=f"{transaction.idempotency_key}-fee",
    )
    if response.success:
        fee_transaction.instafin_reference = (response.payload or {}).get("reference")
        fee_transaction.save(update_fields=["instafin_reference", "updated_at"])
    else:
        log_action(
            action="FEE_POST_FAILED",
            entity_type="Transaction",
            entity_id=transaction.id,
            actor=posted_by,
            request=request,
            metadata={"error": response.error},
        )


def process_transaction(
    *,
    agent,
    transaction_type: str,
    amount: Decimal,
    source_account: str,
    destination_account: str | None,
    currency: str,
    local_reference: str,
    idempotency_key: str,
    otp_reference: str,
    otp_code: str,
    customer=None,
    request=None,
) -> tuple[Transaction, bool]:
    if amount is None:
        raise ValueError("Amount is required")
    if not isinstance(amount, Decimal):
        amount = Decimal(str(amount))
    if not source_account:
        raise ValueError("Source account is required")
    existing = Transaction.objects.filter(local_reference=local_reference).first()
    if existing:
        return existing, False
    existing = Transaction.objects.filter(idempotency_key=idempotency_key).first()
    if existing:
        return existing, False

    agent_profile = _get_agent_profile(agent)
    if not agent_profile.is_active:
        raise ValueError("Agent is inactive")
    operational_account = None
    if transaction_type == Transaction.Type.WITHDRAWAL:
        try:
            operational_account = AgentOperationalAccount.objects.get(agent=agent_profile)
        except AgentOperationalAccount.DoesNotExist as exc:
            raise ValueError("Agent operational account not configured") from exc
        if not destination_account:
            destination_account = operational_account.account_number
    _check_minimum_float(
        agent_profile,
        amount,
        transaction_type,
        operational_account=operational_account,
    )
    _check_daily_limit(agent_profile, amount)

    if transaction_type == Transaction.Type.TRANSFER and not destination_account:
        raise ValueError("Destination account is required for transfers")
    otp = _verify_otp(otp_reference, otp_code, transaction_type)
    service = InstafinService()

    with db_transaction.atomic():
        transaction_obj = Transaction.objects.create(
            agent=agent,
            customer=customer,
            transaction_type=transaction_type,
            status=Transaction.Status.PENDING,
            amount=amount,
            currency=currency,
            source_account=source_account,
            destination_account=destination_account,
            local_reference=local_reference,
            idempotency_key=idempotency_key,
            otp_transaction=otp,
        )

        if transaction_type == Transaction.Type.DEPOSIT:
            response = service.credit_account(
                source_account,
                str(amount),
                idempotency_key=idempotency_key,
            )
        elif transaction_type == Transaction.Type.WITHDRAWAL:
            response = service.transfer(
                source_account,
                destination_account,
                str(amount),
                idempotency_key=idempotency_key,
            )
        else:
            response = service.transfer(
                source_account,
                destination_account,
                str(amount),
                idempotency_key=idempotency_key,
            )

        if response.success:
            transaction_obj.status = Transaction.Status.SUCCESS
            transaction_obj.instafin_reference = (response.payload or {}).get("reference")
            transaction_obj.save(update_fields=["status", "instafin_reference", "updated_at"])
            _post_fee(service=service, transaction=transaction_obj, posted_by=agent, request=request)
            log_action(
                action="TRANSACTION_SUCCESS",
                entity_type="Transaction",
                entity_id=transaction_obj.id,
                actor=agent,
                request=request,
                metadata={"type": transaction_type},
            )
        else:
            transaction_obj.status = Transaction.Status.FAILED
            transaction_obj.failure_reason = response.error
            transaction_obj.save(update_fields=["status", "failure_reason", "updated_at"])
            log_action(
                action="TRANSACTION_FAILED",
                entity_type="Transaction",
                entity_id=transaction_obj.id,
                actor=agent,
                request=request,
                metadata={"error": response.error, "type": transaction_type},
            )

    return transaction_obj, True


def build_receipt_payload(transaction: Transaction) -> dict[str, Any]:
    fee_transaction = getattr(transaction, "fee_transaction", None)
    lines = [
        "Diaconia MDI Agency Banking",
        f"Type: {transaction.transaction_type}",
        f"Amount: {transaction.amount} {transaction.currency}",
        f"From: {transaction.source_account}",
    ]
    if transaction.destination_account:
        lines.append(f"To: {transaction.destination_account}")
    if fee_transaction:
        lines.append(f"Fee: {fee_transaction.fee_amount} {fee_transaction.currency}")
        lines.append(
            f"Agent Share: {fee_transaction.agent_share_amount} {fee_transaction.currency}"
        )
        lines.append(
            f"Bank Share: {fee_transaction.bank_share_amount} {fee_transaction.currency}"
        )
    lines.append(f"Status: {transaction.status}")
    lines.append(f"Reference: {transaction.local_reference}")
    if transaction.instafin_reference:
        lines.append(f"Core Ref: {transaction.instafin_reference}")
    lines.append(f"Date: {transaction.created_at:%Y-%m-%d %H:%M:%S}")
    return {
        "transaction_id": str(transaction.id),
        "status": transaction.status,
        "local_reference": str(transaction.local_reference),
        "instafin_reference": transaction.instafin_reference,
        "lines": lines,
        "printable_text": "\n".join(lines),
    }
