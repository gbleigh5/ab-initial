import uuid

from django.conf import settings
from django.db import models

from core.models import BaseModel


class Customer(BaseModel):
    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=32, db_index=True)
    id_type = models.CharField(max_length=64)
    id_number = models.CharField(max_length=64, db_index=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=16, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    instafin_customer_id = models.CharField(max_length=64, blank=True, null=True)

    def __str__(self) -> str:
        return f"{self.full_name} ({self.id_number})"


class AccountOpeningRequest(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="account_requests"
    )
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    local_reference = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    idempotency_key = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    payload = models.JSONField()
    submitted_at = models.DateTimeField(blank=True, null=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    rejected_at = models.DateTimeField(blank=True, null=True)
    instafin_cif = models.CharField(max_length=64, blank=True, null=True)
    instafin_account_number = models.CharField(max_length=64, blank=True, null=True)

    photo = models.FileField(upload_to="customers/photos/", blank=True, null=True)
    signature = models.FileField(upload_to="customers/signatures/", blank=True, null=True)
    id_front = models.FileField(upload_to="customers/id/front/", blank=True, null=True)
    id_back = models.FileField(upload_to="customers/id/back/", blank=True, null=True)

    def __str__(self) -> str:
        return f"{self.local_reference} ({self.status})"
