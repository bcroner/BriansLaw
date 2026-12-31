from datetime import timedelta

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone

quarter_format = RegexValidator(r"^20\d\d-Q[1-4]\Z", "Write the quarter like 2027-Q1.")


class Firm(models.Model):
    """This law firm. One row."""

    name = models.CharField(max_length=120)
    responsible_lawyer = models.CharField(max_length=120)
    nomgr_id = models.BigIntegerField("the firm's NOMGR id")


class Member(models.Model):
    """Someone who works at the firm."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    is_lawyer = models.BooleanField(default=False)
    bar_number = models.CharField(max_length=20, blank=True)
    license_checked_on = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username

    @property
    def may_practice(self):
        """A lawyer whose license someone looked up recently."""
        oldest = timezone.localdate() - timedelta(days=settings.LICENSE_CHECK_DAYS)
        return bool(
            self.user.is_active
            and self.is_lawyer
            and self.bar_number
            and self.license_checked_on
            and oldest <= self.license_checked_on <= timezone.localdate()
        )


class Topic(models.TextChoices):
    DEPOSIT = "deposit", "Security deposit"
    EVICTION = "eviction", "Eviction"
    HOUSING = "housing", "Repairs, rent or discrimination"
    PROTECTION = "protection", "Restraining order"
    FAMILY = "family", "Family court"
    OTHER = "other", "Something else"


class Intake(models.Model):
    """A person asking for help. Their story waits until conflicts are cleared."""

    class Status(models.TextChoices):
        NEW = "new", "Needs a conflict check"
        CLEAR = "clear", "Clear of conflicts"
        DECLINED = "declined", "Declined"
        ACCEPTED = "accepted", "Accepted"

    name = models.CharField(max_length=120)
    contact = models.CharField("phone or email", max_length=120)
    safe_contact = models.CharField(
        "safe ways to reach them",
        max_length=200,
        help_text="Ask everyone: is it safe to call, text or leave a voicemail? Who else sees their phone?",
    )
    topic = models.CharField(max_length=12, choices=Topic.choices)
    urgent_date = models.DateField(
        "next deadline or court date", null=True, blank=True, help_text="Eviction papers can leave only 10 court days."
    )
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.NEW, editable=False)
    conflict_note = models.TextField(blank=True, editable=False)
    decided_by = models.ForeignKey(Member, null=True, on_delete=models.PROTECT, editable=False)
    decided_at = models.DateTimeField(null=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)


class Party(models.Model):
    """Every name the firm has come across, for conflict checks."""

    class Side(models.TextChoices):
        OURS = "ours", "asked us for help"
        OTHER = "other", "on the other side"

    intake = models.ForeignKey(Intake, on_delete=models.CASCADE, related_name="parties")
    name = models.CharField(max_length=120)
    side = models.CharField(max_length=5, choices=Side.choices)


class Matter(models.Model):
    class Fee(models.TextChoices):
        FLAT = "flat", "Flat fee"
        LIMITED = "limited", "One step only"
        CONTINGENCY = "contingency", "Share of what the client wins"
        COURT = "court", "Paid by the other side, by court order"

    intake = models.OneToOneField(Intake, on_delete=models.PROTECT)
    lawyer = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="leads")
    team = models.ManyToManyField(Member, related_name="matters", blank=True)
    fee = models.CharField(max_length=12, choices=Fee.choices)
    agreement_signed_on = models.DateField()
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)


class Deadline(models.Model):
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="deadlines")
    due = models.DateField()
    what = models.CharField(max_length=200)
    source = models.CharField("where this date comes from", max_length=200)
    done_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["due"]


class Note(models.Model):
    matter = models.ForeignKey(Matter, on_delete=models.CASCADE, related_name="notes")
    author = models.ForeignKey(Member, on_delete=models.PROTECT)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class MatterBill(models.Model):
    """Ties a bill to a matter. Only work already done can be billed."""

    matter = models.ForeignKey(Matter, on_delete=models.PROTECT, related_name="bills")
    invoice = models.OneToOneField("pay.Invoice", on_delete=models.PROTECT)
    earned_confirmed_by = models.ForeignKey(Member, on_delete=models.PROTECT)


class AccessLog(models.Model):
    """Who opened which file. Rows are only ever added."""

    matter = models.ForeignKey(Matter, on_delete=models.CASCADE)
    member = models.ForeignKey(Member, on_delete=models.PROTECT)
    at = models.DateTimeField(auto_now_add=True)


class QuarterReport(models.Model):
    """Pass or fail, and nothing else, is what the network gets to see."""

    quarter = models.CharField(max_length=7, unique=True, validators=[quarter_format], help_text="Like 2027-Q1")
    clients_ahead = models.BooleanField("Our typical money client kept more than they paid")
    affordable = models.BooleanField("Our prices are posted and few people left over cost")
    stands_alone = models.BooleanField("We paid lawyers, insurance and the network fee from our own income")
    signed_by = models.ForeignKey(Member, on_delete=models.PROTECT, editable=False)
