from django.contrib.auth import get_user_model
from rest_framework import serializers

from agents.models import Agent, AgentOperationalAccount

User = get_user_model()


class AgentUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "phone_number", "role"]
        read_only_fields = ["id", "role"]


class AgentSerializer(serializers.ModelSerializer):
    user = AgentUserSerializer(read_only=True)

    class Meta:
        model = Agent
        fields = [
            "id",
            "user",
            "agent_code",
            "branch_code",
            "is_active",
            "daily_limit",
            "minimum_float_balance",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class AgentOperationalAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentOperationalAccount
        fields = [
            "id",
            "agent",
            "account_number",
            "current_balance",
            "last_balance_sync_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
