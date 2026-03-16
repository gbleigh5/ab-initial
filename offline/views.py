from django.contrib.auth import get_user_model
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.permissions import IsAdminOrAuditor, IsRole
from offline.models import OfflineQueueItem
from offline.serializers import OfflineQueueItemSerializer
from offline.services import process_offline_item


User = get_user_model()


class OfflineQueueItemViewSet(viewsets.ModelViewSet):
    queryset = OfflineQueueItem.objects.select_related("agent")
    serializer_class = OfflineQueueItemSerializer

    def get_queryset(self):
        user = self.request.user
        if getattr(user, "role", None) == User.Role.AGENT:
            return self.queryset.filter(agent=user)
        return self.queryset

    def get_permissions(self):
        if getattr(self.request.user, "role", None) == User.Role.AGENT:
            return [IsRole(User.Role.AGENT)]
        return [IsAdminOrAuditor()]

    def perform_create(self, serializer):
        serializer.save(agent=self.request.user)

    @action(detail=True, methods=["post"])
    def process(self, request, pk=None):
        item = self.get_object()
        processed = process_offline_item(item=item, request=request)
        return Response(OfflineQueueItemSerializer(processed).data)

    @action(detail=False, methods=["post"])
    def sync(self, request):
        pending_items = self.get_queryset().filter(
            status__in=[
                OfflineQueueItem.Status.RECEIVED,
                OfflineQueueItem.Status.FAILED,
            ]
        )[:50]
        results = []
        for item in pending_items:
            processed = process_offline_item(item=item, request=request)
            results.append(OfflineQueueItemSerializer(processed).data)
        return Response(results, status=status.HTTP_200_OK)
