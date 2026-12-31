from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from . import conflicts, forms, services
from .models import AccessLog, Deadline, Firm, Intake, Matter, Member, QuarterReport


def _member(request):
    member = Member.objects.filter(user=request.user).select_related("user").first()
    if member is None:
        raise PermissionDenied("You are not set up as a member of this firm.")
    return member


def _matter(request, pk):
    """Only the matter's own team can open it. Everyone else gets 'not found'."""
    member = _member(request)
    return member, get_object_or_404(Matter.objects.select_related("intake", "lawyer__user"), pk=pk, team=member)


def _try(request, action, done):
    try:
        result = action()
    except services.Refused as error:
        messages.error(request, str(error))
        return None
    messages.success(request, done)
    return result


@require_GET
def home(request):
    member = _member(request)
    return render(
        request,
        "firm/home.html",
        {
            "member": member,
            "firm": Firm.objects.first(),
            "today": timezone.localdate(),
            "deadlines": Deadline.objects.filter(matter__team=member, matter__closed_at=None, done_at=None).select_related(
                "matter__intake"
            )[:20],
            "intakes": Intake.objects.filter(status__in=[Intake.Status.NEW, Intake.Status.CLEAR]).order_by(
                "urgent_date", "created_at"
            ),
            "matters": Matter.objects.filter(team=member, closed_at=None).select_related("intake"),
        },
    )


def intake_new(request):
    _member(request)
    form = forms.IntakeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        intake = services.open_intake(
            form.save(commit=False), form.cleaned_data["own_names"], form.cleaned_data["other_names"]
        )
        return redirect("intake", intake.pk)
    return render(request, "firm/intake_new.html", {"form": form})


def intake(request, pk):
    member = _member(request)
    item = get_object_or_404(Intake, pk=pk)
    conflict, accept = forms.ConflictForm(), forms.AcceptForm()
    if request.method == "POST":
        action = request.POST.get("action")
        if action in ("clear", "decline"):
            conflict = forms.ConflictForm(request.POST)
            if conflict.is_valid():
                _try(
                    request,
                    lambda: services.decide_conflict(item, member, action == "clear", conflict.cleaned_data["note"]),
                    "Decision saved.",
                )
                return redirect("intake", pk)
        elif action == "accept":
            accept = forms.AcceptForm(request.POST)
            if accept.is_valid():
                matter = _try(request, lambda: services.accept(item, member, **accept.cleaned_data), "Matter opened.")
                if matter:
                    return redirect("matter", matter.pk)
    return render(
        request,
        "firm/intake.html",
        {
            "intake": item,
            "member": member,
            "matches": conflicts.find(item) if item.status == Intake.Status.NEW else [],
            "conflict": conflict,
            "accept": accept,
        },
    )


@require_GET
def matter(request, pk):
    member, item = _matter(request, pk)
    AccessLog.objects.create(matter=item, member=member)
    return render(
        request,
        "firm/matter.html",
        {
            "matter": item,
            "member": member,
            "today": timezone.localdate(),
            "note_form": forms.NoteForm(),
            "deadline_form": forms.DeadlineForm(),
            "team_form": forms.TeamForm(),
            "bill_form": forms.BillForm(),
            "bills": item.bills.select_related("invoice"),
        },
    )


@require_POST
@transaction.atomic
def matter_add(request, pk, what):
    member, item = _matter(request, pk)
    form = {
        "note": forms.NoteForm,
        "deadline": forms.DeadlineForm,
        "team": forms.TeamForm,
        "bill": forms.BillForm,
    }[what](request.POST)
    if not form.is_valid():
        messages.error(request, " ".join(e for errors in form.errors.values() for e in errors))
    elif what == "note":
        item.notes.create(author=member, text=form.cleaned_data["text"])
    elif what == "deadline":
        form.instance.matter = item
        form.save()
    elif what == "team":
        item.team.add(form.cleaned_data["member"])
    else:
        _try(request, lambda: services.bill(item, member, **form.cleaned_data), "Bill made. Send the client its link.")
    return redirect("matter", pk)


@require_POST
def deadline_done(request, pk):
    member = _member(request)
    item = get_object_or_404(Deadline, pk=pk, matter__team=member)
    item.done_at = timezone.now()
    item.save(update_fields=["done_at"])
    return redirect("matter", item.matter_id)


def quarters(request):
    member = _member(request)
    form = forms.QuarterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if member.may_practice:
            form.instance.signed_by = member
            form.save()
            return redirect("quarters")
        messages.error(request, "A lawyer has to sign the report.")
    return render(
        request, "firm/quarters.html", {"form": form, "reports": QuarterReport.objects.order_by("-quarter")}
    )


@require_GET
def quarter_file(request, quarter):
    """The only thing that ever leaves for the network. A person downloads and sends it."""
    _member(request)
    report, firm = get_object_or_404(QuarterReport, quarter=quarter), get_object_or_404(Firm)
    body = {
        "format": "brianslaw-quarter-1",
        "firm_nomgr_id": firm.nomgr_id,
        "quarter": report.quarter,
        "clients_ahead": report.clients_ahead,
        "affordable": report.affordable,
        "stands_alone": report.stands_alone,
    }
    response = JsonResponse(body, json_dumps_params={"indent": 2})
    response["Content-Disposition"] = f'attachment; filename="brianslaw-{report.quarter}.json"'
    return response
