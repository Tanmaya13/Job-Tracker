# Jobs Tracker — Application Overview

> Version 2. A multi-user JSON API (`backend/`) with a React app (`frontend/`)
> on top: board, dashboard, drag and drop and charts.

## 1. About

Jobs Tracker is a private, invite-only web application for managing a job
switch. It keeps every job application in one place, shows where each one
stands, reminds you to follow up, and counts down your job hunt, from the day
you started looking to your last working day.

Several people can use one installation. The owner invites each person by email;
everyone sees only their own applications, contacts, reminders and resumes.
Nobody, not even the owner, can see another person's job data. Your data is
never sent to any outside service. The only internet traffic is sign-in (Google)
and the emails the app sends (invites, verification, password reset).

### Who it is for
A software developer who is actively applying to companies and wants to:
- stop losing track of where they applied and what happened,
- never miss a follow-up or an interview,
- see whether their search is working (response rates, best sources),
- compare offers clearly when they arrive,
- keep an eye on their notice period while it runs.

### Design principles
- **Fast to use:** an application can be added with just a company and a role.
- **Never lose data:** each user can download all their own data, and the owner
  can back up the whole site.
- **Private:** invite-only sign-in, and every user's data is separate.
- **One JSON API:** the web app and anything else talk to the same documented
  API (`/api/docs` in development).

---

## 2. Features

### 2.1 Accounts and sign-in
- **Invite-only.** The owner (and any admin) invites people by email. Only an
  invited address can sign up, either with Google or with email and password.
  Anyone else is turned away.
- **Two ways in:** "Sign in with Google", or email and password (email
  verification and password reset are included). An existing account with the
  same email is found automatically, so the same person is not duplicated.
- **Admins:** the addresses in `JOBTRACKER_ADMIN_EMAILS` (the old name
  `JOBTRACKER_ALLOWED_EMAILS` still works) need no invite and become staff.
  Staff can invite people and deactivate users. A deactivated user is signed
  out at once. Staff get no access to other users' job data.
- You stay signed in for 30 days.
- **Download my data:** every user can download a zip of their own records and
  resumes. It is a personal copy; restoring a single user from it is not built.
- **Delete my account:** a user can delete their account and all their data.
- A fallback administrator login (`/admin/`) exists in case Google is
  unreachable. Create it with `python manage.py createsuperuser` using a
  different email or username from your Google account (see the README).

### 2.2 Dashboard
The home page, showing your whole search at a glance.

**Job-hunt countdown (top row)**

| Card | What it shows |
|---|---|
| **Days since job hunt** | Days since the start date you set. If you haven't set one, it counts from your earliest application. |
| **Last working day** | Resignation date + notice period − 1 day, or the exact date you enter if HR gives you one. Shows "Not resigned yet" until you resign. |
| **Notice period remaining** | Calendar days left (for example "62 of 90 days"), working days (Mon–Fri) left, and a progress bar of the notice period served. Shows "Notice served" after the last working day. |

**Key numbers**
- Active applications, and how many you applied to this week
- Interviews this week, compared with last week
- Response rate, and its change since last week, in percentage points
- Offers in hand, and the days until the nearest decision deadline

**Progress graphs**
- **Applications per week:** the last 8 weeks, with bars for applications sent
  and a line for responses received.
- **Pipeline funnel:** how many applications reached each stage, with the
  average number of days spent in each.
- **Callback rate by source:** which channels (referral, LinkedIn, Naukri,
  recruiter, careers page) get you interviews.
- **Where things stand:** a ring chart of in progress, interviewing, accepted,
  rejected, withdrawn and ghosted.

**Today panel**
- Overdue follow-ups (in red)
- Reminders due today
- Interviews in the next 7 days
- "Quiet" applications with no activity for 10+ days, so you can nudge them.
  Each one shows how many days it has been quiet, for example "Quiet 12 days".

### 2.3 Status pipeline
Every application moves through these stages:

```
Wishlist → Applied → Screening → Technical → HR / Final → Offer → Accepted
                     (or at any point)  → Rejected | Withdrawn | Ghosted
```

Every status change is recorded with its date, building a timeline for each
application. You can correct a timeline date if you log a change late.

### 2.4 Board
- A column per stage (Wishlist to Offer). Each card shows the company, role,
  source and days in the current stage, plus a "HIGH" tag on priority
  applications (the days always show alongside it).
- **Drag a card to another column to change its status.**
- When you move an application to *Applied*, a snackbar at the bottom offers
  "Add follow-up reminder in 10 days?". Choose Add to create the reminder.
- Closed applications (Accepted, Rejected, Withdrawn, Ghosted) are hidden until
  you switch them on.
- Filter by source or priority.

### 2.5 Application list
- A table of every application, searchable by company, role or notes.
- Filter by status, source and priority, and sort by company, date applied,
  status or last update.

### 2.6 Adding an application
- **Quick add:** the "+" button on every page. You need only a company and a
  role, and the status defaults to *Applied* with today's date.
- Quick add, or the full form with status *Applied* and a date applied of
  today, opens the application with a pre-filled follow-up reminder offer.
  Moving an application to *Applied* from its detail page offers the same.
  Backfilled applications (an earlier date) do not.
- A date applied in the future is rejected. If you move an application past
  *Applied* without ever having applied (for example Wishlist straight to
  Screening), the date applied is filled in with that day.
- **Full form:** job link, source, date applied, location, work mode
  (onsite / hybrid / remote), salary range, the resume version you sent,
  priority and notes.
- **Applications from before you started using the app:** enter the real date
  applied in the full form when you add the application, and the app dates its
  history from then, so ages, reminders and statistics stay correct. Changing
  the date applied later, when editing, updates that field only; correct the
  timeline date on the detail page if you need the history to match.
- Companies are matched by name regardless of capitalisation, so "Acme" and
  "acme" are the same company.

### 2.7 Application detail page
Everything about one application in one place:
- All its details, with edit and delete
- A status dropdown and the status timeline
- **Interviews:** round name, date and time, mode (phone / video / onsite),
  interviewers, questions asked, your self-rating (1–5), outcome, and notes
- **Reminders** linked to the application
- **Contacts** linked to it. You can add a new contact right there.
- **Offer**, if one has been made

### 2.8 Reminders
- Create a reminder with a title and a due date and time, optionally linked to
  an application. The Reminders page has an "Add a reminder" form for
  reminders not tied to any application.
- The Reminders page groups them as Overdue, Upcoming and Done, and you tick
  them off when done.
- The navigation rail shows a red badge with the number of overdue reminders.
- Reminders appear in the app only. There are no emails or phone
  notifications.

### 2.9 Contacts
- Recruiters, referrers, hiring managers and others, with company, email,
  phone, LinkedIn and notes.
- Each contact's page lists the applications they're linked to.

### 2.10 Offer comparison
- All offers side by side: fixed pay, variable pay, joining bonus, **total**
  (the sum of those three), ESOPs and other, buyout (yes / no / partial),
  joining date, location, decision deadline and benefit notes.
- The highest total is marked "best", and deadlines within 3 days are shown in
  red (past deadlines are greyed).
- Amounts are in lakhs per year.

### 2.11 My hunt settings
- Job-hunt start date, resignation date, notice period length (default 90
  days, minimum 1 day), and an optional exact last working day.
- **Resumes:** upload each resume version (PDF / DOC / DOCX) with a label such
  as "Backend v3", then choose which version you sent with each application.
  Click a resume's name to download it; the link needs you to be signed in and
  the file arrives as an attachment.

### 2.12 Data safety
- **Per user:** "Download my data" gives one zip with that user's records and
  resumes.
- **Whole site (owner):** `python manage.py backup_site <folder>` makes a dated
  copy of the database and all uploaded files and keeps the newest 14. To
  restore, stop the app and copy a backup's files back (see
  `deployment.md`). Restoring a single user is not supported.

---

## 3. How the numbers are calculated

| Measure | Definition |
|---|---|
| **Response rate** | Applications where the company replied in any way (moved to Screening or later, or Rejected), divided by applications sent. If you withdraw before a reply, the application is left out. Ghosted applications count as sent but not replied. |
| **Callback rate (by source)** | Applications that reached Screening or later, divided by applications sent from that source. Rejections are not callbacks. |
| **Applications per week** | Grouped by the date applied (weeks start on Monday). The response line counts each application once, in the week of its first response. |
| **Average days per stage** | Time between consecutive status changes. The stage an application is currently in is not counted until it moves on. |
| **Offer total** | Fixed pay + variable pay + joining bonus. |
| **Quiet application** | An application in progress (Applied to Offer) whose latest activity is 10+ days old. Activity is a status change, an interview that has already happened, or a reminder being created. |
| **Last working day** | Resignation date + notice days − 1, unless you enter an exact date. |
| **Working days remaining** | Monday–Friday dates after today, up to and including the last working day. Public holidays are not excluded. |

---

## 4. What it does not do (version 2)
- Auto-fill an application from a job-posting link
- Sync offline (the installable web app only keeps its page shell for a dropped connection; data always comes from the server)
- Send reminder emails or push notifications (account emails only)
- Restore a single user's data from their download
- Connect to LinkedIn, Naukri, calendars or email

---

## 5. Technology

| Part | Choice |
|---|---|
| Backend | Python 3.11, Django 5.2, Django REST framework |
| API documentation | drf-spectacular (Swagger page at `/api/docs` in development) |
| Database | SQLite (a single file) |
| Sign-in | django-allauth (headless): Google and email with password |
| Web server | Gunicorn (`backend/gunicorn.conf.py`) |
| Front end | React, TypeScript and Vite (`frontend/`); the built app is served by Django through WhiteNoise and can be installed as a web app |
| Tests | pytest and pytest-django (backend), Vitest (frontend), Playwright (end to end) |

### API conventions
- Everything is under `/api/v1/`, with no trailing slash. Lists are
  `POST <resource>/list` (filters, sorting and paging in the body), create is
  `POST <resource>`, and one record is `GET`, `PUT` or `DELETE <resource>/<id>`.
- Replies are JSON: `{"message"}` for actions, `{"message", "data"}` for create
  and update, `{"count", "results"}` for lists, and `{"message", "error"}` with
  status 400 for a refused request. Not signed in is 403; another user's record
  answers 404.
- Resources: application, company, contact, reminder, interview, offer, resume,
  hunt-settings, dashboard, search, board; plus invite, user and account
  (export, delete) for accounts, and `me`.

### Where your data lives
Your data is kept in the `data/` folder inside the project: the database plus
uploaded resumes. To keep it somewhere else, such as a personal drive or a
personal cloud folder, set `JOBTRACKER_DATA_DIR` in the `.env` file.

---

## 6. Getting started (summary)

1. Create a Python environment and install the packages:
   `py -3.11 -m venv .venv`, `.venv\Scripts\activate`,
   `pip install -r backend\requirements.txt`
2. Copy `backend\.env.example` to `.env` in the project folder. Set
   `DJANGO_SECRET_KEY`, add `DEBUG=True` for local development, put your email
   in `JOBTRACKER_ADMIN_EMAILS`, and add the Google keys (see
   `documentation/google-oauth-setup.md`).
3. From `backend/`, in this order: `python manage.py migrate`, then
   `python manage.py assign_owner <your email>` (gives your version 1 data to
   your account), then `python manage.py runserver`.
4. In a second terminal, from `frontend/`: `npm install`, then `npm run dev`.
   Open **http://127.0.0.1:5173**, sign in, and invite other people. (The API
   documentation is at **http://127.0.0.1:8000/api/docs** when `DEBUG=True`.)
   After `npm run build`, Django also serves the built app at
   **http://127.0.0.1:8000**.

Use `127.0.0.1` rather than `localhost`, because Google sign-in is registered
for that exact address. Never start the server on `0.0.0.0`, which would
expose it to your network.

---

## 7. Documentation in this folder

| File | Contents |
|---|---|
| `application-overview.md` | This document: what the app is, its features and how it calculates its numbers |
| `google-oauth-setup.md` | One-time Google Cloud setup for sign-in |
| `deployment.md` | Settings, first-run order, hosting steps, nightly backup and restore |

Design and build records are kept separately in `docs/superpowers/` (the
approved design, the mockups and the build plan).
