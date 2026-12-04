# Jobs Tracker v2: Django API + React Frontend: Design

- **Date:** 2026-12-03
- **Supersedes:** `2026-11-20-jobs-tracker-design.md` (v1, server-rendered
  Django). The v1 feature rules (status pipeline, countdowns, metrics, backfill,
  backup) still apply unless this document changes them.
- **Approved mockups:** `docs/superpowers/specs/mockups/2026-12-03-v2-visual-style.html`
  (direction **C**) and `docs/superpowers/specs/mockups/2026-12-03-v2-mobile-and-signin.html`
  (phone layout and sign-in option **1**).

## Intent and why

v1 is a working, single-user Django app that runs on localhost. The owner now
wants to make it a **full-fledged product**: **hosted on the internet**, **usable
on a phone**, and **usable by other people** (2–3 invited users at first). They
also want it to **look professional**. They feel v1's cards, spacing, icons, account
display and sign-in page look like a college project.

To get there, the app is split into a **Django REST API (backend)** and a
**React single-page app (frontend)**. The owner chose this split themselves.

## Goals

- Everything v1 does (see `documentation/application-overview.md`) keeps
  working, with the same rules for statuses, countdowns, metrics, backfilling
  and reminders.
- **Several users, fully isolated.** Each user has their own applications,
  companies, contacts, reminders, offers, resumes and hunt settings. No user can
  see or change another user's data, through the UI or the API.
- **Ready to host** at one public HTTPS address. The actual deployment is a later
  phase.
- **Works well on a phone** (responsive layout plus an installable web app).
  It also works on desktop.
- **Professional look**, following the approved direction C mockups.
- **Sign-in with Google or with email and password.** Access is invite-only.
- Backend and frontend are separate codebases in one repo and talk only
  through a documented JSON API.

## Non-goals (v2)

- Native app-store apps (iOS/Android, React Native).
- Offline editing. The installed web app needs a connection to load or save
  data.
- Push or email notifications for reminders. Reminders stay in-app.
  (Account emails such as verification and password reset are needed and
  are in scope.)
- Open public sign-up, billing, plans, teams or shared workspaces.
- Scraping job postings. Integrations with LinkedIn, Naukri, calendars or inboxes.
- Scaling past a handful of users. SQLite is deliberate.

## Anti-goals

- **One user seeing another user's data.** This is the worst possible failure.
  Every query is scoped to the signed-in user on the server, and tests prove it.
- **Data loss.** The hosted SQLite file and resumes must live on persistent
  storage, and there must be a working backup.
- **Friction when adding an application.** Quick add still needs only company
  and role, including on a phone.
- **Leaking a user's job search.** No telemetry, analytics, third-party
  scripts or CDNs. Application data goes to no outside service. The only
  outside calls are Google sign-in and the mail service, and account emails
  never contain application data.

## Constraints

- **Backend:** Django with **Django REST Framework**, Python 3.11 (owner).
- **Frontend:** **React** (owner).
- **Simple code (owner):** the owner must be able to read and change the code
  alone. Prefer plain, explicit code over clever abstractions, and add a library
  only when it clearly saves work.
- **Backend conventions (owner):** follow the owner's reference project
  `portal-service` and its `ereporting` CRUD standard (see API).
- **Database:** **SQLite** (owner). This is fine for 2–3 users. WAL mode should be on.
- **Look:** direction **C** "Pro dashboard": a dark navy sidebar, a top bar with
  global search, compact data-dense cards and tables, and line icons. It keeps v1's
  colours: primary `#3559A8`, tertiary `#705574` and the error and success tones
  (owner).
- **Sign-in page:** option **1**, split screen. A dark panel with a short product
  pitch sits on the left, and the sign-in form on the right. On a phone the
  dark panel shrinks to a short header (owner).
- **Sign-in methods:** Google **and** email + password (owner).
- **Hosting:** deferred. The owner has no domain yet and will plan deployment
  later. When it happens, it needs a host with a **persistent disk** for SQLite and
  uploaded files.

## Approaches considered

| Approach | Trade-off | Outcome |
|---|---|---|
| **A. One address, cookie sessions.** React and `/api` are served from the same domain. django-allauth "headless" mode sets an HttpOnly session cookie. | Safest: page scripts can't read the login, CSRF protection stays on, and there's no cross-site setup. The frontend and backend must be served under one domain. | **Chosen** (proposed by Claude, not objected to) |
| B. Separate domains, JWT tokens | Each part can be hosted anywhere and it suits a future native app. But it needs token refresh and storage handling, and a leaked token gives full access. | Not chosen |
| Database: PostgreSQL | Standard for hosted apps, but needs a separate service | Rejected by owner. SQLite chosen. |
| Mobile: React Native app | A true native app, but a second frontend to build and maintain | Not chosen. Responsive web plus installable web app. |
| UI direction A (clean SaaS) / B (refined Material) | See mockups | Owner chose **C** |
| Sign-in: centred card | Minimal look | Owner chose **split screen** |

If a native app is ever built, allauth headless also supports its "app"
(token) client. Approach A doesn't block that.

## Decided design

### Repository layout
```
backend/      Django project (jobtracker) + app(s); the v1 code moves here
frontend/     React app (Vite + TypeScript)
docs/         specs, plans, mockups
documentation/ user-facing docs (overview, setup, deployment)
```
The v1 server-rendered templates, static JS and vendored Bootstrap/Chart.js are
removed once the React screens replace them. The v1 models and services
(`services/applications.py`, `countdown.py`, `metrics.py`, `backup.py`,
`status.py`) are kept and reused by the API.

### Runtime architecture
- **Production:** one Django process (gunicorn) serves:
  - `/api/v1/…`: the REST API (DRF)
  - `/_allauth/…`: allauth headless auth endpoints
  - `/admin/`: Django admin (staff only)
  - everything else: the built React app (`index.html` plus hashed assets,
    served by WhiteNoise), with a fallback to `index.html` for client-side routes.
  This keeps one origin, one deploy and no CORS.
- **Development:** `python manage.py runserver` (backend, 127.0.0.1:8000) and
  `npm run dev` (Vite, 127.0.0.1:5173). Vite proxies `/api` and `/_allauth` to
  Django, so the browser still sees one origin.
- HTTPS everywhere in production. `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`,
  HSTS, `SECURE_PROXY_SSL_HEADER` as the host requires. Sessions last 30 days.

### Authentication and accounts
- **django-allauth in headless mode** (browser client, session cookie), with
  the Google provider and email + password login. The React app has its own
  sign-in, sign-up, verify-email, forgot-password and reset-password screens
  that call the allauth headless API.
- **Invite-only (Claude's call, owner can change it):** an `Invite` model holds
  allowed email addresses. Signing up with Google or email works only when the
  email is invited. Otherwise the user sees an "Access is by invitation" message,
  and no user record is created. This replaces v1's `JOBTRACKER_ALLOWED_EMAILS`.
  Google accounts must report the email as verified.
- **Admins:** emails in `JOBTRACKER_ADMIN_EMAILS` (env) are always allowed and
  become staff. Admins manage invites from an **Admin → Invites** screen in the
  React app (add, revoke, see who has joined). Django admin stays as a fallback.
- **Admins can't see other users' job data (Claude's call).** Being an admin only
  allows managing invites and accounts. Django admin registers only User and
  Invite. No job-data models are registered there, and no API endpoint gives
  admins access to other users' records. The isolation tests include an admin
  user as "user B".
- **Invite lifecycle (Claude's call):**
  - An invite is just an allowed email. It has no token and doesn't expire.
  - Adding one sends a short notice email with a link to the sign-up page. Email
    verification still happens as normal.
  - **Revoke** on an unused invite deletes it.
  - For someone who has already joined, the action is **Deactivate**. It blocks
    sign-in and ends their sessions, and their data is kept. **Reactivate**
    undoes it.
  - Data is deleted only when the user deletes their own account.
- **Email + password:** email verification is mandatory before first sign-in,
  password reset works by email link, and Django's password validators are on.
  allauth's login rate limits are on.
- **Account emails** (verify, reset, invite) are sent through SMTP configured
  in env vars. The provider is the builder's choice. In development, emails print to
  the console.
- **Account page:** change password, link or unlink Google, download my data
  (backup zip), and delete my account. Deleting needs the user to retype their
  email, and removes all their data and files.

### Multi-user data model
Every top-level record gets an `owner` FK to `User`:
**HuntSettings** (one per user, created on first access), **Company**,
**Application**, **Contact**, **Reminder**, **Resume**. Child records
(StatusChange, Interview, Offer) belong to an Application and are owned through
it. Model fields are otherwise as in v1.

- **Company names** are unique per owner, case-insensitive (v1's "Acme" =
  "acme" rule, now per user).
- **Every relation must stay within one owner.** An application's company and resume, a contact's
  company, application↔contact links and a reminder's application must all have the same owner. The API rejects
  any id that belongs to someone else with 404 (never 403, so ids don't leak).
- All querysets are filtered by `request.user` in one shared base (e.g. an
  `OwnedQuerySet`/viewset mixin), not repeated per view.
- **Resume files** are stored under `media/resumes/<user id>/…`. Downloads go
  through an authenticated API view that checks ownership. Media is never served
  as public static files.
- **Existing v1 data (Claude's call):** the owner's v1 SQLite file and `data/`
  folder stay as the starting database. A migration adds the `owner` columns,
  empty at first. Rows without an owner are invisible to everyone. Then
  `assign_owner <email>` gives every unowned row to that user (created if
  missing) and moves their resumes into `resumes/<user id>/`. Run it once,
  before anyone else joins.
- **Time zone (Claude's call):** "today", weeks, overdue and countdowns stay on
  a single app time zone, `Asia/Kolkata`, as in v1. A per-user time zone can be
  added later if someone outside India joins.

### API (follows the owner's reference project)
The owner asked for the backend to follow the structure of their work project
`portal-service`, and for CRUD to follow its `ereporting` app. The code must stay
**simple enough for the owner to read and change alone** (owner). So we take
the reference project's conventions and leave out its heavy company
infrastructure.

**Taken from the reference project:**
- **Layout:** a project package (`jobtracker`) holds the shared helpers. Each app has
  `apps.py`, `models.py`, `serializers.py`, `views.py`, `urls.py`,
  `permissions.py` and `services.py`. Business rules go in `services.py`, and views
  stay thin (validate, call, respond).
- **Views:** DRF generic views (`GenericAPIView`, `CreateAPIView`,
  `RetrieveUpdateDestroyAPIView`). No ViewSets, no routers, no `@api_view`.
- **Routes:** explicit `path()` entries under `api/v1/`, kebab-case, no trailing
  slash, each with a unique snake_case `name=`:
  - `<resource>/list`: POST, list with filters (name `<resource>_filter`)
  - `<resource>`: POST, create (`<resource>_create`)
  - `<resource>/<int:pk>`: GET, PUT, DELETE (`<resource>_detail`)
- **List screens** subclass one shared `GenericFilterApi`. The request body
  holds the filter fields plus `page`, `page_size`, `order_by` and `order_type`.
  The answer is `{"count", "results"}`. It's a cut-down copy of the reference's
  base class without the Excel export.
- **Serializers per resource:** `XFilterSerializer` (list body, every field
  optional), `XReadSerializer` (output) and `XCreateUpdateSerializer` (input).
  Fields are always listed explicitly.
- **Responses:** `{"message": ...}` for an action, `{"message": ..., "data": ...}`
  for a create or update, and `{"count", "results"}` for a list.
- **Errors:** a shared exception handler and `report_error()`. An unexpected
  error is logged with a short reference, and the client gets a generic message
  plus that reference, never the exception text. Validation errors answer
  `{"message": <first readable error>, "error": <field errors>}` with status 400. 401, 403 and 404 keep their codes.
- **Models** inherit a small abstract `BaseModel` (`created_on`, `created_by`,
  `modified_on`, `modified_by`). Views stamp `created_by` and `modified_by` from
  `request.user`. Writes that touch more than one table run in `transaction.atomic()`.
- **User-facing messages** live in one `constants.py`.
- **API docs** use drf-spectacular with `@extend_schema(request=..., responses=...)`
  on every handler. Swagger UI is served in development only.
- **Settings** come from env vars through python-decouple `config()`, and the app
  logs through one named logger (`logging.getLogger("JobTracker")`).
- **Deployment-ready:** a committed `gunicorn.conf.py`. `DEBUG` defaults to off.

**Left out on purpose (too heavy for this app; Claude's call):**
- Unmanaged models, hand-written SQL scripts and the two-database router. Normal
  Django migrations are kept, because they're simpler to change.
- Azure AD JWT and the privilege/ACL tables. Sign-in is allauth sessions.
  Permissions are "signed in" plus the owner-scoping helper, and "staff" for
  Admin screens.
- Integer enum codes (`BaseEnum`). The existing readable text choices (`applied`,
  `linkedin`…) are kept, so no data conversion is needed.
- Soft delete. Delete really deletes, which also fits "delete my account removes
  my data".
- Excel export, the audit-trail tables, Application Insights telemetry and Sonar.

**Owner scoping:** one helper, `owned_by(queryset, user)`, used by every list
and detail view. Another user's id answers 404.

**Endpoints:**
- **CRUD resources:** `application`, `company`, `contact`, `reminder`,
  `interview`, `offer`, `resume`, `invite` (staff only). Each follows the
  list/create/detail shape above.
- **Singleton:** `hunt-settings` (GET, PUT) for the signed-in user.
- **Actions:**
  - `application/<pk>/status` (POST): change status, record a StatusChange and apply the
    v1 backfill rule. The answer says whether to offer the 10-day follow-up
    reminder.
  - `status-change/<pk>` (PUT): correct a timeline date.
- **Reads:**
  - `dashboard` (GET): countdowns, KPIs with week-on-week change, chart
    series and the Today panel.
  - `board` (GET): applications grouped by status, with days in stage.
  - `offer/compare` (GET)
  - `search` (POST): global search for the top bar.
- **Files:** `export` (GET zip of the signed-in user's data) and `resume/<pk>/download`
  (GET).

### Frontend
- **React + TypeScript + Vite.** Routing with React Router. Kept simple
  (owner): one small `api.ts` wraps `fetch` (it adds the CSRF header and returns the
  JSON or the `{"message"}` error), and pages load data with a simple
  `useEffect`/`useState` pattern. API types are written by hand in one
  `types.ts`, not generated. No global state library.
- **Styling:** Bootstrap 5 (Sass source, custom theme) to keep the owner's v1
  choice, with direction C's tokens layered on top: navy sidebar `#16203A`, active
  item `#26335A`, page `#F6F7F9`, 1px `#E5E7EB` borders, 8px card radius,
  tabular numbers, and small coloured status tags. Font: **Inter**, self-hosted.
  Icons: **lucide-react** line icons, used the same way everywhere.
- **Layout (desktop ≥ 992px):** a dark sidebar with sections ("Track": Dashboard,
  Board, Applications; "People & offers": Contacts, Offers, Reminders with an
  overdue badge; then Settings, and Admin for staff). The user's avatar and name
  sit at the bottom of the sidebar and open the account menu. The top bar
  holds global search and a "+ New" button.
- **Layout (phone):** a dark top bar (logo, page title, search icon, avatar) and
  a bottom tab bar: Home, Board, Apps, Reminders (badge), More. "More" holds
  Contacts, Offers, Settings, Account and Admin. A floating "+" button opens
  quick add. The Board shows one column at a time with status pills at the top,
  and cards can be moved by long-press dragging or with a "Move to…" action.
- **Screens:** all v1 screens (Dashboard, Board, List, Application detail,
  Contacts, Offers compare, Reminders, My hunt settings) plus Sign in, Sign up,
  Verify email, Forgot/Reset password, Account, Admin → Invites, and a 404 page.
- **Dashboard (C):** a key-numbers strip (days since hunt, last working day,
  notice remaining with progress, active, response rate and offers, each with a
  week-on-week chip). Below it: charts (applications per week with a response line, pipeline funnel,
  callback rate by source, status breakdown) and a "Today" table (overdue, due,
  upcoming interviews, quiet applications).
- **Charts:** Chart.js via react-chartjs-2 (as v1), styled to C.
- **Drag and drop:** dnd-kit (supports both touch and mouse).
- **Feedback:** toasts for saves and errors, skeleton loaders while loading,
  confirmation dialogs for deletes, and the "Add follow-up reminder in 10 days?"
  snackbar as in v1.
- **Installable web app:** web manifest, icons and a service worker that caches
  only the app shell. API responses are never cached.
- **Accessibility:** keyboard reachable, visible focus, labels on icon buttons,
  contrast at least WCAG AA.

### Hosting readiness and data safety
**Deployment is deferred (owner).** The owner has no domain yet and will plan
hosting later. This build makes the app **ready to deploy** but does not deploy
it. The host, domain, mail provider and off-server backup destination are
decided in a later deployment phase.

What this build delivers:
- **Production settings driven by env vars:** secret key, allowed hosts, HTTPS
  cookie and HSTS flags, Google client, SMTP, data directory and admin emails.
  `DEBUG` is off unless set.
- The data directory (`JOBTRACKER_DATA_DIR`: SQLite file + media) is
  configurable, so it can later point at a host's persistent disk.
- **Download my data** (per user): a zip with a JSON file of that user's own
  records plus their resumes, for keeping a personal copy. Restoring a single
  user from this zip is **not** built, because it would need complicated id-remapping
  code (Claude's call, for simplicity).
- **Whole-site backup command** (`backup_site <folder>`): a consistent copy of
  the SQLite file (using SQLite's online backup, not a plain file copy) plus
  all media, kept to the last 14 copies. It covers every user at once and is
  meant to run nightly on the host. To restore, stop the app and copy a backup's
  database file and media folder back into the data directory. The steps are in
  `deployment.md`. Where the copies go (same disk or
  encrypted off-server) is decided in the deployment phase.
- In development, account emails print to the console, so no mail provider is
  needed yet.
- `documentation/deployment.md` lists the env vars and the steps a later
  deployment needs (domain, HTTPS, Google redirect URIs, mail, backups).
  It doesn't pick a host.

### Testing
- **Backend:** pytest + pytest-django. Port the v1 rules tests (status changes,
  backfill dating, countdowns, metrics, backup) to the API. Add **isolation tests**:
  for every endpoint, user B can't list, read, update, delete or link to
  user A's records. Also test the invite gate for Google and email sign-up.
- **Frontend:** Vitest + React Testing Library for components and forms, and
  Playwright smoke tests for sign-in, quick add, drag on the board, and the phone
  layout.

## Left to the builder

- Serializer field details and the default page size, as long as they follow
  the conventions above and drf-spectacular documents them.
- Component structure, state details and Sass organisation. The look follows the
  approved mockups.
- How the README's "getting started" handles running two dev servers. A single helper script is
  fine. v1's "no launcher script" decision no longer holds now that there
  are two processes.
- The order in which v1 templates are retired during the build.
