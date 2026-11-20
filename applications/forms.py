from django import forms
from django.core.validators import MaxValueValidator, MinValueValidator
from django.utils import timezone

from applications.models import (
    Application,
    Company,
    Contact,
    HuntSettings,
    Interview,
    Offer,
    Reminder,
    Resume,
)
from applications.status import Status


class QuickAddForm(forms.Form):
    company_name = forms.CharField(max_length=200)
    role_title = forms.CharField(max_length=200)
    status = forms.ChoiceField(choices=Status.choices, initial=Status.APPLIED.value, required=False)
    source = forms.ChoiceField(choices=Application.Source.choices, required=False)

    def clean_company_name(self):
        return self.cleaned_data["company_name"].strip()

    def clean_status(self):
        return self.cleaned_data.get("status") or Status.APPLIED.value


class ApplicationForm(forms.ModelForm):
    company_name = forms.CharField(max_length=200)
    job_url = forms.URLField(required=False, assume_scheme="https")

    class Meta:
        model = Application
        exclude = ["company", "contacts", "created_at", "updated_at"]
        widgets = {
            "date_applied": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "notes": forms.Textarea(attrs={"rows": 4}),
        }

    field_order = ["company_name", "role_title"]

    def __init__(self, *args, editing=False, **kwargs):
        super().__init__(*args, **kwargs)
        if editing:
            del self.fields["status"]  # status changes only via the status control
        if self.instance.pk:
            self.fields["company_name"].initial = self.instance.company.name
        for name, field in self.fields.items():
            field.required = name in ("company_name", "role_title")
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs.setdefault("class", css)
            field.widget.attrs.setdefault("placeholder", field.label or name)

    def clean_company_name(self):
        return self.cleaned_data["company_name"].strip()

    def clean_date_applied(self):
        value = self.cleaned_data.get("date_applied")
        if value and value > timezone.localdate():
            raise forms.ValidationError("Date applied cannot be in the future.")
        return value

    def _default_if_blank(self, name):
        value = self.cleaned_data.get(name)
        return value or Application._meta.get_field(name).default

    def clean_source(self):
        return self._default_if_blank("source")

    def clean_priority(self):
        return self._default_if_blank("priority")

    def clean_status(self):
        return self._default_if_blank("status")

    def resolved_company(self):
        return Company.find_or_create(self.cleaned_data["company_name"])


def _style(form):
    for field in form.fields.values():
        if isinstance(field.widget, forms.HiddenInput):
            continue
        css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
        field.widget.attrs.setdefault("class", css)


class InterviewForm(forms.ModelForm):
    class Meta:
        model = Interview
        exclude = ["application"]
        widgets = {
            "scheduled_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "questions": forms.Textarea(attrs={"rows": 3}),
            "notes": forms.Textarea(attrs={"rows": 3}),
            "self_rating": forms.NumberInput(attrs={"min": 1, "max": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["scheduled_at"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"]
        _style(self)


class ReminderForm(forms.ModelForm):
    class Meta:
        model = Reminder
        fields = ["application", "title", "due_at"]
        widgets = {
            "application": forms.HiddenInput(),
            "due_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["application"].required = False
        _style(self)


class OfferForm(forms.ModelForm):
    class Meta:
        model = Offer
        exclude = ["application"]
        widgets = {
            "joining_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "decision_deadline": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "esops_other": forms.Textarea(attrs={"rows": 3}),
            "benefits_notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)


class HuntSettingsForm(forms.ModelForm):
    class Meta:
        model = HuntSettings
        fields = ["hunt_start_date", "resignation_date", "notice_period_days", "last_working_day_override"]
        widgets = {
            "hunt_start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "resignation_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "last_working_day_override": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "notice_period_days": forms.NumberInput(attrs={"min": 1, "max": 365}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["notice_period_days"].validators += [MinValueValidator(1), MaxValueValidator(365)]
        _style(self)


RESUME_EXTENSIONS = (".pdf", ".doc", ".docx")


class ResumeForm(forms.ModelForm):
    class Meta:
        model = Resume
        fields = ["label", "file"]

    def clean_file(self):
        upload = self.cleaned_data["file"]
        if not upload.name.lower().endswith(RESUME_EXTENSIONS):
            raise forms.ValidationError("Resume must be a .pdf, .doc or .docx file.")
        return upload


class ContactForm(forms.ModelForm):
    company_name = forms.CharField(max_length=200, required=False, label="Company")
    linkedin_url = forms.URLField(required=False, assume_scheme="https")

    class Meta:
        model = Contact
        fields = ["name", "role", "company_name", "email", "phone", "linkedin_url", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.company:
            self.fields["company_name"].initial = self.instance.company.name
        _style(self)

    def save(self, commit=True):
        name = self.cleaned_data["company_name"].strip()
        self.instance.company = Company.find_or_create(name) if name else None
        return super().save(commit)
