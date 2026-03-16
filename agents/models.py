from decimal import Decimal

from django.conf import settings
from django.db import models

from core.models import BaseModel


class Agent(BaseModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    agent_code = models.CharField(max_length=64, unique=True)
    branch_code = models.CharField(max_length=64, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    daily_limit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    minimum_float_balance = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )

    def __str__(self) -> str:
        return f"{self.agent_code}"


class AgentOperationalAccount(BaseModel):
    agent = models.OneToOneField(Agent, on_delete=models.CASCADE)
    account_number = models.CharField(max_length=32, db_index=True)
    current_balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    last_balance_sync_at = models.DateTimeField(blank=True, null=True)

    def has_minimum_float(self, amount: Decimal) -> bool:
        return (self.current_balance - amount) >= self.agent.minimum_float_balance
