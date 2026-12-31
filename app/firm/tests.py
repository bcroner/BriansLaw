import json
from datetime import timedelta

from django.apps import apps
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from . import conflicts, services
from .models import AccessLog, Firm, Intake, Matter, Member


class FirmTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        Firm.objects.create(name="Example Law", responsible_lawyer="Ana", nomgr_id=2001)
        self.ana = self.member("ana", is_lawyer=True, bar_number="1", license_checked_on=self.today)
        self.sam = self.member("sam")

    def member(self, name, **extra):
        return Member.objects.create(user=User.objects.create_user(name), **extra)

    def intake(self, name="Rosa Lee", others=("Big Example Apartments LLC",), topic="deposit"):
        return services.open_intake(
            Intake(name=name, contact="c", safe_contact="text only", topic=topic, urgent_date=self.today), [], list(others)
        )

    def matter(self, **extra):
        intake = services.decide_conflict(self.intake(**extra), self.ana, True, "ok")
        return services.accept(intake, self.ana, "flat", self.today, "story")

    def test_client_tables_do_not_exist_on_the_network_side(self):
        self.assertFalse(apps.is_installed("network"))

    def test_conflicts_match_companies_and_reordered_names(self):
        self.intake()
        for name in ("The Big Example Apartments, L.P.", "LEE, Rosa", "Rosa Leé"):
            self.assertTrue(conflicts.find(self.intake(name=name, others=["Zed Quux"])), name)
        self.assertEqual(conflicts.find(self.intake(name="Omar Haddad", others=["Pat Vole"])), [])

    def test_two_exes_are_caught(self):
        self.intake(name="Kim Stone", others=["Alex Stone"], topic="protection")
        self.assertTrue(conflicts.find(self.intake(name="Alex Stone", others=["Kim Stone"], topic="protection")))

    def test_only_a_checked_lawyer_decides(self):
        intake = self.intake()
        with self.assertRaises(services.Refused):
            services.decide_conflict(intake, self.sam, True, "ok")
        self.ana.license_checked_on = self.today - timedelta(days=91)
        with self.assertRaises(services.Refused):
            services.decide_conflict(intake, self.ana, True, "ok")

    def test_no_matter_before_conflicts_clear_or_after_decline(self):
        intake = self.intake()
        with self.assertRaises(services.Refused):
            services.accept(intake, self.ana, "flat", self.today, "")
        services.decide_conflict(intake, self.ana, False, "conflict")
        with self.assertRaises(services.Refused):
            services.accept(intake, self.ana, "flat", self.today, "")

    def test_no_contingency_fee_for_restraining_orders(self):
        intake = services.decide_conflict(self.intake(topic="protection"), self.ana, True, "ok")
        with self.assertRaises(services.Refused):
            services.accept(intake, self.ana, Matter.Fee.CONTINGENCY, self.today, "")

    def test_only_the_team_opens_a_file_and_opening_is_logged(self):
        matter = self.matter()
        url = reverse("matter", args=[matter.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.sam.user)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(reverse("matter_add", args=[matter.pk, "note"]), {"text": "x"}).status_code, 404)
        matter.team.add(self.sam)
        page = self.client.get(url)
        self.assertContains(page, "story")
        self.assertEqual(page["Cache-Control"], "no-store")
        self.assertEqual(page["Referrer-Policy"], "same-origin")  # "no-referrer" breaks every form
        self.assertEqual(AccessLog.objects.count(), 1)

    def test_bills_only_earned_work_and_names_no_case(self):
        matter = self.matter()
        with self.assertRaises(services.Refused):
            services.bill(matter, self.ana, 100, 1001, earned=False)
        bill = services.bill(matter, self.ana, 100, 1001, earned=True)
        page = self.client.get(reverse("pay", args=[bill.invoice.token])).content.decode()
        self.assertNotIn("Rosa", page)
        self.assertNotIn("deposit", page)

    def test_whole_path_through_the_pages(self):
        self.client.force_login(self.ana.user)
        self.client.post(
            reverse("intake_new"),
            {"name": "Jo Client", "contact": "c", "safe_contact": "s", "topic": "deposit", "own_names": "", "other_names": "A LLC\nB Person"},
        )
        intake = Intake.objects.get()
        self.assertEqual(intake.parties.count(), 3)
        url = reverse("intake", args=[intake.pk])
        self.assertContains(self.client.get(url), "Conflict check")
        self.client.post(url, {"action": "clear", "note": "none"})
        self.client.post(url, {"action": "accept", "fee": "flat", "agreement_signed_on": str(self.today), "story": ""})
        matter = Matter.objects.get()
        add = lambda what, data: self.client.post(reverse("matter_add", args=[matter.pk, what]), data)  # noqa: E731
        add("deadline", {"due": str(self.today), "what": "File", "source": "Court notice"})
        add("team", {"member": self.sam.pk})
        add("bill", {"milligrams": 50, "payer": 1001, "earned": "on"})
        self.assertEqual((matter.deadlines.count(), matter.team.count(), matter.bills.count()), (1, 2, 1))
        self.client.post(reverse("deadline_done", args=[matter.deadlines.get().pk]))
        self.assertContains(self.client.get(reverse("matter", args=[matter.pk])), "Done")
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_the_network_file_holds_only_pass_or_fail(self):
        self.matter()
        self.client.force_login(self.ana.user)
        self.client.post(reverse("quarters"), {"quarter": "2027-Q1", "clients_ahead": "on", "affordable": "on"})
        data = json.loads(self.client.get(reverse("quarter_file", args=["2027-Q1"])).content)
        self.assertEqual(
            data,
            {"format": "brianslaw-quarter-1", "firm_nomgr_id": 2001, "quarter": "2027-Q1",
             "clients_ahead": True, "affordable": True, "stands_alone": False},
        )  # fmt: skip
