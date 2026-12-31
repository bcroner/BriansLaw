from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from firm.models import Member


class Command(BaseCommand):
    help = "Record that you looked up a lawyer's license on the state bar's website today and it is active."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, username, **options):
        if not Member.objects.filter(user__username=username, is_lawyer=True).update(
            license_checked_on=timezone.localdate()
        ):
            raise CommandError("No lawyer has that username.")
        self.stdout.write("Recorded.")
