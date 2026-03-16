from django.conf import settings


def send_otp_sms(phone_number: str, message: str) -> bool:
    provider = settings.OTP_SMS_PROVIDER if hasattr(settings, "OTP_SMS_PROVIDER") else "noop"
    if provider == "noop":
        return True
    raise NotImplementedError("SMS provider integration not configured.")
