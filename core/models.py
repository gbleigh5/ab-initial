import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class BaseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
        BANK_ADMIN = "BANK_ADMIN", "Bank Admin"
        AGENT = "AGENT", "Agent"
        AUDITOR = "AUDITOR", "Auditor"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(max_length=32, choices=Role.choices)
    phone_number = models.CharField(max_length=32, blank=True, null=True)
    device_id = models.CharField(max_length=128, blank=True, null=True)

    def __str__(self) -> str:
        return f"{self.username} ({self.role})"
