from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from core.permissions import IsRole
from core.serializers import UserProfileSerializer

def home(request):
    return JsonResponse(
        {
            "service": "Agency Banking API",
            "status": "ok",
            "timestamp": timezone.now().isoformat(),
        }
    )


def ui_login(request):
    return render(request, "ui/login.html")


def ui_dashboard(request):
    return render(request, "ui/dashboard.html")


def ui_agents(request):
    return render(request, "ui/agents.html")


def ui_customers(request):
    return render(request, "ui/customers.html")


def ui_account_opening(request):
    return render(request, "ui/account_opening.html")


def ui_transactions(request):
    return render(request, "ui/transactions.html")


def ui_fees(request):
    return render(request, "ui/fees.html")


def ui_offline(request):
    return render(request, "ui/offline.html")


def ui_audit(request):
    return render(request, "ui/audit.html")


def ui_otp(request):
    return render(request, "ui/otp.html")


def ui_integrations(request):
    return render(request, "ui/integrations.html")


def ui_settings(request):
    return render(request, "ui/settings.html")


def ui_sms_settings(request):
    return render(request, "ui/sms_settings.html")


def ui_security_settings(request):
    return render(request, "ui/security_settings.html")


def ui_system_settings(request):
    return render(request, "ui/system_settings.html")


@api_view(["GET"])
@permission_classes([IsRole("SUPER_ADMIN", "BANK_ADMIN", "AGENT", "AUDITOR")])
def user_profile(request):
    serializer = UserProfileSerializer(request.user)
    return Response(serializer.data, status=status.HTTP_200_OK)
