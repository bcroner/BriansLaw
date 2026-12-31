"""Where the gold is. BriansLaw never holds a client's gold itself.

A bank needs three methods: balance(), vault() and transfer(). transfer() must
be safe to repeat: the same key moves gold once.
"""

from django.conf import settings
from django.db import transaction
from django.db.models import F, Sum
from django.utils.module_loading import import_string

from .models import SandboxAccount, SandboxTransfer


class BankRefused(Exception):
    pass


class SandboxBank:
    """Pretend gold for the demo and tests."""

    def balance(self, nomgr_id):
        account = SandboxAccount.objects.filter(nomgr_id=nomgr_id).first()
        return account.milligrams if account else 0

    def vault(self):
        return SandboxAccount.objects.aggregate(n=Sum("milligrams"))["n"] or 0

    @transaction.atomic
    def transfer(self, key, payer, payee, milligrams):
        _, new = SandboxTransfer.objects.get_or_create(
            key=key, defaults={"payer": payer, "payee": payee, "milligrams": milligrams}
        )
        if not new:
            return
        rich_enough = SandboxAccount.objects.filter(nomgr_id=payer, milligrams__gte=milligrams)
        if not rich_enough.update(milligrams=F("milligrams") - milligrams):
            raise BankRefused("The account does not hold enough gold.")
        SandboxAccount.objects.get_or_create(nomgr_id=payee)
        SandboxAccount.objects.filter(nomgr_id=payee).update(milligrams=F("milligrams") + milligrams)


def connected():
    return import_string(settings.NOMGR_BANK)() if settings.NOMGR_BANK else None
