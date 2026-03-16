from rest_framework import serializers

from core.models import User


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "role", "first_name", "last_name", "email"]
        read_only_fields = fields
