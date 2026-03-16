from rest_framework import serializers

from fees.models import FeeTransaction, TransactionFeeConfig


class TransactionFeeConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransactionFeeConfig
        fields = [
            "id",
            "transaction_type",
            "fee_type",
            "fee_value",
            "agent_share_ratio",
            "bank_share_ratio",
            "is_active",
            "effective_from",
            "effective_to",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class FeeTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeeTransaction
        fields = [
            "id",
            "transaction",
            "fee_amount",
            "agent_share_amount",
            "bank_share_amount",
            "currency",
            "instafin_reference",
            "posted_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
