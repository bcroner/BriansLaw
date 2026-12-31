from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from . import services
from .models import Invoice


@login_not_required
@require_http_methods(["GET", "POST"])
def invoice(request, token):
    """Whoever has the private link can see this bill and pay it. It names no case."""
    bill = get_object_or_404(Invoice, token=token)
    if request.method == "POST":
        try:
            services.pay(bill.pk)
        except services.NotPaid as error:
            messages.error(request, str(error))
        return redirect("pay", token=token)
    return render(request, "pay.html", {"bill": bill})
