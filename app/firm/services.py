"""The firm's rules. Views call these and nothing else changes a status."""

from django.db import transaction
from django.utils import timezone

from pay.models import Invoice

from .models import Firm, Intake, Matter, MatterBill, Note, Party, Topic


class Refused(Exception):
    pass


NO_CONTINGENCY = {Topic.PROTECTION, Topic.FAMILY}


@transaction.atomic
def open_intake(intake, own_names, other_names):
    intake.save()
    for side, names in ((Party.Side.OURS, [intake.name, *own_names]), (Party.Side.OTHER, other_names)):
        for name in names:
            if name.strip():
                Party.objects.create(intake=intake, name=name.strip(), side=side)
    return intake


def _lawyer(member):
    if not member.may_practice:
        raise Refused("Only a lawyer whose license was checked in the last 90 days can do this.")


@transaction.atomic
def decide_conflict(intake, member, clear, note):
    _lawyer(member)
    intake = Intake.objects.select_for_update().get(pk=intake.pk)
    if intake.status != Intake.Status.NEW:
        raise Refused("This was already decided.")
    if not note.strip():
        raise Refused("Write down why you decided this.")
    intake.status = Intake.Status.CLEAR if clear else Intake.Status.DECLINED
    intake.conflict_note, intake.decided_by, intake.decided_at = note.strip(), member, timezone.now()
    intake.save()
    return intake


@transaction.atomic
def accept(intake, member, fee, agreement_signed_on, story):
    _lawyer(member)
    intake = Intake.objects.select_for_update().get(pk=intake.pk)
    if intake.status != Intake.Status.CLEAR:
        raise Refused("Clear the conflict check first.")
    if agreement_signed_on > timezone.localdate():
        raise Refused("The client has to sign the fee agreement first.")
    if fee == Matter.Fee.CONTINGENCY and intake.topic in NO_CONTINGENCY:
        raise Refused("This firm does not take a share of the result in restraining order or family cases.")
    matter = Matter.objects.create(intake=intake, lawyer=member, fee=fee, agreement_signed_on=agreement_signed_on)
    matter.team.add(member)
    if story.strip():
        Note.objects.create(matter=matter, author=member, text=story.strip())
    if intake.urgent_date:
        matter.deadlines.create(due=intake.urgent_date, what="Date given at intake", source="Client. Check it today.")
    intake.status = Intake.Status.ACCEPTED
    intake.save(update_fields=["status"])
    return matter


@transaction.atomic
def bill(matter, member, milligrams, payer, earned):
    """Bill for finished work only, so the firm never holds unearned client money here."""
    _lawyer(member)
    if not earned:
        raise Refused("Only bill for work that is done. Money paid ahead belongs in a client trust account.")
    firm = Firm.objects.first()
    if firm is None:
        raise Refused("Set up the firm first.")
    if payer == firm.nomgr_id:
        raise Refused("That is the firm's own NOMGR id.")
    invoice = Invoice.objects.create(
        description=f"Legal services, {firm.name}", milligrams=milligrams, payer=payer, payee=firm.nomgr_id
    )
    return MatterBill.objects.create(matter=matter, invoice=invoice, earned_confirmed_by=member)
