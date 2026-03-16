from __future__ import annotations

from typing import Any

from django.db import models, transaction
from django.utils import timezone

from audit.services import log_action
from customers.models import AccountOpeningRequest, Customer
from integrations.services import InstafinService


def create_or_update_customer(payload: dict[str, Any]) -> Customer:
    customer, _ = Customer.objects.update_or_create(
        id_number=payload["id_number"],
        defaults={
            "full_name": payload.get("full_name", ""),
            "phone_number": payload.get("phone_number", ""),
            "id_type": payload.get("id_type", ""),
            "date_of_birth": payload.get("date_of_birth"),
            "gender": payload.get("gender"),
            "address": payload.get("address"),
        },
    )
    return customer


def submit_account_opening(
    *,
    agent,
    payload: dict[str, Any],
    local_reference: str,
    idempotency_key: str,
    photo=None,
    signature=None,
    id_front=None,
    id_back=None,
    request=None,
) -> AccountOpeningRequest:
    service = InstafinService()
    with transaction.atomic():
        customer = create_or_update_customer(payload)
        existing = AccountOpeningRequest.objects.filter(
            models.Q(local_reference=local_reference) | models.Q(idempotency_key=idempotency_key)
        ).first()
        if existing:
            return existing
        account_request = AccountOpeningRequest.objects.create(
            agent=agent,
            customer=customer,
            payload=payload,
            status=AccountOpeningRequest.Status.SUBMITTED,
            submitted_at=timezone.now(),
            local_reference=local_reference,
            idempotency_key=idempotency_key,
        )
        if photo:
            account_request.photo = photo
        if signature:
            account_request.signature = signature
        if id_front:
            account_request.id_front = id_front
        if id_back:
            account_request.id_back = id_back
        if photo or signature or id_front or id_back:
            account_request.save(update_fields=["photo", "signature", "id_front", "id_back", "updated_at"])

        duplicate = service.find_customer_by_identifiers(
            phone_number=payload.get("phone_number", ""),
            id_number=payload.get("id_number", ""),
        )
        if duplicate.success and duplicate.payload:
            account_request.status = AccountOpeningRequest.Status.REJECTED
            account_request.rejected_at = timezone.now()
            account_request.save(update_fields=["status", "rejected_at", "updated_at"])
            log_action(
                action="ACCOUNT_OPENING_DUPLICATE",
                entity_type="AccountOpeningRequest",
                entity_id=account_request.id,
                actor=agent,
                request=request,
                metadata={"duplicate": duplicate.payload},
            )
            return account_request

        response = service.submit_account_opening(payload, idempotency_key=idempotency_key)
        if response.success and response.payload:
            account_request.status = AccountOpeningRequest.Status.APPROVED
            account_request.approved_at = timezone.now()
            account_request.instafin_cif = response.payload.get("cif")
            account_request.instafin_account_number = response.payload.get("accountNumber")
            account_request.save(
                update_fields=[
                    "status",
                    "approved_at",
                    "instafin_cif",
                    "instafin_account_number",
                    "updated_at",
                ]
            )
            log_action(
                action="ACCOUNT_OPENING_APPROVED",
                entity_type="AccountOpeningRequest",
                entity_id=account_request.id,
                actor=agent,
                request=request,
            )
        else:
            account_request.status = AccountOpeningRequest.Status.REJECTED
            account_request.rejected_at = timezone.now()
            account_request.save(update_fields=["status", "rejected_at", "updated_at"])
            log_action(
                action="ACCOUNT_OPENING_FAILED",
                entity_type="AccountOpeningRequest",
                entity_id=account_request.id,
                actor=agent,
                request=request,
                metadata={"error": response.error},
            )
        return account_request
