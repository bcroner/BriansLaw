from django import forms

from .models import Deadline, Intake, Matter, Member, QuarterReport


class DateInput(forms.DateInput):
    input_type = "date"

    def __init__(self, **kwargs):
        super().__init__(format="%Y-%m-%d", **kwargs)


def lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


class IntakeForm(forms.ModelForm):
    own_names = forms.CharField(
        label="Other names they use or used", required=False, widget=forms.Textarea(attrs={"rows": 2}), help_text="One per line"
    )
    other_names = forms.CharField(
        label="Who is on the other side?",
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="People and companies, one per line. For a landlord, copy the name from the lease.",
    )

    class Meta:
        model = Intake
        fields = ["name", "contact", "safe_contact", "topic", "urgent_date"]
        widgets = {"urgent_date": DateInput()}

    def clean_own_names(self):
        return self._names("own_names")

    def clean_other_names(self):
        return self._names("other_names")

    def _names(self, field):
        names = lines(self.cleaned_data[field])
        if any(len(n) > 120 for n in names):
            raise forms.ValidationError("Put each name on its own line, up to 120 characters.")
        return names


class ConflictForm(forms.Form):
    note = forms.CharField(label="Why?", widget=forms.Textarea(attrs={"rows": 3}))


class AcceptForm(forms.Form):
    fee = forms.ChoiceField(choices=Matter.Fee.choices)
    agreement_signed_on = forms.DateField(label="Client signed the fee agreement on", widget=DateInput())
    story = forms.CharField(label="What happened", required=False, widget=forms.Textarea(attrs={"rows": 6}))


class NoteForm(forms.Form):
    text = forms.CharField(label="Note", widget=forms.Textarea(attrs={"rows": 4}))


class DeadlineForm(forms.ModelForm):
    class Meta:
        model = Deadline
        fields = ["due", "what", "source"]
        widgets = {"due": DateInput()}


class TeamForm(forms.Form):
    member = forms.ModelChoiceField(Member.objects.filter(user__is_active=True), label="Give a colleague access")


class BillForm(forms.Form):
    milligrams = forms.IntegerField(label="Amount, in milligrams of gold", min_value=1, max_value=10**12)
    payer = forms.IntegerField(label="Client's NOMGR id", min_value=1, max_value=2**62)
    earned = forms.BooleanField(label="This work is done", required=False)


class QuarterForm(forms.ModelForm):
    class Meta:
        model = QuarterReport
        fields = ["quarter", "clients_ahead", "affordable", "stands_alone"]
