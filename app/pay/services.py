"""The only code that pays an invoice."""

from django.db import transaction
from django.utils import timezone

from . import bank, nomgr
from .models import Invoice


class NotPaid(Exception):
    pass


@transaction.atomic
def pay(invoice_id):
    """Pay once. Paying again returns the same paid invoice."""
    invoice = Invoice.objects.select_for_update().get(pk=invoice_id)
    if invoice.paid_at:
        return invoice
    account = bank.connected()
    if account is None:
        raise NotPaid("Online payment is not turned on yet.")
    try:
        verdict = nomgr.check(
            invoice.pk,
            invoice.milligrams,
            account.vault(),
            account.balance(invoice.payer),
            invoice.payer,
            invoice.payer_is_person,
            invoice.payee,
        )
        if not verdict.clear:
            raise NotPaid(verdict.message)
        account.transfer(f"invoice-{invoice.token}", invoice.payer, invoice.payee, invoice.milligrams)
    except (nomgr.NomgrUnavailable, bank.BankRefused) as error:
        raise NotPaid(str(error)) from error
    invoice.paid_at = timezone.now()
    invoice.save(update_fields=["paid_at"])
    return invoice
