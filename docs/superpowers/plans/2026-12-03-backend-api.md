# Jobs Tracker v2 — Plan 1: Backend API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the v1 server-rendered Django app into a multi-user JSON API in `backend/`, ready for the React frontend (Plan 2).

**Architecture:** The v1 project moves under `backend/`. Templates, forms and page views are removed; the models and services are kept, gain an `owner`, and are exposed through DRF generic views following the owner's reference project (`portal-service`, `ereporting` CRUD). Sign-in is django-allauth in headless mode (session cookie), invite-only.

**Tech Stack:** Python 3.11, Django 5.2, Django REST Framework, drf-spectacular, django-allauth (headless, Google + email), python-decouple, SQLite, pytest + pytest-django.

**Spec:** `docs/superpowers/specs/2026-12-03-jobs-tracker-v2-design.md` (read the **API** and **Multi-user data model** sections first). v1 rules live in `documentation/application-overview.md`.

**Plan 2** (React frontend, serving the built app from Django, Playwright) is written after this plan is done.

## Global Constraints

- **Simple code (owner):** plain, explicit code the owner can read and change alone. No metaprogramming, no clever generic layers beyond the ones named here. A short, obvious repeat beats a clever abstraction.
- Routes: explicit `path()` under `api/v1/`, kebab-case, **no trailing slash**: `<resource>/list` (POST), `<resource>` (POST create), `<resource>/<int:pk>` (GET, PUT, DELETE). Names: `<resource>_filter`, `<resource>_create`, `<resource>_detail`, other actions `<resource>_<action>`.
- Views: `GenericAPIView`, `CreateAPIView`, `RetrieveUpdateDestroyAPIView`, `APIView` only for non-model endpoints. Never ViewSets, routers or `@api_view`.
- Every list subclasses `jobtracker.generic_filter.GenericFilterApi`.
- Per resource: `XFilterSerializer`, `XReadSerializer`, `XCreateUpdateSerializer`, with explicit `fields` (never `"__all__"`).
- Bodies: action `{"message"}`; create/update `{"message", "data"}`; list `{"count", "results"}`; error `{"message", "error"}` with 400 (401/403/404 keep their codes).
- Every handler has `@extend_schema(request=..., responses=...)`.
- Messages live in `jobtracker/constants.py`; settings come from `decouple.config()`; logging only through `logging.getLogger("JobTracker")`; timestamps timezone-aware.
- Business rules live in `applications/services/`; views validate, call, respond.
- Every query of user data goes through `owned_by(queryset, user)`; another user's id answers **404**. Staff get **no** access to other users' job data.
- Keep v1 text choices (`applied`, `linkedin`, …), hard delete, normal Django migrations.
- App time zone stays `Asia/Kolkata`. Follow-up and quiet thresholds stay 10 days; default notice 90 days, minimum 1.
- Commit messages: plain text, **no ticket number** (this work has no ADO ticket), no other 4+ digit numbers; end with the `Co-Authored-By` line from the session. Commit only once the owner has said commits are OK.

## Review Focus

1. **Linking someone else's record** in a write (`company_id`, `resume_id`, `contact_ids`, `application_id` on reminder/interview/offer) must be refused with a field error, never saved — tests in Tasks 4 and 5.
2. **Invite email typed differently** (`" Friend@Example.com "` vs `friend@example.com`) must still match — test in Task 7.
3. **A deactivated user with an open session** must get 403 on the next API call — test in Task 7.
4. **Page past the end / huge `page_size`** on any list must answer 400 with a message / be capped at 200 — test in Task 2.
5. **Rows with no owner** (old v1 data before `assign_owner`) must be invisible to every user, including staff — test in Task 3.

## File Structure (end state of this plan)

```
backend/
  manage.py  pytest.ini  requirements.txt  gunicorn.conf.py  .env.example
  jobtracker/
    settings.py  test_settings.py  urls.py  wsgi.py  asgi.py  paths.py
    base_model.py       BaseModel (created_on, created_by, modified_on, modified_by)
    constants.py        user-facing messages, PAGE_SIZE limits
    errors.py           report_error()
    exception_handler.py custom_exception_handler()
    generic_filter.py   GenericFilterApi
    scoping.py          owned_by()
    views.py            CsrfApi, MeApi (non-model endpoints)
  applications/
    models.py  status.py  constants.py  admin.py  apps.py  urls.py
    serializers/  application.py company.py contact.py reminder.py interview.py offer.py resume.py hunt.py
    views/        application.py company.py contact.py reminder.py interview.py offer.py resume.py hunt.py dashboard.py search.py
    services/     applications.py countdown.py metrics.py dashboard.py export.py
    management/commands/  assign_owner.py  backup_site.py
    migrations/   0001_initial.py  0002_multi_user.py
    tests/        (service tests kept + api tests per resource)
  accounts/
    models.py (Invite)  adapters.py  services.py  serializers.py  views.py  urls.py  permissions.py  admin.py  apps.py
    tests/
documentation/  deployment.md (new), application-overview.md, google-oauth-setup.md (updated)
```

Removed: `applications/templates/`, `applications/static/`, `applications/forms.py`, `applications/context_processors.py`, `applications/auth.py`, all v1 page views, `services/backup.py`, `restore_backup` command, and the page tests (`test_pages`, `test_layout`, `test_application_views`, `test_records`, `test_board`, `test_dashboard`, `test_settings`, `test_auth`, `test_backup`).

---

### Task 1: Move to `backend/`, strip the server-rendered UI, new settings

**Files:**
- Move (git mv): `applications/`, `jobtracker/`, `manage.py`, `pytest.ini`, `requirements.txt`, `.env.example` → `backend/`
- Delete: the files listed under "Removed" above
- Modify: `backend/jobtracker/settings.py`, `backend/jobtracker/urls.py`, `backend/applications/urls.py` (empty `urlpatterns = []` for now), `backend/requirements.txt`, `backend/pytest.ini`, `.gitignore`
- Create: `backend/jobtracker/test_settings.py`

**Interfaces:**
- Produces: `cd backend && pytest` works; settings read with `decouple.config`; `DATA_DIR` default is the **repo-root** `data/` folder (`BASE_DIR.parent / "data"`) so the owner's existing database and resumes are found without moving them. `.env` stays at the repo root (decouple searches upward from `backend/`).

- [ ] **Step 1:** `git mv` the files; delete the removed files; remove `applications.context_processors.nav`, `TEMPLATES` `DIRS`, `LoginRequiredMiddleware`, `LOGIN_URL`/redirect settings, `SOCIALACCOUNT_ONLY`, and the old allow-list adapter setting from settings.
- [ ] **Step 2:** `requirements.txt`: add `djangorestframework>=3.15,<3.17`, `drf-spectacular>=0.28,<0.29`, `python-decouple>=3.8`, `gunicorn>=23` ; replace `python-dotenv`. Install into `.venv` (repo root).
- [ ] **Step 3:** settings via `config()`: `SECRET_KEY = config("DJANGO_SECRET_KEY")` (existing env name, no default), `DEBUG = config("DEBUG", default=False, cast=bool)`, `ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="127.0.0.1,localhost", cast=Csv())`, `JOBTRACKER_DATA_DIR`, Google ids. `resolve_data_dir` keeps its signature; settings call it with `BASE_DIR.parent`. SQLite `"OPTIONS": {"init_command": "PRAGMA journal_mode=WAL;"}`. HTTPS flags from config, default off for local dev: `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` (int, default 0); `CSRF_TRUSTED_ORIGINS = config(..., default="http://127.0.0.1:5173", cast=Csv())`. Keep `SESSION_COOKIE_AGE` (30 days).
- [ ] **Step 4:** `test_settings.py` (reference project pattern): `os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")`, import live settings, then `DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}`, `MEDIA_ROOT` = a temp folder, `EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"`. `pytest.ini`: `DJANGO_SETTINGS_MODULE = jobtracker.test_settings`.
- [ ] **Step 5:** Run: `cd backend && ../.venv/Scripts/python -m pytest -q`. Expected: the kept service/model tests (`test_models`, `test_application_services`, `test_countdown`, `test_metrics`) PASS; nothing imports a deleted module.
- [ ] **Step 6:** `.env.example`: add `DEBUG=True`, `ALLOWED_HOSTS=`, `JOBTRACKER_ADMIN_EMAILS=`, `EMAIL_HOST=`, `EMAIL_PORT=`, `EMAIL_HOST_USER=`, `EMAIL_HOST_PASSWORD=`, `DEFAULT_FROM_EMAIL=`, `FRONTEND_URL=http://127.0.0.1:5173` (names only, empty secrets). Tell the owner to add `DEBUG=True` to their own `.env` (never edit `.env` yourself).
- [ ] **Step 7: Commit** — `Move backend into backend/ and remove server-rendered pages`

### Task 2: Shared API helpers (reference-project style)

**Files:**
- Create: `backend/jobtracker/{base_model,constants,errors,exception_handler,generic_filter,scoping,views}.py`
- Modify: `settings.py` (`rest_framework`, `drf_spectacular` in apps; `REST_FRAMEWORK`), `jobtracker/urls.py`
- Test: `backend/jobtracker/tests/test_helpers.py`, `backend/jobtracker/tests/test_generic_filter.py`

**Interfaces:**
- Produces:
  - `BaseModel(models.Model)`, abstract: `created_on = DateTimeField(auto_now_add=True)`, `created_by = PositiveIntegerField(null=True, blank=True)`, `modified_on = DateTimeField(auto_now=True)`, `modified_by = PositiveIntegerField(null=True, blank=True)`.
  - `report_error(exc) -> str` — logs with traceback under an 8-char reference, returns `f"{DEFAULT_EXCEPTION_MESSAGE}. Reference {ref}"`.
  - `custom_exception_handler(exc, context)` — unhandled → 400 `{"message": DEFAULT_EXCEPTION_MESSAGE, "error": report_error(exc)}`; 400 validation → `{"message": "<field>: <first error>", "error": <original data>}`; other codes keep status, `detail` becomes `message`. Keep it short: one helper `first_error_message(data) -> str` that walks dicts/lists for the first string.
  - `owned_by(queryset, user) -> QuerySet` — `queryset.filter(owner=user)`.
  - `GenericFilterApi(GenericAPIView)` with `post(request)`; subclass sets `serializer_class` (filter), `read_serializer_class`, `model`, and overrides `get_queryset()` (must call `owned_by`). Hooks: `get_filter_query(data) -> dict` (default: CharField → `__icontains`, ListField → `__in`, else exact; skips `page`, `page_size`, `order_by`, `order_type`, empty values), `apply_extra_filters(queryset, data) -> QuerySet`, `apply_ordering(queryset, order_by, order_type) -> QuerySet` (only model field names; `order_type == "desc"` → `-`). Page size default `DEFAULT_PAGE_SIZE = 50`, capped at `MAX_PAGE_SIZE = 200`. Page < 1 → 400 `INVALID_PAGE_MESSAGE`; page past last → 400 `PAGE_NOT_FOUND_MESSAGE`. No Excel export.
  - `CsrfApi` `GET api/v1/csrf` (`AllowAny` with a comment: sets the CSRF cookie before sign-in; returns `{"message": "ok"}`, decorated `ensure_csrf_cookie`).
  - `MeApi` `GET api/v1/me` → `{"id", "email", "name", "is_staff", "overdue_reminders"}` (`overdue_reminders` filled in Task 5; return `0` until then).
  - `REST_FRAMEWORK`: `SessionAuthentication`; default permission `IsAuthenticated`; `EXCEPTION_HANDLER`; `DEFAULT_SCHEMA_CLASS = "drf_spectacular.openapi.AutoSchema"`. Swagger at `api/schema` + `api/docs` only when `DEBUG`.
  - `jobtracker/urls.py`: `path("api/v1/", include("applications.urls"))`, `path("api/v1/", include("accounts.urls"))` (accounts added in Task 7), `path("_allauth/", include("allauth.headless.urls"))` and `path("accounts/", include("allauth.urls"))` (Task 7), `path("admin/", admin.site.urls)`.

- [ ] **Step 1: Write failing tests** — `test_unhandled_error_answers_400_with_reference` (handler on `RuntimeError("db secret")` → status 400, `"db secret" not in str(body)`, `"Reference" in body["error"]`); `test_validation_error_message_names_the_field` (`ValidationError({"role_title": ["This field is required."]})` → `body["message"] == "role_title: This field is required."`); `test_404_keeps_status_and_message`; `test_me_requires_sign_in` (401/403 when anonymous); `test_csrf_sets_cookie`. Generic filter is tested through a tiny test-only subclass over `Company` in `test_generic_filter.py`, after Task 3 adds `owner` — mark that file for Task 3 Step 1 instead: `test_page_past_end_is_400`, `test_page_size_is_capped_at_200`, `test_unknown_order_by_is_ignored`, `test_char_filter_is_case_insensitive_contains`.
- [ ] **Step 2:** Run `pytest jobtracker/tests/test_helpers.py -q` → FAIL (modules missing).
- [ ] **Step 3:** Implement the modules above.
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** — `Add shared API helpers: errors, exception handler, list base, scoping`

### Task 3: Multi-user models and owner-aware services

**Files:**
- Modify: `backend/applications/models.py`, `services/applications.py`, `services/metrics.py`, `services/countdown.py` (unchanged logic), `admin.py`
- Create: `migrations/0002_multi_user.py` (generated), `management/commands/assign_owner.py`, `services/dashboard.py` (moved from the old dashboard view)
- Test: `tests/test_models.py`, `tests/test_application_services.py`, `tests/test_metrics.py`, `tests/test_assign_owner.py`, `tests/test_dashboard_service.py`, `jobtracker/tests/test_generic_filter.py`; `tests/factories.py` gains `make_user(email="a@example.com")` and `make_app(..., owner=...)`

**Interfaces:**
- Produces:
  - All models inherit `BaseModel`. Renames (RenameField migration): `Application.created_at → created_on`, `Application.updated_at → modified_on`, `Reminder.created_at → created_on`. Update every use (`last_activity`, list ordering `-modified_on`).
  - `owner = ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=CASCADE, related_name="+")` on `HuntSettings`, `Company`, `Application`, `Contact`, `Reminder`, `Resume`. Nullable only so old v1 rows survive until `assign_owner`.
  - `Company.name` loses `unique=True`; `Meta.unique_together = [("owner", "name")]`. `Company.find_or_create(owner, name) -> Company` (case-insensitive match within owner).
  - `HuntSettings.load(user) -> HuntSettings` (`get_or_create(owner=user)`); notice period validator `MinValueValidator(1)`.
  - `Resume.file` `upload_to=resume_upload_path` → `f"resumes/{instance.owner_id}/{filename}"`.
  - Services take the owner explicitly: `create_application(*, owner, company, role_title, now=None, **fields)`, `quiet_applications_with_activity(owner, *, now)`, `quiet_applications(owner, *, now)`, `metrics.kpis(owner, *, now)`. `change_status`, `follow_up_suggestion`, `last_activity`, `compute_countdown` and the pure metric helpers keep their signatures.
  - `services/dashboard.py`: `build_dashboard(user, *, today, now) -> dict` — the old `build_dashboard_context` made JSON-ready: `{"greeting", "today_label", "follow_ups_due", "countdown": {...HuntCountdown fields, dates as ISO strings}, "kpis", "funnel": [{"status","label","count","avg_days"}], "charts": {"weekly","callback","breakdown"}, "today": [{"kind","title","when_label","application_id"|null}]}`. Same rules as v1; `url` replaced by `application_id`.
  - `python manage.py assign_owner <email>`: create the user if missing (`username=email`), set `owner` on every row where `owner is null` (all six models), move each such resume file from `resumes/<name>` to `resumes/<user id>/<name>` and update `file.name`, all in `transaction.atomic()`; print counts.

- [ ] **Step 1: Write failing tests** — `test_company_names_are_unique_per_owner_not_globally`; `test_find_or_create_matches_case_insensitively_within_owner`; `test_hunt_settings_load_is_per_user`; `test_quiet_applications_only_lists_the_owners`; `test_kpis_count_only_the_owners_applications`; `test_build_dashboard_returns_application_ids_not_urls`; `test_assign_owner_claims_only_unowned_rows_and_moves_resumes` (one unowned + one owned-by-B row → only the unowned one changes; file now under `resumes/<id>/`); `test_rows_without_owner_are_invisible_to_every_user` (`owned_by(Application.objects.all(), staff_user).count() == 0`); the four generic-filter tests from Task 2. Update existing service tests to pass `owner`.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Change models, `makemigrations applications --name multi_user`, update services, write `assign_owner`, move dashboard builder into `services/dashboard.py`.
- [ ] **Step 4:** Run `pytest -q` → all PASS. Also run `python manage.py migrate` against a **copy** of the owner's `data/jobtracker.sqlite3` (set `JOBTRACKER_DATA_DIR` to a scratch copy) → migrates without error.
- [ ] **Step 5: Commit** — `Give every record an owner and scope services per user`

### Task 4: Application, company, status and board API

**Files:**
- Create: `applications/serializers/{application,company}.py`, `applications/views/{application,company}.py` (views use the default `IsAuthenticated`; no extra permission classes)
- Modify: `jobtracker/constants.py` (messages appended)
- Modify: `applications/urls.py`
- Test: `tests/test_api_applications.py`, `tests/test_api_companies.py`; `tests/conftest.py` gains `api` (DRF `APIClient` signed in as user A) and `other_user` fixtures

**Interfaces:**
- Produces (all under `api/v1/`):
  - `application/list` POST — filter body: `search` (matches company name, role, notes), `status` (list), `source` (list), `priority` (list), `page`, `page_size`, `order_by` (`company`, `date_applied`, `status`, `modified_on`), `order_type`. Rows: `ApplicationReadSerializer` = `id, company {id,name}, role_title, job_url, source, date_applied, status, status_label, location, work_mode, salary_range, resume {id,label}|null, priority, notes, contact_ids, created_on, modified_on`.
  - `application` POST — `ApplicationCreateUpdateSerializer` fields: `company_name` (required, write-only; `find_or_create(owner, name)`), `role_title` (required), `job_url, source, date_applied, status, location, work_mode, salary_range, resume_id, priority, notes, contact_ids`. Rules: `date_applied` in the future → error `"Date applied cannot be in the future."`; `resume_id`/`contact_ids` must be the user's own → field error. Create calls `create_application(owner=..., ...)`. Response `{"message", "data": <read>, "offer_follow_up": bool}` — true when status is `applied` and `date_applied` is today (v1 rule).
  - `application/<pk>` GET (read + `timeline: [{id, from_status, to_status, changed_at}]`, `interviews`, `reminders`, `contacts`, `offer|null` — nested read serializers from Task 5; add them when Task 5 lands), PUT (same write serializer; status is **not** changed here — use the status action), DELETE → `{"message"}`.
  - `application/<pk>/status` POST `{"status"}` → `change_status`; response `{"message", "data": <read>, "follow_up": {"title","due_at"}|null}` (follow_up only when moved to `applied`). Same status → `{"message": STATUS_UNCHANGED}`.
  - `status-change/<pk>` PUT `{"changed_at"}` — only for a status change of the user's own application.
  - `board` GET `?source=&priority=&show_closed=1` → `{"columns": [{"status","label","applications":[{id, company_name, role_title, source, priority, days_in_stage}]}]}` (v1 board rules, closed columns only with `show_closed=1`).
  - `company/list` POST (filter `search`), `company` POST, `company/<pk>` GET/PUT/DELETE (delete refused with 400 `COMPANY_IN_USE` when applications reference it).

- [ ] **Step 1: Write failing tests** — `test_quick_add_needs_only_company_and_role` (body `{"company_name":"ACME Test Ltd","role_title":"SDE"}` → 201, status `applied`, `date_applied` today, `offer_follow_up` true); `test_future_date_applied_is_refused`; `test_backfilled_application_dates_its_first_status_change_to_date_applied`; `test_list_search_filters_and_sorts`; `test_status_change_records_timeline_and_offers_follow_up_on_applied`; `test_board_hides_closed_columns_unless_asked`; **isolation:** `test_other_users_application_is_404_for_get_put_delete_status`, `test_list_never_contains_other_users_rows`, `test_linking_another_users_resume_or_contact_is_refused` (Review Focus 1), `test_correcting_another_users_timeline_is_404`; `test_company_in_use_cannot_be_deleted`.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement serializers, views, urls.
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** — `Add application, company, status and board API`

### Task 5: Contacts, reminders, interviews, offers API

**Files:**
- Create: `applications/serializers/{contact,reminder,interview,offer}.py`, `applications/views/{contact,reminder,interview,offer}.py`
- Modify: `applications/urls.py`, `applications/views/application.py` (detail nests these), `jobtracker/views.py` (`MeApi.overdue_reminders`)
- Test: `tests/test_api_contacts.py`, `tests/test_api_reminders.py`, `tests/test_api_interviews_offers.py`

**Interfaces:**
- Produces:
  - `contact/list|contact|contact/<pk>` — fields `id, name, role, company {id,name}|null, company_name (write), email, phone, linkedin_url, notes`; detail adds `applications: [{id, company_name, role_title, status}]`. `application/<pk>/contact/<contact_pk>` POST links, DELETE unlinks (both must be the user's).
  - `reminder/list` — filter `state` (`overdue` | `upcoming` | `done`), `application_id`; `reminder|reminder/<pk>` — fields `id, application {id, company_name, role_title}|null, application_id (write), title, due_at, done`. Toggling done is a normal PUT.
  - `interview|interview/<pk>` (create needs `application_id`) — v1 fields; `self_rating` 1–5.
  - `offer|offer/<pk>` (create needs `application_id`, one per application → 400 `OFFER_EXISTS`) — v1 fields + read-only `total_ctc`.
  - `offer/compare` GET → `{"results": [{...offer, company_name, role_title, total_ctc, is_best, deadline_state: "soon"|"past"|"ok"|null}]}` (v1 rules: best = highest total; soon = within 3 days).
  - `MeApi.overdue_reminders` = the user's undone reminders with `due_at < now`.

- [ ] **Step 1: Write failing tests** — `test_reminder_state_filter_groups_overdue_upcoming_done`; `test_standalone_reminder_needs_no_application`; `test_offer_compare_marks_best_and_soon_deadline`; `test_second_offer_for_same_application_is_refused`; `test_self_rating_outside_1_to_5_is_refused`; `test_me_counts_only_my_overdue_reminders`; **isolation:** `test_reminder_interview_offer_on_another_users_application_is_refused` (Review Focus 1), `test_other_users_contact_reminder_interview_offer_are_404`, `test_linking_another_users_contact_is_404`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** — `Add contacts, reminders, interviews and offers API`

### Task 6: Hunt settings, resumes, dashboard, search

**Files:**
- Create: `applications/serializers/{hunt,resume}.py`, `applications/views/{hunt,resume,dashboard,search}.py`
- Modify: `applications/urls.py`
- Test: `tests/test_api_hunt_resume.py`, `tests/test_api_dashboard_search.py`

**Interfaces:**
- Produces:
  - `hunt-settings` GET/PUT — `hunt_start_date, resignation_date, notice_period_days (>=1), last_working_day_override`.
  - `resume/list` (POST), `resume` POST multipart `label`, `file` (`.pdf/.doc/.docx` only → else `"Resume must be a .pdf, .doc or .docx file."`), `resume/<pk>` GET/PUT(label)/DELETE (deletes the file too), `resume/<pk>/download` GET → `FileResponse(as_attachment=True)`.
  - `dashboard` GET → `build_dashboard(request.user, today=localdate(), now=now())`.
  - `search` POST `{"q"}` (min 2 chars, else `{"results": []}`) → `{"results": [{"type": "application"|"contact", "id", "title", "subtitle"}]}`, max 10 each, over company name, role, notes, contact name.

- [ ] **Step 1: Write failing tests** — `test_notice_period_below_1_is_refused`; `test_resume_with_exe_extension_is_refused`; `test_resume_is_stored_under_the_owners_folder`; `test_resume_download_is_an_attachment`; `test_other_users_resume_download_is_404`; `test_dashboard_shape_has_countdown_kpis_charts_today`; `test_search_finds_my_application_by_role_and_never_other_users`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** — `Add hunt settings, resumes, dashboard and search API`

### Task 7: Accounts: headless sign-in, invites, admin, export, delete

**Files:**
- Create: `backend/accounts/` (`apps.py, models.py, adapters.py, services.py, serializers.py, views.py, urls.py, permissions.py, admin.py, tests/`), `applications/services/export.py`
- Modify: `settings.py` (`allauth.headless`, `accounts` in apps; allauth settings below), `applications/admin.py` (register **nothing** from applications), `jobtracker/urls.py`, `documentation/google-oauth-setup.md`

**Interfaces:**
- Produces:
  - Settings: `HEADLESS_ONLY = True`; `HEADLESS_FRONTEND_URLS = {"account_confirm_email": f"{FRONTEND_URL}/verify-email/{{key}}", "account_reset_password_from_key": f"{FRONTEND_URL}/reset-password/{{key}}", "account_signup": f"{FRONTEND_URL}/sign-up", "socialaccount_login_error": f"{FRONTEND_URL}/sign-in?error=1"}`; `ACCOUNT_LOGIN_METHODS = {"email"}`; `ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]`; `ACCOUNT_EMAIL_VERIFICATION = "mandatory"`; `ACCOUNT_RATE_LIMITS` left at allauth defaults; `ACCOUNT_ADAPTER = "accounts.adapters.InviteOnlyAccountAdapter"`; `SOCIALACCOUNT_ADAPTER = "accounts.adapters.InviteOnlySocialAccountAdapter"`; `SOCIALACCOUNT_EMAIL_AUTHENTICATION = True` (Google sign-in finds the existing email account); email via `EMAIL_HOST…` config, console backend when `DEBUG`.
  - `Invite(BaseModel)`: `email = EmailField(unique=True)` stored lower-cased and stripped; `invited_by = FK(User, null, SET_NULL)`.
  - `accounts.services`: `normalise_email(email) -> str`; `admin_emails() -> set[str]` (from `JOBTRACKER_ADMIN_EMAILS`, comma-separated); `is_invited(email) -> bool` (admin email or an `Invite`); `make_staff_if_admin(user) -> None` (connected to allauth `user_signed_up`); `send_invite_notice(invite) -> None` (one plain-text mail with the sign-up link; no application data); `delete_account(user) -> None` (delete resume files then the user; CASCADE removes the rest).
  - Adapters: email sign-up refused in `clean_email` with `"Access is by invitation. Ask the owner to invite this email."` when `not is_invited`; Google: `is_open_for_signup` true only when a **verified** Google address `is_invited`.
  - `accounts/urls.py` under `api/v1/`: `invite/list` POST, `invite` POST (sends notice), `invite/<pk>` DELETE (only when no user has that email → else 400 `INVITE_USED`), `user/list` POST (staff: `id, email, is_active, date_joined, last_login` — **no job data**), `user/<pk>/active` PUT `{"is_active"}` (staff; cannot deactivate yourself), `account/export` GET (zip), `account/delete` POST `{"confirm_email"}` (must equal own email). Invite/user endpoints use `permissions.IsStaffUser`.
  - `services/export.py`: `build_user_export(user) -> bytes` — zip with `data.json` = `{"exported_on", "hunt_settings", "companies", "applications", "contacts", "reminders", "interviews", "offers", "resumes"}` using the Read serializers, plus `resumes/<file name>` for each of the user's files.

- [ ] **Step 1: Write failing tests** — `test_email_signup_refused_when_not_invited`; `test_email_signup_allowed_for_invited_email_with_different_case_and_spaces` (Review Focus 2); `test_google_signup_needs_a_verified_invited_email` (adapter called directly with a fake `sociallogin`); `test_admin_email_user_becomes_staff_on_signup`; `test_non_staff_cannot_manage_invites`; `test_used_invite_cannot_be_deleted`; `test_deactivated_user_gets_403_on_next_api_call` (Review Focus 3); `test_staff_cannot_read_other_users_applications`; `test_user_list_has_no_job_data_fields`; `test_export_contains_only_my_rows_and_files`; `test_delete_account_needs_matching_email_and_removes_data_and_files`; `test_invite_notice_email_has_signup_link_and_no_application_data` (locmem outbox).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full `pytest -q` → PASS.
- [ ] **Step 5:** Keep `path("accounts/", include("allauth.urls"))` in `jobtracker/urls.py`: with `HEADLESS_ONLY` it serves only the provider callback, so the Google redirect URI stays `http://127.0.0.1:8000/accounts/google/login/callback/`. Verify with `reverse("google_callback")`, and add the frontend dev origin note to `documentation/google-oauth-setup.md` (sign-in starts from `http://127.0.0.1:5173` in Plan 2, callback still hits Django on 8000 through the Vite proxy).
- [ ] **Step 6: Commit** — `Add invite-only accounts, admin invites, data export and account deletion`

### Task 8: Site backup, gunicorn, docs

**Files:**
- Create: `applications/management/commands/backup_site.py`, `backend/gunicorn.conf.py`, `documentation/deployment.md`
- Modify: `README.md`, `documentation/application-overview.md` (v2: multi-user, invites, API; no restore of single users), `backend/.env.example`
- Test: `tests/test_backup_site.py`

**Interfaces:**
- Produces:
  - `python manage.py backup_site <folder> [--keep 14]`: creates `<folder>/<YYYYMMDD-HHMMSS>/` with `jobtracker.sqlite3` made by `sqlite3.connect(src).backup(dest)` (consistent copy) and a copy of `MEDIA_ROOT` (`shutil.copytree`); then deletes the oldest folders beyond `--keep`. Prints the new folder path.
  - `gunicorn.conf.py` per the reference: `bind = config("GUNICORN_BIND", default="127.0.0.1:8000")`, workers/threads/timeout from `GUNICORN_*` with small defaults (2 workers, 4 threads, 60 s).
  - `deployment.md`: env var table; steps for a future host (persistent disk, HTTPS, domain, Google redirect URIs, SMTP, nightly `backup_site` via the host's scheduler, restore = stop app + copy a backup folder's files back); first-run steps (`migrate`, `assign_owner <owner email>`, then invite others).
  - README: dev start = `cd backend && python manage.py runserver` (frontend added in Plan 2); API docs at `/api/docs` when `DEBUG`.

- [ ] **Step 1: Write failing tests** — `test_backup_site_copies_database_and_media` (file-based temp DB via `override_settings`; the copy opens with `sqlite3` and has the `applications_application` table); `test_backup_site_keeps_only_the_newest_n`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full `pytest -q` → PASS.
- [ ] **Step 5:** Manual check: `python manage.py runserver`, open `http://127.0.0.1:8000/api/docs`, confirm every endpoint above is listed; `GET /api/v1/me` without signing in → 403 JSON `{"message": ...}`.
- [ ] **Step 6: Commit** — `Add site backup command, gunicorn config and v2 documentation`
