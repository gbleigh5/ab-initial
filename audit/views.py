from rest_framework import viewsets

from audit.models import AuditLog
from audit.serializers import AuditLogSerializer
from core.permissions import IsAdminOrAuditor


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("actor")
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminOrAuditor]
from django.shortcuts import render

# Create your views here.
