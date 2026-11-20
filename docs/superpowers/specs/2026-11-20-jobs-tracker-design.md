# Jobs Tracker — Design

Date: 2026-11-20
Approved mockups: `docs/superpowers/specs/mockups/2026-11-20-dashboard-board-login.html`

## Intent and why

The owner is a software developer planning to switch companies. They want one
personal tool to record every job application, see where each one stands, and
not drop follow-ups while the search runs. It also counts down the job hunt
itself: days spent searching, the last working day, and the notice period
remaining. It is a tool for their own use, not a portfolio piece: it should be
dependable, quick to use, and look clean and professional.

## Goals

- Record every application with enough detail to act on it later.
- See the whole search at a glance as a status pipeline (board view).
- Never miss a follow-up or an interview: due/overdue items surface on the
  dashboard every time the app is opened.
- Show job-hunt countdowns: Days Since Job Hunt, Last Working Day, Days of
  Remaining Notice Period.
- Show progress through graphs on the dashboard.
- Keep an interview log per application (rounds, interviewers, questions, how
  it went).
- Track contacts (recruiters, referrers, hiring managers) linked to applications.
- Compare offers side by side when they arrive.

## Non-goals (v1)

- Auto-filling an application from a job-posting URL (scraping).
- Phone access, hosting, or multi-device sync. It runs on localhost.
- Email/push notifications. Reminders are shown in the app only.
- Multiple users, sharing, or teams.
- Integrations with LinkedIn, Naukri, calendars, or email inboxes.

## Anti-goals

- Data loss. Losing the application history mid-search would make the tool
  worse than a spreadsheet.
- Friction when adding an application. If adding one takes more than about
  30 seconds, it won't get used. Only company and role are required.
- Exposing the job search to the current employer. No application data is sent
  to any external service, and there is no telemetry. The only external call is
  Google sign-in.

## Constraints

- Stack, chosen by the owner: **Django** with server-rendered **HTML, CSS, JS
  and Bootstrap**.
- Look and feel, chosen by the owner: **clean and professional, referencing
  Material 3** (m3.material.io). The approved mockups define the look.
- Login, chosen by the owner: **Google SSO with their Gmail account**.
- Runs locally on Windows 11. Python 3.11 and 3.13 are installed.
- The owner may be on a work laptop, so the data location must be easy to
  change (see Data location).

## Approaches considered

| Approach | Trade-off | Outcome |
|---|---|---|
| A. Single HTML file saving to a local JSON file | No setup, but limited for querying and stats | Not chosen |
| B. Hosted page on claude.ai with a database | Works on any device, but would sit under what appears to be the employer's org account | Rejected for privacy |
| C. Excel or Google Sheets | Fastest to start, but weak at reminders, the board view and notes | Not chosen |
| **D. Local Django app + SQLite** | Needs `runserver`, but gives a real database, forms, admin and room to grow | **Chosen by owner** |

UI library, decided by Claude: **Bootstrap 5 with a custom Material 3 theme**
rather than a Material component library (Material Web / MDC). This keeps the
owner's Bootstrap choice and avoids a second component system.

## Decided design

### Architecture
- One Django project (`jobtracker`) with one app (`applications`).
- **SQLite** database. Server-rendered Django templates, plus a small amount of
  vanilla JS for drag-and-drop on the board and for confirmation dialogs.
- **Material 3 theme on Bootstrap 5:** a `theme.css` that overrides Bootstrap
  variables with M3 colour tokens (primary `#3559A8`, tertiary `#705574`,
  surface tones as in the mockup), Roboto / Roboto Flex, 16px-radius cards,
  pill-shaped buttons and search, and a left **navigation rail** with a "+"
  button for quick-add.
- Bootstrap, Chart.js, the drag-and-drop library and the Roboto fonts are
  **vendored into `static/`** rather than loaded from a CDN, so pages make no
  external requests.
- Django admin is enabled as a fallback editor.

### Authentication: Google SSO
- **django-allauth** with the Google provider. The username/password login form
  is disabled, so the only option is "Sign in with Google".
- **Allow-list:** only the email address(es) in the `JOBTRACKER_ALLOWED_EMAILS`
  environment variable may sign in. Any other Google account is refused with a
  clear message, and no user record is created for it.
- Google OAuth client ID and secret come from environment variables (a `.env`
  file, git-ignored), never from code. The redirect URI is
  `http://127.0.0.1:8000/accounts/google/login/callback/`.
- The builder writes a short `documentation/google-oauth-setup.md` with the one-time
  Google Cloud Console steps (create project → OAuth consent screen in testing
  mode with the owner as test user → create a Web OAuth client → paste the
  values into `.env`).
- Signing in needs internet. Sessions last 30 days, so it isn't needed daily.
- Every page except the sign-in page requires login. The server binds to
  `127.0.0.1` only.
- A `createsuperuser`-style fallback exists for the Django admin if Google is
  unreachable.

### Data location
- The SQLite file and uploaded files (resumes) are stored in a data directory
  set by the `JOBTRACKER_DATA_DIR` environment variable. It defaults to
  `./data/` inside the project, so the owner can point it at a personal drive or
  a synced personal folder.

### Backup and restore
- A "Download backup" button produces a **zip containing a JSON dump of all app
  data plus the uploaded resume files**.
- A `restore_backup <zip>` management command restores into an **empty**
  database and data directory. If data already exists, it refuses rather than
  merging.

### Data model
- **HuntSettings** (a single row): hunt start date, resignation date (optional),
  notice period length in days, last working day override (optional).
- **Company**: name, website, notes.
- **Application**: company (FK), role title, job URL, source (LinkedIn / Naukri /
  referral / careers page / recruiter / other), date applied, status, location,
  work mode (onsite / hybrid / remote), salary range (free text, e.g.
  "18–24 LPA"), resume version (FK to Resume, optional), priority (low / med /
  high), notes, created/updated timestamps.
- **Status values**, in pipeline order: Wishlist → Applied → Screening →
  Technical → HR / Final → Offer → Accepted. Terminal side states: Rejected,
  Withdrawn, Ghosted. Ghosted is set by hand.
- **StatusChange**: application, from_status, to_status, `changed_at`. Written
  automatically on every status change, and `changed_at` can be edited on the
  detail page's timeline.
- **Interview**: application, round name, scheduled datetime, mode
  (phone / video / onsite), interviewers (text), questions asked, self-rating
  (1–5), outcome (pending / passed / failed), notes.
- **Contact**: name, role (recruiter / referrer / hiring manager / other),
  company (FK, optional), email, phone, LinkedIn URL, notes. Many-to-many with
  Application.
- **Reminder**: application (optional), title, due date/time, done flag.
- **Offer**: application (one-to-one), fixed CTC, variable, joining bonus
  (numbers, in lakhs), ESOPs/other (text), notice-period buyout
  (yes/no/partial), joining date, location, benefits notes, decision deadline.
- **Resume**: label (e.g. "Backend v3"), uploaded file, date. Stored in the
  data directory.

### Backfilling earlier applications
- Creating an application records an initial StatusChange (none → its status).
  If the status is Applied or later and a date applied is given, that
  StatusChange is dated to the **date applied**, not to now.
- So applications sent before the tool existed show the correct age, the
  correct "quiet for N days" nudge, and fall in the right week in the stats.

### Countdown rules (dashboard hero cards)
- **Days Since Job Hunt** = today − hunt start date. If no start date is set, the
  earliest date applied is used. If neither exists, the card prompts the owner
  to set a start date.
- **Last Working Day** = the override if set, otherwise resignation date +
  notice length − 1 day (calendar days). Before the owner resigns, the card
  shows "Not resigned yet" and links to settings.
- **Days of Remaining Notice Period** = last working day − today, in calendar
  days, with working days (Mon–Fri) as a secondary line and a progress bar
  showing how much of the notice period has elapsed. After the last working day
  it shows "Notice served".

### Metric definitions
- **Applications per week:** grouped by date applied (ISO week). The "responses
  received" line counts the first status change out of Applied in that week.
- **Response rate** = applications that moved from Applied to Screening or
  later, or to Rejected ÷ applications that ever reached Applied. Withdrawn
  before any response counts in neither the numerator nor the denominator.
  Applications that skip Applied (for example, Wishlist → Screening via a
  referral) count as applied and responded.
- **Callback rate** (per source) = applications that reached Screening or later
  ÷ applications that ever reached Applied, for that source. Rejections are not
  callbacks.
- **Average days per stage:** from consecutive StatusChange timestamps.
- **"Quiet" nudge:** an active application whose last StatusChange, interview or
  reminder is 10+ days old.

### Screens (see mockups)
1. **Dashboard**: a greeting with the date and the count of due follow-ups.
   - **Hero row**: Days Since Job Hunt, Last Working Day, Notice Remaining.
   - **KPI row**: active applications, interviews this week, response rate and
     offers, each with a change-since-last-week chip.
   - **Graphs**: applications per week (bars, with a line for responses
     received), pipeline funnel, callback rate by source, and a status
     breakdown ring.
   - **Today panel**: overdue and due reminders, today's and upcoming
     interviews, and quiet applications.
2. **Board**: one column per active status, with cards showing company, role,
   source, days in stage and a high-priority tag. Dragging a card to another
   column changes its status (a POST through fetch, which records a
   StatusChange). Terminal states are hidden by default and can be shown with a
   toggle.
3. **List**: a table of all applications with search, filter by status, source
   and priority, and sortable columns.
4. **Application detail**: all fields, an editable status timeline, interviews,
   contacts, reminders, and the offer if there is one, with inline add/edit
   for each.
5. **Contacts**: list and detail.
6. **Offers**: side-by-side comparison table of all offers.
7. **Reminders**: all reminders, with a done toggle. The navigation rail shows
   a badge with the overdue count.
8. **My job hunt (settings)**: the HuntSettings fields.
9. **Sign-in**: a single "Sign in with Google" button on an M3 gradient card.

### Reminder behaviour
- Reminders are created manually. When an application moves to Applied, the app
  also suggests (pre-fills) a follow-up reminder 10 days out, which the owner
  can keep or discard.

## Left to the builder

- URL layout, template structure and form layout. The visual style follows the
  mockups.
- How drag-and-drop is implemented (native HTML5 DnD or SortableJS, vendored).
- Test approach and coverage. At minimum, cover status-change recording, the
  backfill dating, the countdown rules, the metric definitions and the Google
  allow-list.
- The exact backup zip layout.
- No launcher script: the owner starts the app with `python manage.py runserver` (owner's decision).
