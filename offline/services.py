from __future__ import annotations

from typing import Any

from django.db import transaction as db_transaction
from django.utils import timezone

from audit.services import log_action
from customers.models import Customer
from customers.services import create_or_update_customer, submit_account_opening
from offline.models import OfflineQueueItem
from transactions.models import Transaction
from transactions.services import process_transaction


def process_offline_item(*, item: OfflineQueueItem, request=None) -> OfflineQueueItem:
    item.attempts += 1
    item.last_attempt_at = timezone.now()
    item.save(update_fields=["attempts", "last_attempt_at", "updated_at"])

    try:
        with db_transaction.atomic():
            if item.item_type == OfflineQueueItem.ItemType.ACCOUNT_OPENING:
                account_request = submit_account_opening(
                    agent=item.agent,
                    payload=item.payload,
                    local_reference=item.local_reference,
                    idempotency_key=item.idempotency_key,
                    request=request,
                )
                item.status = OfflineQueueItem.Status.PROCESSED
                item.response_payload = {
                    "account_request_id": str(account_request.id),
                    "status": account_request.status,
                }
            elif item.item_type == OfflineQueueItem.ItemType.CUSTOMER_PROFILE:
                customer = create_or_update_customer(item.payload)
                item.status = OfflineQueueItem.Status.PROCESSED
                item.response_payload = {"customer_id": str(customer.id)}
            elif item.item_type == OfflineQueueItem.ItemType.TRANSACTION:
                payload = item.payload
                customer = None
                customer_id = payload.get("customer")
                if customer_id:
                    customer = Customer.objects.filter(id=customer_id).first()
                transaction_obj, _ = process_transaction(
                    agent=item.agent,
                    transaction_type=payload.get("transaction_type", Transaction.Type.DEPOSIT),
                    amount=payload.get("amount"),
                    source_account=payload.get("source_account"),
                    destination_account=payload.get("destination_account"),
                    currency=payload.get("currency", "KES"),
                    local_reference=item.local_reference,
                    idempotency_key=item.idempotency_key,
                    otp_reference=payload.get("otp_reference"),
                    otp_code=payload.get("otp_code"),
                    customer=customer,
                    request=request,
                )
                item.status = OfflineQueueItem.Status.PROCESSED
                item.response_payload = {
                    "transaction_id": str(transaction_obj.id),
                    "status": transaction_obj.status,
                }
            else:
                raise ValueError("Unsupported offline item type")

            item.failure_reason = None
            item.save(update_fields=["status", "response_payload", "failure_reason", "updated_at"])
            log_action(
                action="OFFLINE_ITEM_PROCESSED",
                entity_type="OfflineQueueItem",
                entity_id=item.id,
                actor=item.agent,
                request=request,
                metadata={"item_type": item.item_type},
            )
    except Exception as exc:  # noqa: BLE001 - keep failure reason for audit
        item.status = OfflineQueueItem.Status.FAILED
        item.failure_reason = str(exc)
        item.save(update_fields=["status", "failure_reason", "updated_at"])
        log_action(
            action="OFFLINE_ITEM_FAILED",
            entity_type="OfflineQueueItem",
            entity_id=item.id,
            actor=item.agent,
            request=request,
            metadata={"error": str(exc)},
        )

    return item
