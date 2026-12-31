from django import forms

from .models import Budget, BudgetLine, LocalFirm, NetworkReport


class DateInput(forms.DateInput):
    input_type = "date"


class FirmForm(forms.ModelForm):
    class Meta:
        model = LocalFirm
        fields = [
            "name", "state", "responsible_lawyer", "bar_number", "license_checked_on", "lawyer_owned", "insured", "nomgr_id",
        ]  # fmt: skip
        widgets = {"license_checked_on": DateInput(format="%Y-%m-%d")}


class ClearanceForm(forms.Form):
    franchise_cleared_on = forms.DateField(label="Date the franchise lawyer cleared it", widget=DateInput())
    franchise_cleared_note = forms.CharField(label="Lawyer's name and what they cleared", max_length=200)


class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ["year", "planned_firms"]


class LineForm(forms.ModelForm):
    class Meta:
        model = BudgetLine
        fields = ["label", "milligrams", "founder_pay"]


class MonthForm(forms.Form):
    month = forms.IntegerField(min_value=1, max_value=12)


class CloseForm(forms.Form):
    actual_cost_mg = forms.IntegerField(label="What the year really cost, in milligrams of gold", min_value=0, max_value=10**15)


class ReportForm(forms.Form):
    text = forms.CharField(label="Paste the firm's report file", max_length=1000, widget=forms.Textarea(attrs={"rows": 8}))


class NetworkReportForm(forms.ModelForm):
    class Meta:
        model = NetworkReport
        fields = ["quarter", "stands_alone"]
