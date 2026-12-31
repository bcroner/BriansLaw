from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from network import services
from network.models import Budget, LocalFirm, Network
from pay.models import SandboxAccount


class Command(BaseCommand):
    help = "Fill an empty demo network with invented firms."

    @transaction.atomic
    def handle(self, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data is only for demo mode.")
        if Network.objects.exists():
            return self.stdout.write("The demo network is already there.")
        today = timezone.localdate()
        User.objects.create_user("founder", password="brianslaw-demo")
        Network.objects.create(
            name="BriansLaw", nomgr_id=3001, franchise_cleared_on=today, franchise_cleared_note="Demo only. No lawyer has cleared anything."
        )
        firm = LocalFirm.objects.create(
            name="Example Tenant Law, P.C.", state="CA", responsible_lawyer="Ana Example", bar_number="000000",
            license_checked_on=today, lawyer_owned=True, insured=True, nomgr_id=2001,
        )  # fmt: skip
        services.join(firm)
        budget = Budget.objects.create(year=today.year, planned_firms=1)
        budget.lines.create(label="Servers and software", milligrams=40000)
        budget.lines.create(label="Founder", milligrams=80000, founder_pay=True)
        budget = services.lock_budget(budget)
        services.bill_month(budget, 1)
        SandboxAccount.objects.create(nomgr_id=2001, milligrams=50000)
        SandboxAccount.objects.create(nomgr_id=3001)
        self.stdout.write("Sign in as founder. Password: brianslaw-demo")
