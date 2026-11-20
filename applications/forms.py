from django import forms

from applications.models import Application, Company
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
