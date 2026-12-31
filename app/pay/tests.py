from django.test import TestCase, override_settings
from django.urls import reverse

from . import services
from .models import Invoice, SandboxAccount, SandboxTransfer

SANDBOX = override_settings(NOMGR_BANK="pay.bank.SandboxBank")


def gold(nomgr_id):
    return SandboxAccount.objects.get(nomgr_id=nomgr_id).milligrams


@SANDBOX
class PayTests(TestCase):
    """These run the real NOMGR bridge."""

    def setUp(self):
        SandboxAccount.objects.create(nomgr_id=1, milligrams=1000)
        SandboxAccount.objects.create(nomgr_id=5, milligrams=9000)
        self.bill = Invoice.objects.create(description="Legal services", milligrams=600, payer=1, payee=2)

    def test_pays_once(self):
        services.pay(self.bill.pk)
        services.pay(self.bill.pk)
        self.assertEqual((gold(1), gold(2), SandboxTransfer.objects.count()), (400, 600, 1))

    def test_payer_needs_their_own_gold(self):
        big = Invoice.objects.create(description="x", milligrams=1500, payer=1, payee=2)
        with self.assertRaisesMessage(services.NotPaid, "short by 500 mg"):
            services.pay(big.pk)
        self.assertEqual(gold(1), 1000)

    def test_no_answer_from_nomgr_means_no_payment(self):
        with override_settings(NOMGR_BRIDGE="/nowhere"), self.assertLogs("pay.nomgr"):
            with self.assertRaisesMessage(services.NotPaid, "Nothing was charged"):
                services.pay(self.bill.pk)
        self.assertEqual(gold(1), 1000)

    def test_payment_is_off_without_a_bank(self):
        with override_settings(NOMGR_BANK=""), self.assertRaises(services.NotPaid):
            services.pay(self.bill.pk)

    def test_link_works_without_signing_in(self):
        url = reverse("pay", args=[self.bill.token])
        self.assertContains(self.client.get(url), "600 mg")
        self.assertEqual(gold(1), 1000)  # opening the link pays nothing
        self.client.post(url)
        self.assertContains(self.client.get(url), "Paid")
        self.assertEqual(self.client.get(reverse("pay", args=["wrong"])).status_code, 404)
