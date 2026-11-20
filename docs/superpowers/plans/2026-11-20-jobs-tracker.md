# Jobs Tracker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local, single-user Django app for tracking job applications through a
status pipeline. It has a Material 3–styled dashboard with job-hunt countdowns
and progress graphs, and Google sign-in restricted to the owner's Gmail.

**Architecture:** One Django project (`jobtracker`) with one app
(`applications`). Business rules live in plain functions under
`applications/services/` and take `today`/`now` as parameters so they are
testable without freezing time. Views are thin Django class- and function-based
views over those services. Pages are server-rendered templates on Bootstrap 5
with a custom M3 theme. Chart.js and SortableJS are vendored. Data (SQLite and
uploads) lives in a configurable data folder.

**Tech Stack:** Python 3.11, Django 5.2 LTS, django-allauth 65.x (Google
provider), python-dotenv, pytest + pytest-django, Bootstrap 5.3.3,
Chart.js 4.4.1, SortableJS 1.15.2, Fontsource Roboto / Roboto Flex (vendored).

**Spec:** `docs/superpowers/specs/2026-11-20-jobs-tracker-design.md`
**Mockups (visual reference for Tasks 7–12):** `docs/superpowers/specs/mockups/2026-11-20-dashboard-board-login.html`

## Global Constraints

- Server binds to `127.0.0.1` only. `ALLOWED_HOSTS = ["127.0.0.1", "localhost"]`.
- No page may load anything from a CDN or external host at runtime. All CSS/JS/fonts are served from `applications/static/vendor/`. The only external traffic is the Google OAuth flow.
- Data folder: env `JOBTRACKER_DATA_DIR`, default `<project>/data/`. SQLite at `<data>/jobtracker.sqlite3`, uploads at `<data>/media/`.
- Secrets (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `DJANGO_SECRET_KEY`) and `JOBTRACKER_ALLOWED_EMAILS` come from `.env` (git-ignored). `.env.example` documents them.
- `TIME_ZONE = "Asia/Kolkata"`, `USE_TZ = True`. Money is in lakhs (₹ L).
- M3 tokens (copy from mockup): primary `#3559A8`, on-primary `#FFFFFF`, primary-container `#D9E2FF`, on-primary-container `#001945`, secondary-container `#DCE2F9`, tertiary `#705574`, tertiary-container `#FAD8FD`, surface `#FAF9FD`, surface-container-low `#F4F3F8`, surface-container `#EEEDF2`, surface-container-high `#E8E7EC`, on-surface `#1A1B20`, on-surface-variant `#45464F`, outline `#C5C6D0`, error `#BA1A1A`, error-container `#FFDAD6`, success `#2E7D4F`, success-container `#C8F0D4`. Card radius 16px; pill (28px) search/buttons; 88px navigation rail.
- Constants in `applications/constants.py`: `FOLLOW_UP_DAYS = 10`, `QUIET_DAYS = 10`, `DEFAULT_NOTICE_DAYS = 90`, `SESSION_DAYS = 30`.
- Only company and role are required to add an application.
- Commit messages are plain descriptive text with **no 4+ digit numbers** (the owner's ticket-tracking convention treats those as ticket IDs). There is no ticket for this work. Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Commands are PowerShell, run from the project root. The venv python is `.venv\Scripts\python`.

## Review Focus

1. **Empty database:** a first-run dashboard with no applications, no settings and no offers must render without error. Rates show "—" (never a ZeroDivisionError), countdown cards show their prompts, and charts render empty. → Task 5 (`test_rates_none_when_no_applications`), Task 8 (`test_dashboard_renders_with_empty_database`).
2. **Board move to the same or an invalid status:** dropping a card back in its own column must not create a StatusChange. An unknown status or another user's/missing id returns 400/404, not 500. → Task 3 (`test_change_status_same_status_is_noop`, `test_change_status_rejects_unknown_status`), Task 9 (`test_move_invalid_status_returns_400`, `test_move_missing_application_returns_404`).
3. **Google email case and whitespace:** `Owner@Gmail.com ` must match an allow-list entry of `owner@gmail.com`. An empty allow-list lets nobody in. → Task 6 (`test_is_email_allowed_case_and_whitespace`, `test_empty_allow_list_denies_everyone`).
4. **Restore safety:** restoring into a database that already has data must refuse without changing anything. A zip containing `../` or absolute paths must be rejected. → Task 13 (`test_restore_refuses_non_empty_database`, `test_restore_rejects_path_traversal`).
5. **Notice edge dates:** a resignation date in the future, a last working day already in the past, and an override earlier than the resignation date must not show negative days or a progress bar outside 0–100%. → Task 4 (`test_future_resignation_progress_zero`, `test_served_after_lwd`, `test_progress_clamped`).

---

## File Structure

```
manage.py
requirements.txt  pytest.ini  .gitignore  .env.example  README.md
documentation/google-oauth-setup.md
jobtracker/  __init__.py  settings.py  paths.py  urls.py  wsgi.py
applications/
  apps.py  admin.py  constants.py  status.py  models.py  forms.py  urls.py
  auth.py                       # allow-list + allauth adapter
  context_processors.py         # nav badge
  services/__init__.py
  services/applications.py      # create/change status, follow-up, quiet
  services/countdown.py         # hunt countdown
  services/metrics.py           # KPIs, chart data
  services/backup.py            # zip build / restore
  views/__init__.py  dashboard.py  board.py  applications.py  records.py
        contacts.py  offers.py  reminders.py  hunt.py  backup.py  auth.py
  management/commands/restore_backup.py
  templates/base.html  templates/account/login.html  templates/account/denied.html
  templates/applications/*.html   templates/applications/partials/*.html
  static/css/theme.css  static/js/board.js  static/js/dashboard.js  static/js/app.js
  static/vendor/{bootstrap,chartjs,sortablejs,fonts}/...
  tests/  __init__.py  factories.py  test_*.py
```

---

### Task 1: Project scaffold with configurable data folder

**Files:**
- Create: `requirements.txt`, `pytest.ini`, `.gitignore`, `.env.example`, `manage.py`, `jobtracker/{__init__,settings,paths,urls,wsgi}.py`, `applications/{__init__,apps}.py`, `applications/tests/__init__.py`
- Test: `applications/tests/test_settings.py`

**Interfaces:**
- Produces: `jobtracker.paths.resolve_data_dir(env: Mapping[str, str], base_dir: Path) -> Path`; settings `BASE_DIR`, `DATA_DIR`, `MEDIA_ROOT = DATA_DIR / "media"`, `MEDIA_URL = "/media/"`.

- [ ] **Step 1: Initialise git and the venv**

Run: `git init; py -3.11 -m venv .venv`
Expected: `Initialized empty Git repository`. `.gitignore` contents: `.venv/`, `data/`, `.env`, `__pycache__/`, `*.pyc`, `.superpowers/`, `.pytest_cache/`.

- [ ] **Step 2: Write `requirements.txt` and install**

`Django>=5.2,<5.3`, `django-allauth[socialaccount]>=65.3,<66`, `python-dotenv>=1.0`, `pytest>=8`, `pytest-django>=4.9`.
Run: `.venv\Scripts\python -m pip install -r requirements.txt`
Expected: `Successfully installed ... Django-5.2...`

- [ ] **Step 3: Write the failing test**

```python
# applications/tests/test_settings.py
from pathlib import Path
from jobtracker.paths import resolve_data_dir

def test_data_dir_defaults_inside_project(tmp_path):
    assert resolve_data_dir({}, tmp_path) == tmp_path / "data"

def test_data_dir_env_override(tmp_path):
    target = tmp_path / "elsewhere"
    assert resolve_data_dir({"JOBTRACKER_DATA_DIR": str(target)}, tmp_path) == target

def test_database_and_media_live_in_data_dir(settings):
    assert Path(settings.DATABASES["default"]["NAME"]) == settings.DATA_DIR / "jobtracker.sqlite3"
    assert Path(settings.MEDIA_ROOT) == settings.DATA_DIR / "media"
```

- [ ] **Step 4: Run test to verify it fails**

Run: `.venv\Scripts\python -m pytest applications/tests/test_settings.py -v`
Expected: FAIL (`ModuleNotFoundError: jobtracker`)

- [ ] **Step 5: Implement the scaffold**

Generate with `.venv\Scripts\python -m django startproject jobtracker .` and `startapp applications`, then:
- `paths.py`: `resolve_data_dir` returns `Path(env["JOBTRACKER_DATA_DIR"])` if set and non-blank, else `base_dir / "data"`.
- `settings.py`: `load_dotenv(BASE_DIR / ".env")`. Set `DATA_DIR = resolve_data_dir(os.environ, BASE_DIR)` and create it (`mkdir(parents=True, exist_ok=True)`). `SECRET_KEY` comes from `DJANGO_SECRET_KEY`, falling back to a dev-only literal. `DEBUG = True`. Set `ALLOWED_HOSTS`, `TIME_ZONE` and `USE_TZ` per Global Constraints. Add `applications` to `INSTALLED_APPS`. Set `STATIC_URL = "static/"`.
- `pytest.ini`: `[pytest]`, `DJANGO_SETTINGS_MODULE = jobtracker.settings`, `python_files = test_*.py`.
- `.env.example`: `DJANGO_SECRET_KEY=`, `JOBTRACKER_DATA_DIR=`, `JOBTRACKER_ALLOWED_EMAILS=you@gmail.com`, `GOOGLE_CLIENT_ID=`, `GOOGLE_CLIENT_SECRET=`, each with a one-line comment.

- [ ] **Step 6: Run tests to verify they pass**

Run: `.venv\Scripts\python -m pytest -v`
Expected: 3 passed

- [ ] **Step 7: Commit**

```powershell
git add .
git commit -m "Add Django project scaffold with configurable data folder"
```
(Include the spec, plan and mockup already in `docs/`.)

---

### Task 2: Status pipeline and data model

**Files:**
- Create: `applications/constants.py`, `applications/status.py`, `applications/models.py`, `applications/admin.py`, migration `0001`
- Test: `applications/tests/test_models.py`

**Interfaces:**
- Produces, `applications.status`:
  - `class Status(models.TextChoices)` with values `wishlist "Wishlist"`, `applied "Applied"`, `screening "Screening"`, `technical "Technical"`, `hr_final "HR / Final"`, `offer "Offer"`, `accepted "Accepted"`, `rejected "Rejected"`, `withdrawn "Withdrawn"`, `ghosted "Ghosted"`.
  - `PIPELINE: list[str]` (Wishlist→Accepted in order); `TERMINAL: frozenset` (rejected, withdrawn, ghosted); `BOARD_COLUMNS: list[str]` (Wishlist→Offer); `IN_PROGRESS: frozenset` (applied, screening, technical, hr_final, offer).
  - `rank(status: str) -> int | None` (index in PIPELINE; None for terminal).
- Produces, `applications.models` (all `TextChoices` live alongside their model):
  - `HuntSettings(hunt_start_date: date|None, resignation_date: date|None, notice_period_days: int = DEFAULT_NOTICE_DAYS, last_working_day_override: date|None)` with classmethod `load() -> HuntSettings` (get_or_create pk=1).
  - `Company(name unique, website, notes)` with classmethod `find_or_create(name: str) -> Company` (case-insensitive match on stripped name).
  - `Resume(label, file → upload_to="resumes/", uploaded_on: date auto)`.
  - `Contact(name, role ∈ {recruiter, referrer, hiring_manager, other}, company FK null SET_NULL, email, phone, linkedin_url, notes)`.
  - `Application(company FK PROTECT, role_title, job_url, source ∈ {linkedin, naukri, referral, careers_page, recruiter, other} default other, date_applied: date|None, status default Status.APPLIED, location, work_mode ∈ {onsite, hybrid, remote, ""}, salary_range, resume FK null, priority ∈ {low, med, high} default med, notes, contacts M2M Contact blank, created_at, updated_at)`. Default ordering `-updated_at`.
  - `StatusChange(application FK CASCADE related_name="status_changes", from_status (blank ok), to_status, changed_at: datetime)`. Ordering `changed_at, id`.
  - `Interview(application FK related_name="interviews", round_name, scheduled_at, mode ∈ {phone, video, onsite}, interviewers, questions, self_rating 1–5 null, outcome ∈ {pending, passed, failed} default pending, notes)`.
  - `Reminder(application FK null related_name="reminders", title, due_at, done: bool, created_at auto)`.
  - `Offer(application OneToOne related_name="offer", fixed_ctc, variable, joining_bonus: Decimal(6,2) null, esops_other, buyout ∈ {yes, no, partial, ""}, joining_date, location, benefits_notes, decision_deadline)` with property `total_ctc -> Decimal` (None counts as 0).
- All models registered in admin.

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from decimal import Decimal
from django.db.models import ProtectedError
from applications.status import Status, PIPELINE, BOARD_COLUMNS, rank
from applications.models import HuntSettings, Company, Application, Offer

def test_pipeline_order():
    assert PIPELINE == ["wishlist","applied","screening","technical","hr_final","offer","accepted"]
    assert BOARD_COLUMNS == PIPELINE[:-1]
    assert rank("screening") == 2 and rank("ghosted") is None

@pytest.mark.django_db
def test_hunt_settings_singleton():
    a = HuntSettings.load(); b = HuntSettings.load()
    assert a.pk == b.pk == 1 and a.notice_period_days == 90

@pytest.mark.django_db
def test_company_find_or_create_case_insensitive():
    c = Company.find_or_create("Acme Cloud")
    assert Company.find_or_create("  acme cloud ") == c and Company.objects.count() == 1

@pytest.mark.django_db
def test_application_defaults_and_protect():
    app = Application.objects.create(company=Company.find_or_create("Acme"), role_title="SDE-2")
    assert app.status == Status.APPLIED and app.priority == "med"
    with pytest.raises(ProtectedError):
        app.company.delete()

@pytest.mark.django_db
def test_offer_total_ctc_treats_blank_as_zero():
    app = Application.objects.create(company=Company.find_or_create("Acme"), role_title="SDE-2")
    offer = Offer.objects.create(application=app, fixed_ctc=Decimal("24.00"), variable=None, joining_bonus=Decimal("2.50"))
    assert offer.total_ctc == Decimal("26.50")
```

- [ ] **Step 2: Run to verify failure**

Run: `.venv\Scripts\python -m pytest applications/tests/test_models.py -v`
Expected: FAIL (ImportError)

- [ ] **Step 3: Implement `constants.py`, `status.py`, `models.py`, `admin.py`; run `makemigrations applications`**

- [ ] **Step 4: Run tests**

Run: `.venv\Scripts\python -m pytest -v`
Expected: all pass

- [ ] **Step 5: Commit** — `git commit -m "Add status pipeline and data models"`

---

### Task 3: Application services (status changes, backfill, follow-ups, quiet)

**Files:**
- Create: `applications/services/__init__.py`, `applications/services/applications.py`, `applications/tests/factories.py`
- Test: `applications/tests/test_application_services.py`

**Interfaces:**
- Consumes: models and `status` from Task 2.
- Produces (`applications.services.applications`):
  - `create_application(*, company: Company, role_title: str, now: datetime | None = None, **fields) -> Application`. Saves the application and records the initial `StatusChange(from_status="", to_status=app.status)`. `changed_at` is the date applied at 12:00 local time when `rank(status) >= rank("applied")` (or the status is terminal) and `date_applied` is set; otherwise it is `now`. If the status is Applied or later and `date_applied` is empty, `date_applied` is set to `now`'s local date.
  - `change_status(app: Application, new_status: str, *, now: datetime | None = None) -> StatusChange | None`. Returns None (with no write) when `new_status == app.status`. Raises `ValueError` for values not in `Status.values`. Otherwise saves the app and returns the new StatusChange. Moving to Applied with no `date_applied` sets it.
  - `follow_up_suggestion(app: Application, *, now: datetime) -> dict` returns `{"title": f"Follow up · {app.company.name}", "due_at": now + timedelta(days=FOLLOW_UP_DAYS)}`.
  - `last_activity(app: Application) -> datetime` is the latest of the last StatusChange `changed_at`, past interview `scheduled_at`, and reminder `created_at`.
  - `quiet_applications(*, now: datetime) -> list[Application]` returns apps in `IN_PROGRESS` whose `last_activity` is ≥ `QUIET_DAYS` days before `now`, oldest first.
- Produces (`tests/factories.py`): `make_app(company="Acme", role="SDE-2", status="applied", date_applied=None, source="other", now=None) -> Application`, which calls `create_application`. `aware(y, m, d, h=12) -> datetime` in Asia/Kolkata.

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from datetime import date
from applications.services.applications import (
    change_status, follow_up_suggestion, quiet_applications)
from applications.tests.factories import make_app, aware

pytestmark = pytest.mark.django_db
NOW = aware(2026, 11, 20)

def test_backfilled_application_dated_to_date_applied():
    app = make_app(date_applied=date(2026, 10, 1), now=NOW)
    sc = app.status_changes.get()
    assert sc.from_status == "" and sc.to_status == "applied"
    assert sc.changed_at == aware(2026, 10, 1)

def test_wishlist_application_dated_now_and_no_date_applied():
    app = make_app(status="wishlist", now=NOW)
    assert app.status_changes.get().changed_at == NOW and app.date_applied is None

def test_applied_without_date_gets_today():
    assert make_app(now=NOW).date_applied == date(2026, 11, 20)

def test_change_status_records_history():
    app = make_app(now=NOW)
    sc = change_status(app, "screening", now=aware(2026, 11, 21))
    assert (sc.from_status, sc.to_status) == ("applied", "screening")
    app.refresh_from_db(); assert app.status == "screening"

def test_change_status_same_status_is_noop():
    app = make_app(now=NOW)
    assert change_status(app, "applied", now=NOW) is None
    assert app.status_changes.count() == 1

def test_change_status_rejects_unknown_status():
    with pytest.raises(ValueError):
        change_status(make_app(now=NOW), "hired", now=NOW)

def test_follow_up_suggestion_ten_days_out():
    s = follow_up_suggestion(make_app(company="Globex", now=NOW), now=NOW)
    assert s == {"title": "Follow up · Globex", "due_at": aware(2026, 11, 30)}

def test_quiet_applications_threshold():
    quiet = make_app(company="Old", date_applied=date(2026, 11, 10), now=NOW)   # exactly 10 days
    make_app(company="Fresh", date_applied=date(2026, 11, 15), now=NOW)
    make_app(company="Dead", status="rejected", date_applied=date(2026, 9, 1), now=NOW)
    assert quiet_applications(now=NOW) == [quiet]
```

- [ ] **Step 2: Run to verify failure** — `.venv\Scripts\python -m pytest applications/tests/test_application_services.py -v` → FAIL (ImportError)
- [ ] **Step 3: Implement the services and factories per Interfaces**
- [ ] **Step 4: Run tests** → all pass
- [ ] **Step 5: Commit** — `git commit -m "Add status change, backfill and follow-up services"`

---

### Task 4: Hunt countdown service

**Files:**
- Create: `applications/services/countdown.py`
- Test: `applications/tests/test_countdown.py`

**Interfaces:**
- Produces:
```python
@dataclass(frozen=True)
class HuntCountdown:
    hunt_start: date | None
    days_since_hunt: int | None
    last_working_day: date | None
    notice_state: str            # "not_resigned" | "serving" | "served"
    days_remaining: int | None   # calendar days, LWD - today
    working_days_remaining: int | None  # Mon–Fri dates d with today < d <= LWD
    progress_pct: int            # 0..100, floor

def compute_countdown(s: HuntSettings, earliest_applied: date | None, today: date) -> HuntCountdown
```
- Rules (from spec): `hunt_start = s.hunt_start_date or earliest_applied`. `LWD = override or resignation + notice_days - 1`. `notice_state` is `"not_resigned"` when there is no resignation and no override, `"served"` when today > LWD, else `"serving"`. In the served and not_resigned states, `days_remaining` and `working_days_remaining` are None. Progress = floor(100 × (today − resignation).days / total), where total = (LWD − resignation).days + 1, clamped to 0..100. With only an override set (no resignation date), use `notice_days` as the total and `LWD − notice_days + 1` as the start.

- [ ] **Step 1: Write the failing tests**

```python
from datetime import date
from applications.models import HuntSettings
from applications.services.countdown import compute_countdown

T = date(2026, 11, 20)
def hs(**kw): return HuntSettings(notice_period_days=kw.pop("notice", 90), **kw)

def test_serving_notice():
    c = compute_countdown(hs(hunt_start_date=date(2026,10,4), resignation_date=date(2026,10,17)), None, T)
    assert c.days_since_hunt == 47
    assert c.last_working_day == date(2027, 1, 14)
    assert (c.notice_state, c.days_remaining, c.working_days_remaining, c.progress_pct) == ("serving", 55, 39, 37)

def test_hunt_start_falls_back_to_earliest_application():
    c = compute_countdown(hs(), date(2026, 11, 1), T)
    assert c.hunt_start == date(2026, 11, 1) and c.days_since_hunt == 19

def test_no_start_no_applications():
    c = compute_countdown(hs(), None, T)
    assert c.days_since_hunt is None and c.notice_state == "not_resigned" and c.last_working_day is None

def test_override_wins():
    c = compute_countdown(hs(resignation_date=date(2026,10,17), last_working_day_override=date(2026,12,31)), None, T)
    assert c.last_working_day == date(2026, 12, 31) and c.days_remaining == 41

def test_future_resignation_progress_zero():
    c = compute_countdown(hs(resignation_date=date(2026,12,1)), None, T)
    assert c.notice_state == "serving" and c.progress_pct == 0 and c.days_remaining > 0

def test_served_after_lwd():
    c = compute_countdown(hs(resignation_date=date(2026,8,1)), None, T)
    assert c.notice_state == "served" and c.days_remaining is None

def test_progress_clamped():
    c = compute_countdown(hs(resignation_date=date(2026,11,10), last_working_day_override=date(2026,11,5)), None, T)
    assert c.notice_state == "served" and 0 <= c.progress_pct <= 100
```

- [ ] **Step 2: Run to verify failure** → FAIL (ImportError)
- [ ] **Step 3: Implement `compute_countdown`**
- [ ] **Step 4: Run tests** → all pass
- [ ] **Step 5: Commit** — `git commit -m "Add job hunt countdown calculations"`

---

### Task 5: Metrics service (KPIs and chart data)

**Files:**
- Create: `applications/services/metrics.py`
- Test: `applications/tests/test_metrics.py`

**Interfaces:**
- Consumes: `Application`, `StatusChange`, `Interview`, `Offer`, `status` helpers.
- Definitions (from spec), based on each app's set of `to_status` values in StatusChange history up to `as_of`:
  - *applied* = any status with rank ≥ applied, or rejected/ghosted reached.
  - *responded* = any status with rank ≥ screening, or rejected reached.
  - *callback* = any status with rank ≥ screening.
  - An app that reached withdrawn without responding is excluded from every rate.
- Produces:
  - `response_rate(apps: QuerySet, *, as_of: datetime | None = None) -> float | None` (0–100, None when the denominator is 0).
  - `callback_by_source(apps) -> list[dict(source: str, label: str, rate: float | None, applied: int)]`, sorted by rate desc, with None last.
  - `weekly_applications(apps, *, today: date, weeks: int = 8) -> list[dict(week_start: date, applied: int, responses: int)]`. Weeks start on Monday and are oldest first, ending with the current week. `applied` is grouped by `date_applied`. `responses` is grouped by the date of each app's first responding StatusChange.
  - `funnel(apps) -> list[dict(status, label, count)]` for applied, screening, technical, hr_final, offer, where count = apps that ever reached a rank ≥ that stage.
  - `status_breakdown(apps) -> list[dict(key, label, count)]` with keys `in_progress` (applied + screening), `interviewing` (technical + hr_final + offer), `accepted`, `rejected`, `withdrawn`, `ghosted` (current status; wishlist excluded).
  - `avg_days_per_stage(apps) -> dict[str, float]` based on durations between consecutive StatusChanges, keyed by the from-stage.
  - `kpis(*, now: datetime) -> dict` with keys `active` (IN_PROGRESS count), `applied_this_week`, `interviews_this_week`, `interviews_last_week`, `response_rate`, `response_rate_delta` (now vs 7 days ago, None if either is None), `offers` (status = offer count), `next_decision_days` (days to the nearest future `decision_deadline` or None).

- [ ] **Step 1: Write the failing tests** (use `make_app` + `change_status` with explicit `now`)

```python
import pytest
from datetime import date
from applications.models import Application
from applications.services.applications import change_status
from applications.services import metrics as m
from applications.tests.factories import make_app, aware
pytestmark = pytest.mark.django_db
NOW = aware(2026, 11, 20)

def _seed():
    a = make_app(company="A", source="referral", date_applied=date(2026,11,2), now=NOW); change_status(a, "screening", now=aware(2026,11,5))
    b = make_app(company="B", source="linkedin", date_applied=date(2026,11,3), now=NOW); change_status(b, "rejected", now=aware(2026,11,10))
    make_app(company="C", source="linkedin", date_applied=date(2026,11,4), now=NOW)                       # no reply
    d = make_app(company="D", source="linkedin", date_applied=date(2026,11,4), now=NOW); change_status(d, "withdrawn", now=aware(2026,11,6))
    e = make_app(company="E", source="referral", status="wishlist", now=NOW); change_status(e, "screening", now=aware(2026,11,12))

def test_rates_none_when_no_applications():
    assert m.response_rate(Application.objects.all()) is None
    assert m.kpis(now=NOW)["response_rate"] is None

def test_response_rate_definition():
    _seed()   # applied: A,B,C,E (D withdrawn excluded); responded: A,B,E
    assert m.response_rate(Application.objects.all()) == pytest.approx(75.0)

def test_callback_by_source_excludes_rejections():
    _seed()
    rows = {r["source"]: r for r in m.callback_by_source(Application.objects.all())}
    assert rows["referral"]["rate"] == pytest.approx(100.0)
    assert rows["linkedin"]["rate"] == pytest.approx(0.0) and rows["linkedin"]["applied"] == 2

def test_weekly_applications_groups_by_date_applied():
    _seed()
    weeks = m.weekly_applications(Application.objects.all(), today=date(2026,11,20), weeks=3)
    assert [w["week_start"] for w in weeks] == [date(2026,11,2), date(2026,11,9), date(2026,11,16)]
    assert [w["applied"] for w in weeks] == [4, 0, 0]       # A,B,C,D by date_applied (withdrawn still counts as effort); E has none
    assert [w["responses"] for w in weeks] == [1, 2, 0]     # A (5 Nov) | B rejected, E screening

def test_funnel_counts_reached_stages():
    _seed()   # funnel counts every app that reached the stage, withdrawn included
    assert [f["count"] for f in m.funnel(Application.objects.all())][:2] == [5, 2]
```

- [ ] **Step 2: Run to verify failure** → FAIL (ImportError)
- [ ] **Step 3: Implement `metrics.py`.** Load each app's statuses once with `prefetch_related("status_changes")` and do the classification in Python. The data is single-user and small.
- [ ] **Step 4: Run tests** → all pass
- [ ] **Step 5: Commit** — `git commit -m "Add dashboard metrics and chart data"`

---

### Task 6: Google sign-in restricted to the owner

**Files:**
- Create: `applications/auth.py`, `applications/views/auth.py`, `applications/templates/account/denied.html`
- Modify: `jobtracker/settings.py`, `jobtracker/urls.py`
- Test: `applications/tests/test_auth.py`

**Interfaces:**
- Produces:
  - `applications.auth.is_email_allowed(email: str | None, allow_list: str) -> bool`. `allow_list` is comma-separated. Matching is case-insensitive with surrounding whitespace stripped. An empty list or None email returns False.
  - `applications.auth.AllowListSocialAccountAdapter(DefaultSocialAccountAdapter)`. `pre_social_login(request, sociallogin)` raises `ImmediateHttpResponse(redirect("access_denied"))` when the Google email is not allowed. `is_open_for_signup` returns the same check.
  - URL name `access_denied` → `/accounts/denied/`, a public page.
- Settings: add `django.contrib.sites`, `allauth`, `allauth.account`, `allauth.socialaccount`, `allauth.socialaccount.providers.google` to INSTALLED_APPS, plus `allauth.account.middleware.AccountMiddleware` and `django.contrib.auth.middleware.LoginRequiredMiddleware` (last). Other values: `SITE_ID = 1`, `LOGIN_URL = "/accounts/login/"`, `LOGIN_REDIRECT_URL = "/"`, `ACCOUNT_LOGOUT_REDIRECT_URL = "/accounts/login/"`, `SOCIALACCOUNT_ONLY = True`, `ACCOUNT_EMAIL_VERIFICATION = "none"`, `SOCIALACCOUNT_LOGIN_ON_GET = False`, `SOCIALACCOUNT_AUTO_SIGNUP = True`, `SOCIALACCOUNT_ADAPTER = "applications.auth.AllowListSocialAccountAdapter"`, `SOCIALACCOUNT_PROVIDERS = {"google": {"APP": {"client_id": env GOOGLE_CLIENT_ID, "secret": env GOOGLE_CLIENT_SECRET}, "SCOPE": ["profile", "email"]}}`, `JOBTRACKER_ALLOWED_EMAILS = env`, `SESSION_COOKIE_AGE = SESSION_DAYS * 86400`.
- Public views must be decorated `@login_not_required`. Django admin login stays available as the fallback.

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from applications.auth import is_email_allowed

def test_is_email_allowed_case_and_whitespace():
    assert is_email_allowed("Owner@Gmail.com ", "owner@gmail.com")
    assert is_email_allowed("b@x.com", " a@x.com , B@x.com ")
    assert not is_email_allowed("intruder@gmail.com", "owner@gmail.com")

def test_empty_allow_list_denies_everyone():
    assert not is_email_allowed("owner@gmail.com", "")
    assert not is_email_allowed(None, "owner@gmail.com")

@pytest.mark.django_db
def test_anonymous_redirected_to_login(client):
    r = client.get("/")
    assert r.status_code == 302 and r["Location"].startswith("/accounts/login/")

@pytest.mark.django_db
def test_login_and_denied_pages_are_public(client):
    assert client.get("/accounts/login/").status_code == 200
    assert client.get("/accounts/denied/").status_code == 200

@pytest.mark.django_db
def test_adapter_blocks_unlisted_email(rf, settings):
    from allauth.core.exceptions import ImmediateHttpResponse
    from applications.auth import AllowListSocialAccountAdapter
    settings.JOBTRACKER_ALLOWED_EMAILS = "owner@gmail.com"
    class Login:  # minimal stand-in for SocialLogin
        user = type("U", (), {"email": "intruder@gmail.com"})()
        email_addresses = []
    with pytest.raises(ImmediateHttpResponse):
        AllowListSocialAccountAdapter().pre_social_login(rf.get("/"), Login())
```
(`/` needs a temporary view for this test. Add a placeholder `dashboard` view returning "ok", which Task 8 replaces.)

- [ ] **Step 2: Run to verify failure** → FAIL
- [ ] **Step 3: Implement.** Read the email from `sociallogin.user.email`, falling back to the first of `sociallogin.email_addresses`. Run `migrate`.
- [ ] **Step 4: Run tests** → all pass. If `/accounts/login/` returns 302 under `LoginRequiredMiddleware`, wrap allauth's URL include so its views are exempt, then re-run.
- [ ] **Step 5: Commit** — `git commit -m "Add Google sign-in limited to allow-listed emails"`

---

### Task 7: Material 3 base layout, vendored assets and sign-in page

**Files:**
- Create: `applications/static/vendor/...`, `applications/static/css/theme.css`, `applications/static/js/app.js`, `applications/templates/base.html`, `applications/templates/account/login.html`, `applications/context_processors.py`
- Modify: `jobtracker/settings.py` (context processor)
- Test: `applications/tests/test_layout.py`

**Interfaces:**
- Consumes: `Reminder` (Task 2), allauth `provider_login_url` tag.
- Produces:
  - `context_processors.nav(request) -> {"overdue_count": int}` (reminders not done with `due_at < now`; 0 when anonymous).
  - `base.html` blocks: `title`, `page_title`, `page_subtitle`, `content`, `extra_js`. It contains the navigation rail (FAB "+" opening the quick-add modal, then Dashboard, Board, List, Contacts, Offers, Reminders with the badge, and My hunt), a top bar (pill search submitting `GET /applications/?q=`, avatar initial, sign-out), and a Bootstrap toast container `#snackbar`. The quick-add modal posts to `application_quick_add`, which Task 10 defines. Until then the form action is `{% url 'application_quick_add' %}`, so add it to `urls.py` as a stub when this task lands.
  - `theme.css` overrides Bootstrap CSS variables with the Global Constraints tokens and defines classes `.m3-rail`, `.m3-card` (`.filled`, `.tonal`, `.elevated`), `.m3-hero`, `.m3-kpi`, `.m3-chip-up`, `.m3-chip-down` and `.m3-pill`, matching the mockup.
  - `app.js`: `window.showSnackbar(message: str, actionLabel?: str, onAction?: fn)` and a CSRF helper `window.csrfFetch(url, options)`.

- [ ] **Step 1: Vendor assets** (one-time downloads into `applications/static/vendor/`):
  - `https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css` and `.../dist/js/bootstrap.bundle.min.js`
  - `https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.js`
  - `https://cdn.jsdelivr.net/npm/sortablejs@1.15.2/Sortable.min.js`
  - Roboto 400/500/700 latin woff2 from `https://cdn.jsdelivr.net/npm/@fontsource/roboto@5.0.8/files/roboto-latin-{400,500,700}-normal.woff2`, and Roboto Flex from `@fontsource-variable/roboto-flex@5.0.15/files/roboto-flex-latin-wght-normal.woff2`. If a path 404s, list the package's `files/` directory on jsdelivr and pick the latin woff2. Declare the `@font-face` rules in `theme.css`.

  Verify: `Get-ChildItem applications/static/vendor -Recurse` lists all files with non-zero size.

- [ ] **Step 2: Write the failing tests**

```python
import pytest, re
from django.contrib.auth.models import User
from applications.models import Reminder
from applications.tests.factories import aware
pytestmark = pytest.mark.django_db

@pytest.fixture
def owner(client):
    u = User.objects.create_user("owner", "owner@gmail.com"); client.force_login(u); return u

def test_base_layout_has_rail_and_no_external_assets(client, owner):
    html = client.get("/").content.decode()
    for label in ["Dashboard", "Board", "List", "Contacts", "Offers", "Reminders", "My hunt"]:
        assert label in html
    assert not re.search(r'(src|href)="https?://', html)

def test_overdue_badge_count(client, owner):
    Reminder.objects.create(title="x", due_at=aware(2020, 1, 1))
    Reminder.objects.create(title="y", due_at=aware(2020, 1, 1), done=True)
    assert client.get("/").context["overdue_count"] == 1

def test_login_page_shows_only_google(client):
    html = client.get("/accounts/login/").content.decode()
    assert "Sign in with Google" in html and 'name="password"' not in html
```
(The placeholder dashboard view must render `base.html` from now on.)

- [ ] **Step 3: Run to verify failure** → FAIL
- [ ] **Step 4: Implement the templates, CSS, JS and context processor.** The sign-in page copies mockup 3: gradient background, a centred 28px-radius card, the title "Jobs Tracker", the subtitle "Your private job-switch command centre", and the "Sign in with Google" button posting to `{% provider_login_url 'google' %}`.
- [ ] **Step 5: Run tests** → all pass
- [ ] **Step 6: Commit** — `git commit -m "Add Material 3 themed layout, vendored assets and sign-in page"`

---

### Task 8: Dashboard

**Files:**
- Create: `applications/views/dashboard.py`, `applications/templates/applications/dashboard.html`, `applications/static/js/dashboard.js`, `applications/urls.py` (if not yet present)
- Test: `applications/tests/test_dashboard.py`

**Interfaces:**
- Consumes: `compute_countdown` (Task 4), `metrics.*` (Task 5), `quiet_applications` (Task 3), `HuntSettings.load()`.
- Produces: URL name `dashboard` at `/`. The template context includes `countdown: HuntCountdown`, `kpis: dict`, `today_items: list[dict(kind ∈ {"overdue", "reminder", "interview", "quiet"}, title, when_label, url)]` (ordered overdue → today's reminders → interviews in the next 7 days → quiet apps), `greeting: str` ("Good morning/afternoon/evening, {first name or email local part}"), and `chart_data`, emitted with `{{ chart_data|json_script:"chart-data" }}`, with keys `weekly`, `funnel`, `callback`, `breakdown` (outputs of the Task 5 functions with dates as ISO strings). `stage_days` (from `avg_days_per_stage`) is rendered server-side as a small "avg N days" caption next to each funnel bar.
- Layout follows mockup 1:
  - **Hero row:** filled = Days Since Job Hunt, elevated = Last Working Day, tonal = Notice Remaining with working days and a progress bar.
  - **Prompts:** "Set your start date" and "Not resigned yet" link to `hunt_settings`. "Notice served" is shown after the last working day.
  - **KPI row:** four cards with chips.
  - **Charts:** weekly (2fr) beside funnel (1fr), then callback / breakdown ring / Today panel.
- `dashboard.js` builds the four Chart.js charts from `#chart-data` using the M3 token colours. **Load the `dataviz` skill before writing this file.** Each chart shows an empty-state message when it has no data.

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from datetime import date
from applications.models import HuntSettings
pytestmark = pytest.mark.django_db
# reuse `owner` fixture: move it to applications/tests/conftest.py in this task

def test_dashboard_renders_with_empty_database(client, owner):
    r = client.get("/")
    assert r.status_code == 200
    html = r.content.decode()
    assert "Set your start date" in html and "Not resigned yet" in html and "—" in html

def test_dashboard_hero_values(client, owner, monkeypatch):
    s = HuntSettings.load(); s.hunt_start_date = date(2026,10,4); s.resignation_date = date(2026,10,17); s.save()
    monkeypatch.setattr("applications.views.dashboard.timezone.localdate", lambda: date(2026,11,20))
    html = client.get("/").content.decode()
    assert "47" in html and "14 Jan 2027" in html and "55" in html and "39 working days" in html

def test_chart_data_embedded(client, owner):
    html = client.get("/").content.decode()
    assert 'id="chart-data"' in html
```

- [ ] **Step 2: Run to verify failure** → FAIL
- [ ] **Step 3: Implement the view, template and JS.** The view reads `today = timezone.localdate()` and `now = timezone.now()` once and passes them down. Date format is `j M Y`.
- [ ] **Step 4: Run tests** → all pass
- [ ] **Step 5: Manual check:** run `.venv\Scripts\python manage.py runserver 127.0.0.1:8000`, log in via `/admin/` with a superuser, open `/` and compare it with mockup 1. Charts must draw, and the browser devtools Network tab must show no external requests.
- [ ] **Step 6: Commit** — `git commit -m "Add dashboard with countdowns, KPIs and progress charts"`

---

### Task 9: Board with drag-and-drop

**Files:**
- Create: `applications/views/board.py`, `applications/templates/applications/board.html`, `applications/static/js/board.js`
- Test: `applications/tests/test_board.py`

**Interfaces:**
- Consumes: `change_status`, `follow_up_suggestion` (Task 3); `BOARD_COLUMNS`, `TERMINAL` (Task 2); `showSnackbar`, `csrfFetch` (Task 7).
- Produces:
  - `GET /board/` (name `board`). Query `?show_closed=1` adds Accepted plus the terminal columns. Optional filters `source`, `priority`.
  - Context `columns: list[dict(status, label, apps: list[Application])]`. Each app carries an annotated `days_in_stage: int` (today − last StatusChange date).
  - `POST /board/move/` (name `board_move`), form fields `application_id`, `status`, returning JSON:
    - success: `{"ok": true, "status": str, "days_in_stage": int, "follow_up": {"title", "due_at" (ISO)} | null}`. `follow_up` is set only when the new status is `applied`.
    - same status: 200 with `{"ok": true, "unchanged": true}`
    - unknown status: 400 `{"ok": false, "error": "invalid status"}`
    - missing app: 404
  - `board.js` uses SortableJS with a shared group across columns. On drop it POSTs and, on error, moves the card back and shows a snackbar. When `follow_up` is set, it shows the snackbar "Add follow-up reminder in 10 days?" with an **Add** action that POSTs to `reminder_create` (Task 11) with `application`, `title` and `due_at`.
- Cards follow mockup 2: company in bold, role, source on the left, days in stage or a HIGH tag on the right, and a link to the detail page.

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from applications.tests.factories import make_app
pytestmark = pytest.mark.django_db

def test_board_columns_and_hidden_closed(client, owner):
    make_app(company="Live"); make_app(company="Gone", status="rejected")
    cols = client.get("/board/").context["columns"]
    assert [c["status"] for c in cols] == ["wishlist","applied","screening","technical","hr_final","offer"]
    assert "Gone" not in client.get("/board/").content.decode()
    assert "Gone" in client.get("/board/?show_closed=1").content.decode()

def test_move_changes_status(client, owner):
    app = make_app()
    r = client.post("/board/move/", {"application_id": app.pk, "status": "screening"})
    assert r.json()["ok"] and r.json()["follow_up"] is None
    assert app.status_changes.count() == 2

def test_move_to_applied_suggests_follow_up(client, owner):
    app = make_app(status="wishlist")
    assert client.post("/board/move/", {"application_id": app.pk, "status": "applied"}).json()["follow_up"]["title"].startswith("Follow up")

def test_move_same_status_unchanged(client, owner):
    app = make_app()
    assert client.post("/board/move/", {"application_id": app.pk, "status": "applied"}).json().get("unchanged")
    assert app.status_changes.count() == 1

def test_move_invalid_status_returns_400(client, owner):
    assert client.post("/board/move/", {"application_id": make_app().pk, "status": "hired"}).status_code == 400

def test_move_missing_application_returns_404(client, owner):
    assert client.post("/board/move/", {"application_id": 999, "status": "applied"}).status_code == 404
```

- [ ] **Step 2: Run to verify failure** → FAIL
- [ ] **Step 3: Implement the views, template and JS**
- [ ] **Step 4: Run tests** → all pass
- [ ] **Step 5: Manual check:** drag a card across columns in the browser, reload, and confirm the card has persisted in its new column.
- [ ] **Step 6: Commit** — `git commit -m "Add drag-and-drop status board"`

---

### Task 10: Application list, quick add, create/edit/delete, detail and timeline

**Files:**
- Create: `applications/forms.py`, `applications/views/applications.py`, templates `application_list.html`, `application_form.html`, `application_detail.html`, `partials/timeline.html`
- Test: `applications/tests/test_application_views.py`

**Interfaces:**
- Consumes: `create_application`, `change_status`, `follow_up_suggestion` (Task 3); `Company.find_or_create`.
- Produces:
  - `QuickAddForm(company_name: str required, role_title: str required, status default "applied", source optional)`.
  - `ApplicationForm`, a ModelForm over every Application field except `company`, `contacts` and the timestamps, plus a `company_name` char field resolved via `find_or_create`. Only `company_name` and `role_title` are required.
  - URLs (names):
    - `application_list` → `/applications/`, with GET `q` (icontains on company name, role and notes), `status`, `source`, `priority`, and `sort` ∈ {company, -date_applied, date_applied, status, -updated_at}, defaulting to `-updated_at`.
    - `application_quick_add` → POST `/applications/quick-add/`, which redirects to the detail page.
    - `application_create` → `/applications/new/`.
    - `application_detail` → `/applications/<pk>/`.
    - `application_edit` → `/applications/<pk>/edit/`. Status is **not** edited here; it changes only through the status control.
    - `application_delete` → `/applications/<pk>/delete/` (POST, with a confirm dialog), which redirects to the list.
    - `application_status` → POST `/applications/<pk>/status/` with field `status`. It redirects to the detail page, adding `?follow_up=1` when the new status is Applied.
    - `status_change_edit` → POST `/applications/<pk>/timeline/<sc_pk>/` with field `changed_at` (datetime-local). It returns 404 if the change belongs to another application.
  - Detail page sections: header (company, role, status chip, status dropdown, edit and delete), fields, timeline, interviews, reminders, contacts, offer. Task 11 fills the last four sections. When `?follow_up=1` is present, a reminder form is pre-filled from `follow_up_suggestion`.

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from applications.models import Application, Company
from applications.tests.factories import make_app
pytestmark = pytest.mark.django_db

def test_quick_add_needs_only_company_and_role(client, owner):
    r = client.post("/applications/quick-add/", {"company_name": "Acme", "role_title": "SDE-2"})
    app = Application.objects.get()
    assert r.status_code == 302 and r["Location"] == f"/applications/{app.pk}/"
    assert app.status == "applied" and app.status_changes.count() == 1

def test_quick_add_reuses_company_case_insensitively(client, owner):
    make_app(company="Acme")
    client.post("/applications/quick-add/", {"company_name": "acme", "role_title": "SDE-3"})
    assert Company.objects.count() == 1

def test_list_search_and_filter(client, owner):
    make_app(company="Acme", role="Backend"); make_app(company="Globex", role="Frontend", status="screening")
    assert [a.company.name for a in client.get("/applications/?q=back").context["applications"]] == ["Acme"]
    assert [a.company.name for a in client.get("/applications/?status=screening").context["applications"]] == ["Globex"]

def test_status_change_to_applied_offers_follow_up(client, owner):
    app = make_app(status="wishlist")
    r = client.post(f"/applications/{app.pk}/status/", {"status": "applied"})
    assert r["Location"] == f"/applications/{app.pk}/?follow_up=1"
    assert "Follow up · Acme" in client.get(r["Location"]).content.decode()

def test_timeline_edit_scoped_to_application(client, owner):
    a, b = make_app(company="A"), make_app(company="B")
    sc = b.status_changes.get()
    assert client.post(f"/applications/{a.pk}/timeline/{sc.pk}/", {"changed_at": "2026-10-01T10:00"}).status_code == 404
```

- [ ] **Step 2: Run to verify failure** → FAIL
- [ ] **Step 3: Implement the forms, views and templates.** Use M3 card styling, an outlined-field look for inputs (Bootstrap `form-floating`), and a status chip colour per status group.
- [ ] **Step 4: Run tests** → all pass
- [ ] **Step 5: Commit** — `git commit -m "Add application list, quick add, detail and timeline editing"`

---

### Task 11: Interviews, reminders, offer and contact links on the detail page

**Files:**
- Create: `applications/views/records.py`, `applications/views/reminders.py`, templates `partials/interviews.html`, `partials/reminders.html`, `partials/offer.html`, `partials/contacts.html`, `reminder_list.html`, `interview_form.html`, `offer_form.html`
- Modify: `applications/forms.py`, `applications/urls.py`, `application_detail.html`
- Test: `applications/tests/test_records.py`

**Interfaces:**
- Produces:
  - Forms: `InterviewForm`, `ReminderForm(title, due_at, application hidden optional)`, `OfferForm`.
  - Interview URLs:
    - `interview_create` → `/applications/<pk>/interviews/new/`
    - `interview_edit` → `/interviews/<pk>/edit/`
    - `interview_delete` → POST `/interviews/<pk>/delete/`
  - Reminder URLs:
    - `reminder_create` → POST `/reminders/new/`. Returns JSON `{"ok": true, "id"}` when the request has `Accept: application/json` (used by the board), otherwise redirects back to `next` or the detail page.
    - `reminder_list` → `/reminders/`, grouped Overdue / Upcoming / Done.
    - `reminder_toggle` → POST `/reminders/<pk>/toggle/`.
  - `offer_edit` → `/applications/<pk>/offer/`, which creates or updates the one-to-one offer.
  - Contact URLs:
    - `contact_link` → POST `/applications/<pk>/contacts/link/` with `contact_id`.
    - `contact_unlink` → POST `/applications/<pk>/contacts/<contact_pk>/unlink/`.
    - The link form also offers "new contact" fields (name, role), so a contact can be created and linked in one step.

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from applications.models import Reminder, Offer, Contact
from applications.tests.factories import make_app
pytestmark = pytest.mark.django_db

def test_add_interview(client, owner):
    app = make_app()
    client.post(f"/applications/{app.pk}/interviews/new/", {"round_name": "Tech 1", "scheduled_at": "2026-11-25T15:00", "mode": "video", "outcome": "pending"})
    assert app.interviews.get().round_name == "Tech 1"

def test_reminder_create_json_for_board(client, owner):
    app = make_app()
    r = client.post("/reminders/new/", {"application": app.pk, "title": "Follow up · Acme", "due_at": "2026-11-30T12:00"}, HTTP_ACCEPT="application/json")
    assert r.json()["ok"] and Reminder.objects.get().application == app

def test_reminder_toggle(client, owner):
    rem = Reminder.objects.create(title="x", due_at="2026-11-30T12:00+05:30")
    client.post(f"/reminders/{rem.pk}/toggle/"); rem.refresh_from_db()
    assert rem.done

def test_offer_create_then_update(client, owner):
    app = make_app()
    client.post(f"/applications/{app.pk}/offer/", {"fixed_ctc": "24", "variable": "3"})
    client.post(f"/applications/{app.pk}/offer/", {"fixed_ctc": "26", "variable": "3"})
    assert Offer.objects.get().total_ctc == 29

def test_link_new_contact(client, owner):
    app = make_app()
    client.post(f"/applications/{app.pk}/contacts/link/", {"new_name": "Priya", "new_role": "recruiter"})
    assert list(app.contacts.values_list("name", flat=True)) == ["Priya"]
```

- [ ] **Step 2: Run to verify failure** → FAIL
- [ ] **Step 3: Implement the forms, views and partials, and wire them into the detail page**
- [ ] **Step 4: Run tests** → all pass
- [ ] **Step 5: Commit** — `git commit -m "Add interviews, reminders, offers and contact links"`

---

### Task 12: Contacts pages, offer comparison and My hunt settings

**Files:**
- Create: `applications/views/contacts.py`, `applications/views/offers.py`, `applications/views/hunt.py`, templates `contact_list.html`, `contact_detail.html`, `contact_form.html`, `offer_compare.html`, `hunt_settings.html`
- Modify: `applications/forms.py`, `applications/urls.py`
- Test: `applications/tests/test_pages.py`

**Interfaces:**
- Produces:
  - Contact URLs: `contact_list` → `/contacts/` (search `q`), `contact_create` → `/contacts/new/`, `contact_detail` → `/contacts/<pk>/` (lists linked applications), `contact_edit` → `/contacts/<pk>/edit/`.
  - `offer_compare` → `/offers/`, a table with one column per offer and rows: company/role, fixed, variable, joining bonus, **total**, ESOPs/other, buyout, joining date, location, decision deadline (red when ≤ 3 days away), benefits. The highest total is highlighted.
  - `hunt_settings` → `/settings/` with `HuntSettingsForm` covering all HuntSettings fields. Validation: `notice_period_days` must be between 0 and 365. On save, redirect to the dashboard.
  - The same page has a **Resumes** section listing `Resume` rows, with an upload form posting to `resume_upload` → POST `/settings/resumes/` (`ResumeForm(label, file)`, `.pdf`/`.doc`/`.docx` only), redirecting back to `/settings/`. These resumes populate the `resume` dropdown on `ApplicationForm`.

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from decimal import Decimal
from datetime import date
from applications.models import HuntSettings, Offer, Contact
from applications.tests.factories import make_app
pytestmark = pytest.mark.django_db

def test_hunt_settings_save(client, owner):
    r = client.post("/settings/", {"hunt_start_date": "2026-10-04", "resignation_date": "2026-10-17", "notice_period_days": 90})
    assert r.status_code == 302 and HuntSettings.load().resignation_date == date(2026, 10, 17)

def test_hunt_settings_rejects_bad_notice(client, owner):
    assert client.post("/settings/", {"notice_period_days": 400}).status_code == 200  # re-rendered with error

def test_offer_compare_highlights_best_total(client, owner):
    Offer.objects.create(application=make_app(company="A"), fixed_ctc=Decimal("24"))
    Offer.objects.create(application=make_app(company="B"), fixed_ctc=Decimal("28"))
    assert client.get("/offers/").context["best_offer_id"] == Offer.objects.get(application__company__name="B").pk

def test_resume_upload_rejects_other_types(client, owner):
    from django.core.files.uploadedfile import SimpleUploadedFile
    from applications.models import Resume
    client.post("/settings/resumes/", {"label": "v1", "file": SimpleUploadedFile("cv.pdf", b"PDF")})
    client.post("/settings/resumes/", {"label": "bad", "file": SimpleUploadedFile("x.exe", b"MZ")})
    assert list(Resume.objects.values_list("label", flat=True)) == ["v1"]

def test_contact_detail_lists_applications(client, owner):
    c = Contact.objects.create(name="Priya", role="recruiter"); app = make_app(); app.contacts.add(c)
    assert "Acme" in client.get(f"/contacts/{c.pk}/").content.decode()
```

- [ ] **Step 2: Run to verify failure** → FAIL
- [ ] **Step 3: Implement the views and templates**
- [ ] **Step 4: Run tests** → all pass
- [ ] **Step 5: Commit** — `git commit -m "Add contacts pages, offer comparison and hunt settings"`

---

### Task 13: Backup download and restore command

**Files:**
- Create: `applications/services/backup.py`, `applications/views/backup.py`, `applications/management/__init__.py`, `applications/management/commands/__init__.py`, `applications/management/commands/restore_backup.py`
- Modify: `applications/urls.py`, `hunt_settings.html` (adds a "Download backup" button)
- Test: `applications/tests/test_backup.py`

**Interfaces:**
- Produces:
  - `build_backup_zip() -> bytes`, a zip with `data.json` (output of `dumpdata applications --natural-foreign --indent 2`) and every file under `MEDIA_ROOT` stored as `media/<relative path>`.
  - `class RestoreRefused(Exception)`.
  - `restore_backup(zip_path: Path) -> dict(objects: int, files: int)`. It raises `RestoreRefused` when any `applications` model has rows or `MEDIA_ROOT` contains files, and when a zip member name is absolute, contains `..`, or does not start with `data.json` / `media/`. Validation happens before any write. Loading runs inside `transaction.atomic()` via `loaddata` from a temp file.
  - `backup_download` → GET `/backup/download/`, returning `application/zip` with `Content-Disposition: attachment; filename="jobs-tracker-backup-<YYYYMMDD>.zip"`.
  - Command: `python manage.py restore_backup <zip>`. On `RestoreRefused` it prints the reason and exits with code 1.

- [ ] **Step 1: Write the failing tests**

```python
import io, zipfile, pytest
from django.core.files.base import ContentFile
from applications.models import Application, Resume
from applications.services.backup import build_backup_zip, restore_backup, RestoreRefused
from applications.tests.factories import make_app
pytestmark = pytest.mark.django_db(transaction=True)

@pytest.fixture(autouse=True)
def media(settings, tmp_path): settings.MEDIA_ROOT = tmp_path / "media"

def test_round_trip_includes_resume_files(tmp_path):
    make_app(); Resume.objects.create(label="v1", file=ContentFile(b"PDF", name="cv.pdf"))
    z = tmp_path / "b.zip"; z.write_bytes(build_backup_zip())
    for model in (Application, Resume): model.objects.all().delete()
    from applications.models import Company, StatusChange; StatusChange.objects.all().delete(); Company.objects.all().delete()
    import shutil; shutil.rmtree(tmp_path / "media")
    result = restore_backup(z)
    assert Application.objects.count() == 1 and result["files"] == 1
    assert Resume.objects.get().file.read() == b"PDF"

def test_restore_refuses_non_empty_database(tmp_path):
    make_app(); z = tmp_path / "b.zip"; z.write_bytes(build_backup_zip())
    with pytest.raises(RestoreRefused):
        restore_backup(z)
    assert Application.objects.count() == 1

def test_restore_rejects_path_traversal(tmp_path):
    z = tmp_path / "evil.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", "[]"); f.writestr("media/../../evil.txt", "x")
    with pytest.raises(RestoreRefused):
        restore_backup(z)
    assert not (tmp_path / "evil.txt").exists()

def test_download_endpoint(client, owner):
    r = client.get("/backup/download/")
    assert r["Content-Type"] == "application/zip" and zipfile.ZipFile(io.BytesIO(r.content)).namelist()[0] == "data.json"
```

- [ ] **Step 2: Run to verify failure** → FAIL
- [ ] **Step 3: Implement the service, view and command**
- [ ] **Step 4: Run tests** → all pass
- [ ] **Step 5: Commit** — `git commit -m "Add backup download and restore command"`

---

### Task 14: Setup docs and final verification

**Files:**
- Create: `README.md`, `documentation/google-oauth-setup.md`
- Modify: `documentation/application-overview.md` (already written from the approved design)
- Test: full suite + manual smoke test

- [ ] **Step 1: Bring `documentation/application-overview.md` in line with the build.** Walk through every feature section against the running app. Fix any text that no longer matches (labels, defaults, formulas), remove the "Version 1 (planned)" banner, and replace it with "Version 1". Add any user-visible behaviour the build added that is missing from the document. Keep the owner's requested structure: About, Features, How the numbers are calculated, What it does not do, Technology, Getting started, and Documentation in this folder.
- [ ] **Step 2: Write `documentation/google-oauth-setup.md`:**
  1. Create a Google Cloud project.
  2. Set up the OAuth consent screen as External, in Testing mode, and add your Gmail as a test user.
  3. Create credentials of type OAuth client ID → Web application, with authorised redirect URI `http://127.0.0.1:8000/accounts/google/login/callback/`.
  4. Copy the client ID and secret into `.env`.
  5. Set `JOBTRACKER_ALLOWED_EMAILS`.

  Note that Testing mode is enough for a single user.
- [ ] **Step 3: Write `README.md`:** a short page that links to `documentation/application-overview.md` for features. It covers what the app is, first-run steps (create the venv, `pip install -r requirements.txt`, copy `.env.example` → `.env`, follow the OAuth doc, `python manage.py migrate`, `python manage.py runserver`, then open `http://127.0.0.1:8000/`, using 127.0.0.1 rather than localhost and never binding 0.0.0.0), how to move the data folder, backup and restore, and how to create an admin fallback user (`manage.py createsuperuser`).
- [ ] **Step 4: Run the full suite**

Run: `.venv\Scripts\python -m pytest -q`
Expected: all tests pass, 0 failures.

Run: `.venv\Scripts\python manage.py check --deploy --fail-level ERROR`
Expected: no errors. Warnings about HTTPS/DEBUG are acceptable for a localhost app.

- [ ] **Step 5: Manual smoke test** (needs the owner's Google credentials in `.env`). Sign in with Google, then:
  1. Quick-add three applications, one backdated.
  2. Drag one to Screening.
  3. Add an interview and an offer.
  4. Set the hunt settings.
  5. Check that the dashboard numbers match the data.
  6. Download a backup.
  7. Sign in with a different Google account and confirm it reaches the denied page.
- [ ] **Step 6: Commit** — `git commit -m "Add setup documentation and finalise application overview"`
