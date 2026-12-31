from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from firm import services
from firm.models import Firm, Intake, Matter, Member
from pay.models import SandboxAccount


class Command(BaseCommand):
    help = "Fill an empty demo firm with invented people."

    @transaction.atomic
    def handle(self, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data is only for demo mode.")
        if Firm.objects.exists():
            return self.stdout.write("The demo firm is already there.")
        today = timezone.localdate()
        Firm.objects.create(name="Example Tenant Law, P.C.", responsible_lawyer="Ana Example", nomgr_id=2001)
        ana = User.objects.create_user("ana", password="brianslaw-demo", first_name="Ana", last_name="Example")
        sam = User.objects.create_user("sam", password="brianslaw-demo", first_name="Sam", last_name="Sample")
        lawyer = Member.objects.create(user=ana, is_lawyer=True, bar_number="000000", license_checked_on=today)
        Member.objects.create(user=sam)
        for nomgr_id, milligrams in ((1001, 20000), (2001, 0)):
            SandboxAccount.objects.create(nomgr_id=nomgr_id, milligrams=milligrams)

        def intake(name, topic, others, days=None):
            return services.open_intake(
                Intake(
                    name=name,
                    contact="555-0100",
                    safe_contact="Text only. No voicemail.",
                    topic=topic,
                    urgent_date=today + timedelta(days=days) if days else None,
                ),
                [],
                others,
            )

        first = intake("Rosa Placeholder", "deposit", ["Big Example Apartments LLC"], 9)
        services.decide_conflict(first, lawyer, True, "No matches.")
        matter = services.accept(first, lawyer, Matter.Fee.FLAT, today, "Landlord kept the whole deposit and sent no list.")
        services.bill(matter, lawyer, 2300, 1001, True)
        intake("Lee Madeup", "eviction", ["The Big Example Apartments, L.P."], 4)
        self.stdout.write("Sign in as ana (lawyer) or sam (staff). Password: brianslaw-demo")
