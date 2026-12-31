"""The network's rules: the profit cap, who may join, and when it may grow."""

import json

from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from pay.models import Invoice

from .models import Budget, FirmFee, FirmReport, LocalFirm, Network, NetworkReport, quarter_format


class Refused(Exception):
    pass


# --- Fees -----------------------------------------------------------------


def most_the_network_may_keep(cost_mg):
    return cost_mg * (100 + settings.PROFIT_CAP_PERCENT) // 100


def monthly_fee(cost_mg, firms):
    """Costs plus 20%, shared equally. Rounds down, so the cap holds to the milligram."""
    return most_the_network_may_keep(cost_mg) // firms // 12


@transaction.atomic
def lock_budget(budget):
    budget = Budget.objects.select_for_update().get(pk=budget.pk)
    if budget.monthly_fee_mg is not None:
        raise Refused("This year's fee is already set.")
    cost = budget.lines.aggregate(n=Sum("milligrams"))["n"] or 0
    fee = monthly_fee(cost, budget.planned_firms)
    if fee < 1:
        raise Refused("Add the year's costs first.")
    if not budget.lines.filter(founder_pay=True).exists():
        raise Refused("List the founder's pay, so firms can see it. If it is not in the budget, it looks hidden.")
    budget.monthly_fee_mg = fee
    budget.save(update_fields=["monthly_fee_mg"])
    return budget


@transaction.atomic
def bill_month(budget, month):
    """One equal bill for each active firm. Running it twice bills nobody twice."""
    if budget.monthly_fee_mg is None:
        raise Refused("Set the year's fee first.")
    if budget.actual_cost_mg is not None:
        raise Refused("That year is closed.")
    if not 1 <= month <= 12:
        raise Refused("Choose a month from 1 to 12.")
    network = Network.objects.get()
    made = 0
    for firm in LocalFirm.objects.exclude(joined_on=None).filter(left_on=None):
        if FirmFee.objects.filter(firm=firm, budget=budget, month=month).exists():
            continue
        invoice = Invoice.objects.create(
            description=f"{network.name} network fee, {budget.year}-{month:02}",
            milligrams=budget.monthly_fee_mg,
            payer=firm.nomgr_id,
            payer_is_person=False,
            payee=network.nomgr_id,
        )
        FirmFee.objects.create(firm=firm, budget=budget, month=month, invoice=invoice)
        made += 1
    return made


@transaction.atomic
def close_year(budget, actual_cost_mg):
    """Anything collected above real costs plus 20% goes back, the same amount to every firm."""
    budget = Budget.objects.select_for_update().get(pk=budget.pk)
    if budget.actual_cost_mg is not None:
        raise Refused("That year is already closed.")
    fees = FirmFee.objects.filter(budget=budget)
    if fees.filter(invoice__paid_at=None).exists():
        raise Refused("Some fees are still unpaid. Settle them first, so the total is right.")
    collected = fees.aggregate(n=Sum("invoice__milligrams"))["n"] or 0
    firms = fees.values("firm").distinct().count()
    excess = max(0, collected - most_the_network_may_keep(actual_cost_mg))
    budget.actual_cost_mg = actual_cost_mg
    budget.credit_per_firm_mg = -(-excess // firms) if firms else 0  # rounds up, in the firms' favor
    budget.save(update_fields=["actual_cost_mg", "credit_per_firm_mg"])
    return budget


# --- Viability tests ------------------------------------------------------


def previous(quarter):
    year, q = int(quarter[:4]), int(quarter[-1])
    return f"{year - 1}-Q4" if q == 1 else f"{year}-Q{q - 1}"


def growth_block():
    """Why the network may not add a firm yet, or '' if it may."""
    active = LocalFirm.objects.exclude(joined_on=None).filter(left_on=None)
    if not active:
        return ""
    latest = NetworkReport.objects.first()
    if latest is None:
        return "The network has no quarterly report yet."
    for quarter in (latest.quarter, previous(latest.quarter)):
        own = NetworkReport.objects.filter(quarter=quarter).first()
        if own is None or not own.stands_alone:
            return f"The network did not pass its own test for {quarter}."
        for firm in active:
            report = FirmReport.objects.filter(firm=firm, quarter=quarter).first()
            if report is None or not report.passed:
                return f"{firm} did not pass all its tests for {quarter}."
    return ""


REPORT_KEYS = {"format", "firm_nomgr_id", "quarter", "clients_ahead", "affordable", "stands_alone"}


def take_report(text):
    """Read a firm's report file. Anything extra is refused, so client details cannot slip in."""
    try:
        data = json.loads(text)
    except ValueError:
        raise Refused("That is not a report file.") from None
    if not isinstance(data, dict) or set(data) != REPORT_KEYS or data["format"] != "brianslaw-quarter-1":
        raise Refused("That is not a report file, or it holds more than the network may see. Nothing was saved.")
    answers = {k: data[k] for k in ("clients_ahead", "affordable", "stands_alone")}
    if not all(isinstance(v, bool) for v in answers.values()) or not isinstance(data["quarter"], str):
        raise Refused("The report's answers must be pass or fail.")
    if not quarter_format.regex.search(data["quarter"]):
        raise Refused("The report's quarter is not readable.")
    number = data["firm_nomgr_id"]
    firm = LocalFirm.objects.filter(nomgr_id=number).first() if type(number) is int and 0 < number < 2**63 else None
    if firm is None:
        raise Refused("No firm in the network has that NOMGR id.")
    report, new = FirmReport.objects.get_or_create(firm=firm, quarter=data["quarter"], defaults=answers)
    if not new:
        raise Refused(f"{firm} already reported for {report.quarter}.")
    return report


# --- Joining and leaving --------------------------------------------------


@transaction.atomic
def join(firm):
    network = Network.objects.select_for_update().first()
    if network is None or not network.franchise_cleared_on:
        raise Refused("A franchise lawyer has to clear the offer first. Record that on the home page.")
    if firm.joined_on:
        raise Refused("This firm already joined.")
    if not (firm.lawyer_owned and firm.insured and firm.license_is_fresh):
        raise Refused("The firm must be lawyer-owned and insured, with its license checked in the last 90 days.")
    if why := growth_block():
        raise Refused(why)
    firm.joined_on = timezone.localdate()
    firm.save(update_fields=["joined_on"])
    return firm


def leave(firm):
    """Any firm can leave on any day. There is no penalty and nothing to approve."""
    if not firm.active:
        raise Refused("This firm is not in the network.")
    firm.left_on = timezone.localdate()
    firm.save(update_fields=["left_on"])
    return firm
