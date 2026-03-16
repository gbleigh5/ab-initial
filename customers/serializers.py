import uuid

from rest_framework import serializers

from customers.models import AccountOpeningRequest, Customer


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            "id",
            "full_name",
            "phone_number",
            "id_type",
            "id_number",
            "date_of_birth",
            "gender",
            "address",
            "instafin_customer_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "instafin_customer_id", "created_at", "updated_at"]


class AccountOpeningRequestSerializer(serializers.ModelSerializer):
    local_reference = serializers.UUIDField(required=False)
    idempotency_key = serializers.UUIDField(required=False, write_only=True)

    class Meta:
        model = AccountOpeningRequest
        fields = [
            "id",
            "agent",
            "customer",
            "status",
            "local_reference",
            "payload",
            "submitted_at",
            "approved_at",
            "rejected_at",
            "instafin_cif",
            "instafin_account_number",
            "photo",
            "signature",
            "id_front",
            "id_back",
            "idempotency_key",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "agent",
            "customer",
            "status",
            "submitted_at",
            "approved_at",
            "rejected_at",
            "instafin_cif",
            "instafin_account_number",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        if not attrs.get("local_reference"):
            attrs["local_reference"] = uuid.uuid4()
        if not attrs.get("idempotency_key"):
            attrs["idempotency_key"] = uuid.uuid4()
        return attrs

    def validate_payload(self, payload):
        required_fields = ["full_name", "phone_number", "id_type", "id_number"]
        missing = [field for field in required_fields if not payload.get(field)]
        if missing:
            raise serializers.ValidationError(
                f"Missing required fields: {', '.join(missing)}"
            )
        return payload