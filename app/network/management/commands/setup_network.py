import getpass

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from network.models import Network


class Command(BaseCommand):
    help = "Set up the network company and its first user."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--company-name", required=True)
        parser.add_argument("--nomgr-id", type=int, required=True)

    @transaction.atomic
    def handle(self, username, company_name, nomgr_id, **options):
        if Network.objects.exists():
            raise CommandError("The network is already set up.")
        password = getpass.getpass("Password (12 or more characters): ")
        try:
            validate_password(password)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from None
        Network.objects.create(name=company_name, nomgr_id=nomgr_id)
        User.objects.create_user(username, password=password)
        self.stdout.write("Ready.")
