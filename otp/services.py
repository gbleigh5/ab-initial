from __future__ import annotations

import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone

from otp.models import OTPTransaction


def generate_otp() -> str:
    length = settings.OTP_CODE_LENGTH
    return "".join(secrets.choice("0123456789") for _ in range(length))


def create_otp(phone_number: str, purpose: str) -> tuple[OTPTransaction, str]:
    code = generate_otp()
    otp = OTPTransaction.objects.create(
        phone_number=phone_number,
        purpose=purpose,
        otp_hash=make_password(code),
        expires_at=timezone.now() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES),
    )
    return otp, code


def verify_otp(otp: OTPTransaction, code: str) -> bool:
    if otp.mark_expired_if_needed():
        return False
    if otp.status != OTPTransaction.Status.PENDING:
        return False
    if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
        otp.status = OTPTransaction.Status.FAILED
        otp.save(update_fields=["status", "updated_at"])
        return False
    otp.attempts += 1
    if check_password(code, otp.otp_hash):
        otp.status = OTPTransaction.Status.VERIFIED
        otp.verified_at = timezone.now()
        otp.save(update_fields=["status", "verified_at", "attempts", "updated_at"])
        return True
    otp.save(update_fields=["attempts", "updated_at"])
    return False
