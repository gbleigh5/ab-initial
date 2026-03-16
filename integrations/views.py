from django.contrib.auth import get_user_model
from rest_framework import status, views
from rest_framework.response import Response

from core.permissions import IsRole
from integrations.serializers import (
    AccountValidationSerializer,
    BalanceInquirySerializer,
    CustomerProfileSerializer,
    CustomerSearchSerializer,
)
from integrations.services import InstafinService

User = get_user_model()


class AccountValidationView(views.APIView):
    permission_classes = [
        IsRole(
            User.Role.AGENT,
            User.Role.BANK_ADMIN,
            User.Role.SUPER_ADMIN,
            User.Role.AUDITOR,
        )
    ]

    def post(self, request):
        serializer = AccountValidationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = InstafinService()
        response = service.validate_account(serializer.validated_data["account_number"])
        if not response.success:
            return Response({"detail": response.error}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(response.payload or {}, status=status.HTTP_200_OK)


class BalanceInquiryView(views.APIView):
    permission_classes = AccountValidationView.permission_classes

    def post(self, request):
        serializer = BalanceInquirySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = InstafinService()
        response = service.balance_inquiry(serializer.validated_data["account_number"])
        if not response.success:
            return Response({"detail": response.error}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(response.payload or {}, status=status.HTTP_200_OK)


class CustomerSearchView(views.APIView):
    permission_classes = AccountValidationView.permission_classes

    def post(self, request):
        serializer = CustomerSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = InstafinService()
        response = service.find_customer_by_identifiers(
            phone_number=serializer.validated_data["phone_number"],
            id_number=serializer.validated_data["id_number"],
        )
        if not response.success:
            return Response({"detail": response.error}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(response.payload or {}, status=status.HTTP_200_OK)


class CustomerProfileView(views.APIView):
    permission_classes = AccountValidationView.permission_classes

    def post(self, request):
        serializer = CustomerProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = InstafinService()
        response = service.get_customer_profile(serializer.validated_data["customer_id"])
        if not response.success:
            return Response({"detail": response.error}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(response.payload or {}, status=status.HTTP_200_OK)
