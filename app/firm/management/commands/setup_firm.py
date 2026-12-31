import getpass

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from firm.models import Firm, Member


class Command(BaseCommand):
    help = "Set up this firm, or add a member to it."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--full-name", required=True)
        parser.add_argument("--bar-number", default="", help="Only for lawyers. Look the license up today first.")
        parser.add_argument("--firm-name", help="First run only")
        parser.add_argument("--nomgr-id", type=int, help="First run only")

    @transaction.atomic
    def handle(self, username, full_name, bar_number, firm_name, nomgr_id, **options):
        if not Firm.objects.exists():
            if not (firm_name and nomgr_id and bar_number):
                raise CommandError("The first person must be a lawyer: give --firm-name, --nomgr-id and --bar-number.")
            Firm.objects.create(name=firm_name, responsible_lawyer=full_name, nomgr_id=nomgr_id)
        if User.objects.filter(username=username).exists():
            raise CommandError("That username is taken.")
        password = getpass.getpass("Password (12 or more characters): ")
        try:
            validate_password(password)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from None
        first, _, last = full_name.partition(" ")
        user = User.objects.create_user(username, password=password, first_name=first, last_name=last)
        Member.objects.create(
            user=user,
            is_lawyer=bool(bar_number),
            bar_number=bar_number,
            license_checked_on=timezone.localdate() if bar_number else None,
        )
        self.stdout.write(f"{full_name} can sign in.")
