from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import uuid
import requests
from django.conf import settings
from django.utils import timezone


@dataclass
class InstafinResponse:
    success: bool
    reference: str | None = None
    payload: dict[str, Any] | None = None
    error: str | None = None


class InstafinService:
    def __init__(self) -> None:
        self.base_url = settings.INSTAFIN_BASE_URL.rstrip("/")
        self.api_key = settings.INSTAFIN_API_KEY
        self.timeout = settings.INSTAFIN_TIMEOUT_SECONDS
        self.max_retries = settings.INSTAFIN_MAX_RETRIES
        self.dry_run = settings.INSTAFIN_DRY_RUN

    def _headers(self, idempotency_key: str | None = None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    def _request(
        self, method: str, path: str, *, payload: dict[str, Any] | None = None, idempotency_key: str | None = None
    ) -> InstafinResponse:
        if self.dry_run:
            return self._dry_run_response(method, path, payload=payload, idempotency_key=idempotency_key)
        url = f"{self.base_url}{path}"
        last_error = None
        for _ in range(self.max_retries):
            try:
                response = requests.request(
                    method,
                    url,
                    json=payload,
                    headers=self._headers(idempotency_key),
                    timeout=self.timeout,
                )
                if 200 <= response.status_code < 300:
                    return InstafinResponse(success=True, payload=response.json())
                last_error = f"{response.status_code}: {response.text}"
            except requests.RequestException as exc:
                last_error = str(exc)
        return InstafinResponse(success=False, error=last_error)

    def _dry_run_response(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> InstafinResponse:
        reference = f"DRY-{uuid.uuid4().hex[:12].upper()}"
        payload = payload or {}
        if path.startswith("/accounts/") and path.endswith("/balance"):
            account_number = path.split("/accounts/")[-1].split("/")[0]
            return InstafinResponse(
                success=True,
                payload={
                    "accountNumber": account_number,
                    "availableBalance": "25000.00",
                    "currency": "KES",
                    "reference": reference,
                },
            )
        if path.startswith("/accounts/") and method.upper() == "GET":
            account_number = path.split("/accounts/")[-1]
            return InstafinResponse(
                success=True,
                payload={
                    "accountNumber": account_number,
                    "status": "ACTIVE",
                    "currency": "KES",
                    "reference": reference,
                },
            )
        if path == "/transactions/debit":
            return InstafinResponse(success=True, payload={"reference": reference, "type": "DEBIT"})
        if path == "/transactions/credit":
            return InstafinResponse(success=True, payload={"reference": reference, "type": "CREDIT"})
        if path == "/transactions/transfer":
            return InstafinResponse(success=True, payload={"reference": reference, "type": "TRANSFER"})
        if path == "/customers/search":
            phone = payload.get("phoneNumber") or payload.get("phone_number") or ""
            id_number = payload.get("idNumber") or payload.get("id_number") or ""
            return InstafinResponse(
                success=True,
                payload={
                    "matched": False,
                    "phoneNumber": phone,
                    "idNumber": id_number,
                    "reference": reference,
                },
            )
        if path.startswith("/customers/") and method.upper() == "GET":
            customer_id = path.split("/customers/")[-1]
            return InstafinResponse(
                success=True,
                payload={
                    "customerId": customer_id,
                    "fullName": "Dry Run Customer",
                    "phoneNumber": "0700000000",
                    "idNumber": "DRY123456",
                    "reference": reference,
                },
            )
        if path == "/accounts/opening":
            return InstafinResponse(
                success=True,
                payload={
                    "cif": f"CIF-{uuid.uuid4().hex[:8].upper()}",
                    "accountNumber": f"DRY{uuid.uuid4().hex[:10].upper()}",
                    "reference": reference,
                    "idempotencyKey": idempotency_key,
                },
            )
        return InstafinResponse(
            success=False,
            error=f"Dry-run stub not implemented for {method} {path}",
        )

    def validate_account(self, account_number: str) -> InstafinResponse:
        return self._request("GET", f"/accounts/{account_number}")

    def balance_inquiry(self, account_number: str) -> InstafinResponse:
        return self._request("GET", f"/accounts/{account_number}/balance")

    def debit_account(
        self, account_number: str, amount: str, *, idempotency_key: str
    ) -> InstafinResponse:
        payload = {"accountNumber": account_number, "amount": amount}
        return self._request("POST", "/transactions/debit", payload=payload, idempotency_key=idempotency_key)

    def credit_account(
        self, account_number: str, amount: str, *, idempotency_key: str
    ) -> InstafinResponse:
        payload = {"accountNumber": account_number, "amount": amount}
        return self._request("POST", "/transactions/credit", payload=payload, idempotency_key=idempotency_key)

    def transfer(
        self, source_account: str, destination_account: str, amount: str, *, idempotency_key: str
    ) -> InstafinResponse:
        payload = {
            "sourceAccount": source_account,
            "destinationAccount": destination_account,
            "amount": amount,
        }
        return self._request("POST", "/transactions/transfer", payload=payload, idempotency_key=idempotency_key)

    def find_customer_by_identifiers(self, phone_number: str, id_number: str) -> InstafinResponse:
        payload = {"phoneNumber": phone_number, "idNumber": id_number}
        return self._request("POST", "/customers/search", payload=payload)

    def get_customer_profile(self, customer_id: str) -> InstafinResponse:
        return self._request("GET", f"/customers/{customer_id}")

    def submit_account_opening(self, payload: dict[str, Any], *, idempotency_key: str) -> InstafinResponse:
        payload["submittedAt"] = timezone.now().isoformat()
        return self._request("POST", "/accounts/opening", payload=payload, idempotency_key=idempotency_key)
