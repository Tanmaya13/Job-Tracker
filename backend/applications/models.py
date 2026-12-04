from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from jobtracker.base_model import BaseModel

from .constants import DEFAULT_NOTICE_DAYS
from .status import Status


def owner_field():
    """Owner of a row. Nullable only so old v1 rows survive until `assign_owner` claims them."""
    return models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="+"
    )


def resume_upload_path(instance, filename):
    return f"resumes/{instance.owner_id}/{filename}"


class HuntSettings(BaseModel):
    # One settings row per user (null only for an old v1 row before assign_owner).
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="+"
    )
    hunt_start_date = models.DateField(null=True, blank=True)
    resignation_date = models.DateField(null=True, blank=True)
    notice_period_days = models.PositiveIntegerField(
        default=DEFAULT_NOTICE_DAYS, validators=[MinValueValidator(1)]
    )
    last_working_day_override = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "hunt settings"

    @classmethod
    def load(cls, user):
        obj, _ = cls.objects.get_or_create(owner=user)
        return obj

    def __str__(self):
        return "Hunt settings"


class Company(BaseModel):
    owner = owner_field()
    name = models.CharField(max_length=200)
    website = models.URLField(blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "companies"
        ordering = ["name"]
        unique_together = [("owner", "name")]

    @classmethod
    def find_or_create(cls, owner, name):
        name = name.strip()
        existing = cls.objects.filter(owner=owner, name__iexact=name).first()
        return existing or cls.objects.create(owner=owner, name=name)

    def __str__(self):
        return self.name


class Resume(BaseModel):
    owner = owner_field()
    label = models.CharField(max_length=200)
    file = models.FileField(upload_to=resume_upload_path)
    uploaded_on = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.label


class Contact(BaseModel):
    class Role(models.TextChoices):
        RECRUITER = "recruiter", "Recruiter"
        REFERRER = "referrer", "Referrer"
        HIRING_MANAGER = "hiring_manager", "Hiring manager"
        OTHER = "other", "Other"

    owner = owner_field()
    name = models.CharField(max_length=200)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.OTHER)
    company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.SET_NULL)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    linkedin_url = models.URLField(blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Application(BaseModel):
    class Source(models.TextChoices):
        LINKEDIN = "linkedin", "LinkedIn"
        NAUKRI = "naukri", "Naukri"
        REFERRAL = "referral", "Referral"
        CAREERS_PAGE = "careers_page", "Careers page"
        RECRUITER = "recruiter", "Recruiter"
        OTHER = "other", "Other"

    class WorkMode(models.TextChoices):
        ONSITE = "onsite", "Onsite"
        HYBRID = "hybrid", "Hybrid"
        REMOTE = "remote", "Remote"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MED = "med", "Medium"
        HIGH = "high", "High"

    owner = owner_field()
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    role_title = models.CharField(max_length=200)
    job_url = models.URLField(blank=True)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.OTHER)
    date_applied = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.APPLIED)
    location = models.CharField(max_length=200, blank=True)
    work_mode = models.CharField(max_length=10, choices=WorkMode.choices, blank=True)
    salary_range = models.CharField(max_length=100, blank=True)
    resume = models.ForeignKey(Resume, null=True, blank=True, on_delete=models.SET_NULL)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MED)
    notes = models.TextField(blank=True)
    contacts = models.ManyToManyField(Contact, blank=True)

    class Meta:
        ordering = ["-modified_on"]

    def __str__(self):
        return f"{self.role_title} @ {self.company}"


class StatusChange(BaseModel):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="status_changes")
    from_status = models.CharField(max_length=20, blank=True)
    to_status = models.CharField(max_length=20)
    changed_at = models.DateTimeField()

    class Meta:
        ordering = ["changed_at", "id"]

    def __str__(self):
        return f"{self.from_status or '-'} -> {self.to_status}"


class Interview(BaseModel):
    class Mode(models.TextChoices):
        PHONE = "phone", "Phone"
        VIDEO = "video", "Video"
        ONSITE = "onsite", "Onsite"

    class Outcome(models.TextChoices):
        PENDING = "pending", "Pending"
        PASSED = "passed", "Passed"
        FAILED = "failed", "Failed"

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="interviews")
    round_name = models.CharField(max_length=200)
    scheduled_at = models.DateTimeField()
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.VIDEO)
    interviewers = models.CharField(max_length=300, blank=True)
    questions = models.TextField(blank=True)
    self_rating = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    outcome = models.CharField(max_length=10, choices=Outcome.choices, default=Outcome.PENDING)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["scheduled_at"]

    def __str__(self):
        return f"{self.round_name} ({self.application})"


class Reminder(BaseModel):
    owner = owner_field()
    application = models.ForeignKey(
        Application, null=True, blank=True, on_delete=models.CASCADE, related_name="reminders"
    )
    title = models.CharField(max_length=300)
    due_at = models.DateTimeField()
    done = models.BooleanField(default=False)

    class Meta:
        ordering = ["due_at"]

    def __str__(self):
        return self.title


class Offer(BaseModel):
    class Buyout(models.TextChoices):
        YES = "yes", "Yes"
        NO = "no", "No"
        PARTIAL = "partial", "Partial"

    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="offer")
    fixed_ctc = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    variable = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    joining_bonus = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    esops_other = models.TextField(blank=True)
    buyout = models.CharField(max_length=10, choices=Buyout.choices, blank=True)
    joining_date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=200, blank=True)
    benefits_notes = models.TextField(blank=True)
    decision_deadline = models.DateField(null=True, blank=True)

    @property
    def total_ctc(self):
        return sum(
            (v or Decimal("0") for v in (self.fixed_ctc, self.variable, self.joining_bonus)),
            Decimal("0"),
        )

    def __str__(self):
        return f"Offer for {self.application}"
