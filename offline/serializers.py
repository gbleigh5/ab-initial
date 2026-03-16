import uuid

from rest_framework import serializers

from offline.models import OfflineQueueItem


class OfflineQueueItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfflineQueueItem
        fields = [
            "id",
            "agent",
            "item_type",
            "local_reference",
            "idempotency_key",
            "payload",
            "status",
            "response_payload",
            "failure_reason",
            "attempts",
            "last_attempt_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "agent",
            "status",
            "response_payload",
            "failure_reason",
            "attempts",
            "last_attempt_at",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        if not attrs.get("local_reference"):
            attrs["local_reference"] = OfflineQueueItem.new_local_reference()
        if not attrs.get("idempotency_key"):
            attrs["idempotency_key"] = uuid.uuid4()
        return attrs
