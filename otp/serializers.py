from rest_framework import serializers

from otp.models import OTPTransaction


class OTPRequestSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=32)
    purpose = serializers.ChoiceField(choices=OTPTransaction.Purpose.choices)


class OTPVerifySerializer(serializers.Serializer):
    reference = serializers.UUIDField()
    code = serializers.CharField(max_length=16)


class OTPTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = OTPTransaction
        fields = [
            "id",
            "phone_number",
            "purpose",
            "status",
            "expires_at",
            "verified_at",
            "attempts",
            "reference",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
