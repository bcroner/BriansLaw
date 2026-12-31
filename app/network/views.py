from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from . import forms, services
from .models import Budget, FirmFee, LocalFirm, Network, NetworkReport


def _try(request, action, done):
    try:
        action()
    except services.Refused as error:
        messages.error(request, str(error))
    else:
        messages.success(request, done)


def _complain(request, form):
    messages.error(request, " ".join(e for errors in form.errors.values() for e in errors))


@require_GET
def home(request):
    return render(
        request,
        "network/home.html",
        {
            "network": Network.objects.first(),
            "firms": LocalFirm.objects.prefetch_related("reports").order_by("name"),
            "budgets": Budget.objects.order_by("-year"),
            "growth_block": services.growth_block(),
            "own_reports": NetworkReport.objects.all()[:4],
            "clearance": forms.ClearanceForm(),
            "report": forms.ReportForm(),
            "own_report": forms.NetworkReportForm(),
            "budget_form": forms.BudgetForm(),
        },
    )


@require_POST
def home_add(request, what):
    form = {
        "clearance": forms.ClearanceForm,
        "report": forms.ReportForm,
        "own_report": forms.NetworkReportForm,
        "budget": forms.BudgetForm,
    }[what](request.POST)
    if not form.is_valid():
        _complain(request, form)
    elif what == "clearance":
        Network.objects.update(**form.cleaned_data)
    elif what == "report":
        _try(request, lambda: services.take_report(form.cleaned_data["text"]), "Report saved.")
    else:
        saved = form.save()
        if what == "budget":
            return redirect("budget", saved.year)
    return redirect("home")


def firm(request, pk=None):
    item = get_object_or_404(LocalFirm, pk=pk) if pk else None
    form = forms.FirmForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        return redirect("firm", form.save().pk)
    return render(request, "network/firm.html", {"firm": item, "form": form})


@require_POST
def firm_status(request, pk, action):
    item = get_object_or_404(LocalFirm, pk=pk)
    if action == "join":
        _try(request, lambda: services.join(item), "The firm joined.")
    else:
        _try(request, lambda: services.leave(item), "The firm left. It keeps its clients and its files.")
    return redirect("firm", pk)


@require_GET
def budget(request, year):
    item = get_object_or_404(Budget, year=year)
    cost = sum(line.milligrams for line in item.lines.all())
    return render(
        request,
        "network/budget.html",
        {
            "budget": item,
            "cost": cost,
            "cap": services.most_the_network_may_keep(cost),
            "fee": item.monthly_fee_mg or services.monthly_fee(cost, item.planned_firms),
            "fees": FirmFee.objects.filter(budget=item).select_related("firm", "invoice").order_by("-month", "firm__name"),
            "line": forms.LineForm(),
            "month": forms.MonthForm(),
            "close": forms.CloseForm(),
        },
    )


@require_POST
def budget_do(request, year, action):
    item = get_object_or_404(Budget, year=year)
    kinds = {"line": forms.LineForm, "bill": forms.MonthForm, "close": forms.CloseForm}
    form = kinds[action](request.POST) if action in kinds else None
    if form and not form.is_valid():
        _complain(request, form)
    elif action == "lock":
        _try(request, lambda: services.lock_budget(item), "The year's fee is set.")
    elif action == "line":
        if item.monthly_fee_mg is not None:
            messages.error(request, "The fee is set, so the budget can no longer change.")
        else:
            form.instance.budget = item
            form.save()
    elif action == "bill":
        _try(request, lambda: services.bill_month(item, form.cleaned_data["month"]), "The month is billed.")
    else:
        _try(request, lambda: services.close_year(item, form.cleaned_data["actual_cost_mg"]), "The year is closed.")
    return redirect("budget", year)
