from rest_framework import serializers


class AccountValidationSerializer(serializers.Serializer):
    account_number = serializers.CharField(max_length=64)


class BalanceInquirySerializer(serializers.Serializer):
    account_number = serializers.CharField(max_length=64)


class CustomerSearchSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=32)
    id_number = serializers.CharField(max_length=64)


class CustomerProfileSerializer(serializers.Serializer):
    customer_id = serializers.CharField(max_length=64)
