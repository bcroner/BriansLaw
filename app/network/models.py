from datetime import timedelta

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone

quarter_format = RegexValidator(r"^20\d\d-Q[1-4]\Z", "Write the quarter like 2027-Q1.")


class Network(models.Model):
    """The network company. One row."""

    name = models.CharField(max_length=120)
    nomgr_id = models.BigIntegerField()
    franchise_cleared_on = models.DateField(null=True, blank=True)
    franchise_cleared_note = models.CharField(max_length=200, blank=True)


class LocalFirm(models.Model):
    """A law firm owned by its lawyers."""

    name = models.CharField(max_length=120)
    state = models.CharField(max_length=2, validators=[RegexValidator(r"^[A-Z]{2}\Z", "Use two letters, like CA.")])
    responsible_lawyer = models.CharField(max_length=120)
    bar_number = models.CharField(max_length=20)
    license_checked_on = models.DateField(help_text="The day you looked them up on the state bar's website")
    lawyer_owned = models.BooleanField("Lawyers licensed in this state own 100% of the firm", default=False)
    insured = models.BooleanField("The firm has malpractice insurance", default=False)
    nomgr_id = models.BigIntegerField("the firm's NOMGR id", unique=True)
    joined_on = models.DateField(null=True, editable=False)
    left_on = models.DateField(null=True, editable=False)

    def __str__(self):
        return self.name

    @property
    def active(self):
        return bool(self.joined_on and not self.left_on)

    @property
    def license_is_fresh(self):
        today = timezone.localdate()
        return today - timedelta(days=settings.LICENSE_CHECK_DAYS) <= self.license_checked_on <= today


class Budget(models.Model):
    """One year's published costs. The fee follows from it and nothing else."""

    year = models.PositiveIntegerField(unique=True, validators=[MinValueValidator(2026)])
    planned_firms = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    monthly_fee_mg = models.BigIntegerField(null=True, editable=False)  # set once, when locked
    actual_cost_mg = models.BigIntegerField(null=True, editable=False)  # set once, at year end
    credit_per_firm_mg = models.BigIntegerField(null=True, editable=False)


class BudgetLine(models.Model):
    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name="lines")
    label = models.CharField(max_length=120)
    milligrams = models.BigIntegerField("milligrams of gold for the year", validators=[MinValueValidator(1)])
    founder_pay = models.BooleanField("This is the founder's pay", default=False)


class FirmFee(models.Model):
    firm = models.ForeignKey(LocalFirm, on_delete=models.PROTECT)
    budget = models.ForeignKey(Budget, on_delete=models.PROTECT)
    month = models.PositiveSmallIntegerField()
    invoice = models.OneToOneField("pay.Invoice", on_delete=models.PROTECT)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["firm", "budget", "month"], name="one_fee_a_month")]


class FirmReport(models.Model):
    """Pass or fail from a firm. There is no field here that could hold client information."""

    firm = models.ForeignKey(LocalFirm, on_delete=models.CASCADE, related_name="reports")
    quarter = models.CharField(max_length=7, validators=[quarter_format])
    clients_ahead = models.BooleanField()
    affordable = models.BooleanField()
    stands_alone = models.BooleanField()

    class Meta:
        ordering = ["-quarter"]
        constraints = [models.UniqueConstraint(fields=["firm", "quarter"], name="one_report_a_quarter")]

    @property
    def passed(self):
        return self.clients_ahead and self.affordable and self.stands_alone


class NetworkReport(models.Model):
    quarter = models.CharField(max_length=7, unique=True, validators=[quarter_format], help_text="Like 2027-Q1")
    stands_alone = models.BooleanField("Fees covered our costs without the founder adding money")

    class Meta:
        ordering = ["-quarter"]
