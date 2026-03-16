from rest_framework import viewsets

from agents.models import Agent, AgentOperationalAccount
from agents.serializers import AgentOperationalAccountSerializer, AgentSerializer
from core.permissions import IsAdminOrAuditor


class AgentViewSet(viewsets.ModelViewSet):
    queryset = Agent.objects.select_related("user")
    serializer_class = AgentSerializer
    permission_classes = [IsAdminOrAuditor]


class AgentOperationalAccountViewSet(viewsets.ModelViewSet):
    queryset = AgentOperationalAccount.objects.select_related("agent", "agent__user")
    serializer_class = AgentOperationalAccountSerializer
    permission_classes = [IsAdminOrAuditor]
