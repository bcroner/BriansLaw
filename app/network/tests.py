import json
from datetime import timedelta

from django.apps import apps
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from . import services
from .models import Budget, FirmFee, LocalFirm, Network, NetworkReport


class NetworkTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.network = Network.objects.create(name="BriansLaw", nomgr_id=3001, franchise_cleared_on=self.today)

    def firm(self, n, **extra):
        values = dict(
            name=f"Firm {n}", state="CA", responsible_lawyer="L", bar_number="1", license_checked_on=self.today,
            lawyer_owned=True, insured=True, nomgr_id=n,
        )  # fmt: skip
        return LocalFirm.objects.create(**{**values, **extra})

    def report(self, n, default_quarter, **extra):
        data = {"format": "brianslaw-quarter-1", "firm_nomgr_id": n, "quarter": default_quarter,
                "clients_ahead": True, "affordable": True, "stands_alone": True}  # fmt: skip
        return services.take_report(json.dumps({**data, **extra}))

    def budget(self, cost, firms):
        b = Budget.objects.create(year=2027, planned_firms=firms)
        b.lines.create(label="Founder", milligrams=cost, founder_pay=True)
        return services.lock_budget(b)

    def test_no_client_tables_here(self):
        self.assertFalse(apps.is_installed("firm"))
        names = {m.__name__ for m in apps.get_models()}
        self.assertFalse(names & {"Intake", "Party", "Matter", "Note"})

    def test_fee_matches_the_published_plan(self):
        self.assertEqual(services.monthly_fee(240000, 10), 2400)

    def test_fees_never_pass_the_cap(self):
        for cost in (1, 999, 240001, 7654321):
            for firms in (1, 3, 7, 50):
                self.assertLessEqual(services.monthly_fee(cost, firms) * firms * 12 * 100, cost * 120)

    def test_budget_must_show_founder_pay(self):
        b = Budget.objects.create(year=2027, planned_firms=1)
        b.lines.create(label="Servers", milligrams=5000)
        with self.assertRaises(services.Refused):
            services.lock_budget(b)

    def test_every_firm_is_billed_the_same_once(self):
        self.firm(1, joined_on=self.today), self.firm(2, joined_on=self.today), self.firm(3)
        b = self.budget(24000, 2)
        self.assertEqual((services.bill_month(b, 1), services.bill_month(b, 1)), (2, 0))
        self.assertEqual(set(FirmFee.objects.values_list("invoice__milligrams", flat=True)), {1200})

    def test_excess_goes_back_equally(self):
        self.firm(1, joined_on=self.today), self.firm(2, joined_on=self.today), self.firm(3, joined_on=self.today)
        b = self.budget(36000, 3)
        services.bill_month(b, 1)
        with self.assertRaises(services.Refused):
            services.close_year(b, 1000)
        for fee in FirmFee.objects.all():
            fee.invoice.paid_at = timezone.now()
            fee.invoice.save()
        b = services.close_year(b, 1000)  # collected 3600, may keep 1200
        self.assertEqual(b.credit_per_firm_mg, 800)

    def test_joining_rules(self):
        for bad in ({"lawyer_owned": False}, {"insured": False}, {"license_checked_on": self.today - timedelta(days=91)}):
            with self.assertRaises(services.Refused):
                services.join(self.firm(1, **bad))
            LocalFirm.objects.all().delete()
        Network.objects.update(franchise_cleared_on=None)
        with self.assertRaises(services.Refused):
            services.join(self.firm(1))

    def test_growth_needs_two_passing_quarters_in_a_row(self):
        services.join(self.firm(1))
        two = self.firm(2)
        NetworkReport.objects.create(quarter="2026-Q4", stands_alone=True)
        NetworkReport.objects.create(quarter="2027-Q1", stands_alone=True)
        self.report(1, "2027-Q1")
        with self.assertRaises(services.Refused):
            services.join(two)
        self.report(1, "2026-Q4")
        self.assertTrue(services.join(two).active)

    def test_one_failed_test_blocks_growth(self):
        services.join(self.firm(1))
        for q in ("2026-Q4", "2027-Q1"):
            NetworkReport.objects.create(quarter=q, stands_alone=True)
            self.report(1, q, affordable=q == "2026-Q4")
        self.assertIn("2027-Q1", services.growth_block())

    def test_reports_with_client_details_are_refused(self):
        self.firm(1)
        for bad in ({"client": "Rosa"}, {"affordable": "yes, Rosa said so"}, {"quarter": "Rosa"}, {"firm_nomgr_id": 9}):
            with self.assertRaises(services.Refused):
                self.report(1, "2027-Q1", **bad)
        self.report(1, "2027-Q1")
        with self.assertRaises(services.Refused):
            self.report(1, "2027-Q1", affordable=False)

    def test_pages(self):
        self.assertEqual(self.client.get(reverse("home")).status_code, 302)
        self.client.force_login(User.objects.create_user("f"))
        firm = self.firm(1)
        self.client.post(reverse("firm_status", args=[firm.pk, "join"]))
        self.client.post(reverse("home_add", args=["budget"]), {"year": 2027, "planned_firms": 1})
        do = lambda action, data=None: self.client.post(reverse("budget_do", args=[2027, action]), data or {})  # noqa: E731
        do("line", {"label": "Founder", "milligrams": 24000, "founder_pay": "on"})
        do("lock")
        do("line", {"label": "Late extra", "milligrams": 5})
        do("bill", {"month": 1})
        budget = Budget.objects.get()
        self.assertEqual((budget.monthly_fee_mg, budget.lines.count(), FirmFee.objects.count()), (2400, 1, 1))
        for url in (reverse("home"), reverse("firm", args=[firm.pk]), reverse("firm_new"), reverse("budget", args=[2027])):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.client.post(reverse("firm_status", args=[firm.pk, "leave"]))
        firm.refresh_from_db()
        self.assertFalse(firm.active)
