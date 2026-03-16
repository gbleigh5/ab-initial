from rest_framework import viewsets

from core.permissions import IsAdminOrAuditor
from fees.models import FeeTransaction, TransactionFeeConfig
from fees.serializers import FeeTransactionSerializer, TransactionFeeConfigSerializer


class TransactionFeeConfigViewSet(viewsets.ModelViewSet):
    queryset = TransactionFeeConfig.objects.all()
    serializer_class = TransactionFeeConfigSerializer
    permission_classes = [IsAdminOrAuditor]


class FeeTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = FeeTransaction.objects.select_related("transaction", "posted_by")
    serializer_class = FeeTransactionSerializer
    permission_classes = [IsAdminOrAuditor]
