import secrets

from django.core.validators import MinValueValidator
from django.db import models


def new_token():
    return secrets.token_urlsafe(32)


class Invoice(models.Model):
    """One bill, in milligrams of gold. Its id is the NOMGR offer id."""

    token = models.CharField(max_length=64, unique=True, default=new_token, editable=False)
    # Shown on the payment page. Keep case details out of it.
    description = models.CharField(max_length=120)
    milligrams = models.BigIntegerField(validators=[MinValueValidator(1)])
    payer = models.BigIntegerField("payer's NOMGR id")
    payer_is_person = models.BooleanField(default=True)
    payee = models.BigIntegerField("payee's NOMGR id")
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(milligrams__gt=0), name="invoice_is_positive"),
            models.CheckConstraint(condition=~models.Q(payer=models.F("payee")), name="invoice_has_two_sides"),
        ]


class SandboxAccount(models.Model):
    nomgr_id = models.BigIntegerField(unique=True)
    milligrams = models.BigIntegerField(default=0)


class SandboxTransfer(models.Model):
    key = models.CharField(max_length=80, unique=True)
    payer = models.BigIntegerField()
    payee = models.BigIntegerField()
    milligrams = models.BigIntegerField()
