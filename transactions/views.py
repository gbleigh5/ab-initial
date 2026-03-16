from django.contrib.auth import get_user_model
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.permissions import IsAdminOrAuditor, IsRole
from customers.models import Customer
from transactions.models import Transaction
from transactions.serializers import TransactionCreateSerializer, TransactionSerializer
from transactions.services import build_receipt_payload, process_transaction

User = get_user_model()


class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Transaction.objects.select_related("agent", "customer", "otp_transaction")
    serializer_class = TransactionSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        if getattr(user, "role", None) == User.Role.AGENT:
            return queryset.filter(agent=user)
        if getattr(user, "role", None) in {
            User.Role.SUPER_ADMIN,
            User.Role.BANK_ADMIN,
            User.Role.AUDITOR,
        }:
            return queryset
        return queryset.none()

    def get_permissions(self):
        if self.action in {"deposit", "withdraw", "transfer"}:
            return [IsRole(User.Role.AGENT)]
        if getattr(self.request.user, "role", None) == User.Role.AGENT:
            return [IsRole(User.Role.AGENT)]
        return [IsAdminOrAuditor()]

    @action(detail=False, methods=["post"])
    def deposit(self, request):
        return self._handle_transaction(request, Transaction.Type.DEPOSIT)

    @action(detail=False, methods=["post"])
    def withdraw(self, request):
        return self._handle_transaction(request, Transaction.Type.WITHDRAWAL)

    @action(detail=False, methods=["post"])
    def transfer(self, request):
        return self._handle_transaction(request, Transaction.Type.TRANSFER)

    def _handle_transaction(self, request, transaction_type: str):
        serializer = TransactionCreateSerializer(
            data=request.data, context={"transaction_type": transaction_type}
        )
        serializer.is_valid(raise_exception=True)
        customer = None
        customer_id = serializer.validated_data.get("customer")
        if customer_id:
            customer = Customer.objects.filter(id=customer_id).first()
        try:
            transaction_obj, created = process_transaction(
                agent=request.user,
                transaction_type=transaction_type,
                amount=serializer.validated_data["amount"],
                source_account=serializer.validated_data["source_account"],
                destination_account=serializer.validated_data.get("destination_account"),
                currency=serializer.validated_data["currency"],
                local_reference=serializer.validated_data["local_reference"],
                idempotency_key=serializer.validated_data["idempotency_key"],
                otp_reference=serializer.validated_data["otp_reference"],
                otp_code=serializer.validated_data["otp_code"],
                customer=customer,
                request=request,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(TransactionSerializer(transaction_obj).data, status=response_status)

    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        transaction_obj = self.get_object()
        return Response(build_receipt_payload(transaction_obj), status=status.HTTP_200_OK)
