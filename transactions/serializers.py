from rest_framework import serializers

from transactions.models import Transaction


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            "id",
            "agent",
            "customer",
            "transaction_type",
            "status",
            "amount",
            "currency",
            "source_account",
            "destination_account",
            "local_reference",
            "idempotency_key",
            "instafin_reference",
            "otp_transaction",
            "failure_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class TransactionCreateSerializer(serializers.Serializer):
    customer = serializers.UUIDField(required=False)
    amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    currency = serializers.CharField(max_length=8, required=False, default="KES")
    source_account = serializers.CharField(max_length=64)
    destination_account = serializers.CharField(max_length=64, required=False, allow_null=True)
    local_reference = serializers.UUIDField(required=False)
    idempotency_key = serializers.UUIDField(required=False)
    otp_reference = serializers.CharField(max_length=64)
    otp_code = serializers.CharField(max_length=16)

    def validate(self, attrs):
        transaction_type = self.context.get("transaction_type")
        if transaction_type == Transaction.Type.TRANSFER and not attrs.get("destination_account"):
            raise serializers.ValidationError({"destination_account": "Required for transfers."})
        if attrs.get("amount") is not None and attrs["amount"] <= 0:
            raise serializers.ValidationError({"amount": "Amount must be greater than zero."})
        if not attrs.get("local_reference"):
            attrs["local_reference"] = Transaction.new_local_reference()
        if not attrs.get("idempotency_key"):
            attrs["idempotency_key"] = Transaction.new_idempotency_key()
        return attrs
