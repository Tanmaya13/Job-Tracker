# Jobs Tracker — Application Overview

> Version 1. This document describes the finished application and has been
> checked against the build.

## 1. About

Jobs Tracker is a private, single-user web application for managing a job
switch. It keeps every job application in one place, shows where each one
stands, reminds you to follow up, and counts down your job hunt, from the day
you started looking to your last working day.

It runs locally on your own computer. Your application data is never sent to
any outside service. The only internet traffic is the Google sign-in.

### Who it is for
A software developer who is actively applying to companies and wants to:
- stop losing track of where they applied and what happened,
- never miss a follow-up or an interview,
- see whether their search is working (response rates, best sources),
- compare offers clearly when they arrive,
- keep an eye on their notice period while it runs.

### Design principles
- **Fast to use:** an application can be added with just a company and a role.
- **Never lose data:** a one-click backup includes your uploaded resumes.
- **Private:** everything stays on your machine, only your Google account can
  sign in, and the app can't be reached from other computers on the network.
- **Clean, professional look:** the styling follows Google's Material 3 design
  language.

---

## 2. Features

### 2.1 Sign-in with Google
- One "Sign in with Google" button. There are no passwords to remember.
- Only the Gmail address(es) you list in the settings file can sign in, and
  Google must report that address as verified. Any other Google account is
  turned away with an "Access denied" page.
- You stay signed in for 30 days.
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
- **Download backup** button.

### 2.12 Backup and restore
- **Download backup** produces one zip file containing all your data plus your
  uploaded resumes.
- **Restore** with `python manage.py restore_backup <file.zip>` into a fresh,
  empty installation. It refuses to run over existing data, so nothing is ever
  merged or duplicated. The settings row the app creates automatically does not
  count as data and is replaced by the backup's.
- Restore only accepts this app's own data. It refuses a backup that contains
  rows from anywhere else, files with unsafe paths (absolute paths or `..`),
  and duplicate files, and it writes nothing if any check fails.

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

## 4. What it does not do (version 1)
- Auto-fill an application from a job-posting link
- Run on a phone or sync across devices
- Send email or push notifications
- Support multiple users
- Connect to LinkedIn, Naukri, calendars or email

---

## 5. Technology

| Part | Choice |
|---|---|
| Backend | Python 3.11, Django 5.2 |
| Database | SQLite (a single file) |
| Sign-in | django-allauth with Google |
| Front end | Django templates, HTML, CSS, JavaScript |
| UI framework | Bootstrap 5.3 with a custom Material 3 theme |
| Charts | Chart.js |
| Drag-and-drop | SortableJS |
| Fonts | Roboto / Roboto Flex |
| Tests | pytest, pytest-django |

All styles, scripts and fonts are stored inside the project, so no page loads
anything from the internet.

### Where your data lives
Your data is kept in the `data/` folder inside the project: the database plus
uploaded resumes. To keep it somewhere else, such as a personal drive or a
personal cloud folder, set `JOBTRACKER_DATA_DIR` in the `.env` file.

---

## 6. Getting started (summary)

1. Create a Python environment and install the packages:
   `py -3.11 -m venv .venv`, `.venv\Scripts\activate`,
   `pip install -r requirements.txt`
2. Copy `.env.example` to `.env`, then fill in your Gmail address and the
   Google sign-in keys (see `documentation/google-oauth-setup.md`).
3. Set up the database: `python manage.py migrate`
4. Start the app: `python manage.py runserver`
5. Open **http://127.0.0.1:8000/** and sign in with Google.

Use `127.0.0.1` rather than `localhost`, because Google sign-in is registered
for that exact address. Never start the server on `0.0.0.0`, which would
expose it to your network.

---

## 7. Documentation in this folder

| File | Contents |
|---|---|
| `application-overview.md` | This document: what the app is, its features and how it calculates its numbers |
| `google-oauth-setup.md` | One-time Google Cloud setup for sign-in (written during the build) |

Design and build records are kept separately in `docs/superpowers/` (the
approved design, the mockups and the build plan).
