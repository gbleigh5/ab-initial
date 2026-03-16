from django.contrib.auth import get_user_model
from rest_framework import status, viewsets
from rest_framework.response import Response

from core.permissions import IsAdminOrAuditor, IsRole
from customers.models import AccountOpeningRequest, Customer
from customers.serializers import AccountOpeningRequestSerializer, CustomerSerializer
from customers.services import submit_account_opening

User = get_user_model()


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [IsAdminOrAuditor]


class AccountOpeningRequestViewSet(viewsets.ModelViewSet):
    queryset = AccountOpeningRequest.objects.select_related("agent", "customer")
    serializer_class = AccountOpeningRequestSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if getattr(user, "role", None) == User.Role.AGENT:
            return queryset.filter(agent=user)
        return queryset

    def get_permissions(self):
        if getattr(self.request.user, "role", None) == User.Role.AGENT:
            return [IsRole(User.Role.AGENT)]
        return [IsAdminOrAuditor()]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        account_request = submit_account_opening(
            agent=request.user,
            payload=data["payload"],
            local_reference=data["local_reference"],
            idempotency_key=data["idempotency_key"],
            photo=data.get("photo"),
            signature=data.get("signature"),
            id_front=data.get("id_front"),
            id_back=data.get("id_back"),
            request=request,
        )
        output_serializer = self.get_serializer(account_request)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)