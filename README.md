# Jobs Tracker

A private, invite-only job-application tracker for you and the people you
invite (Django, SQLite and a JSON API). Each person sees only their own data. It
tracks applications through a pipeline, reminds you to follow up, compares
offers and counts down your job hunt and notice period. Features and how the
numbers are calculated are in
[documentation/application-overview.md](documentation/application-overview.md).

The backend (Django and the JSON API) is in `backend/`; the React frontend is in
`frontend/`.

## Setting up on your computer (Windows, Ubuntu, macOS)

There are two parts, each with its own step-by-step guide:

1. **Backend** (Python and Django): [backend/README.md](backend/README.md).
   Installing Python, the `.env` file, creating the database and your account,
   and starting the server at http://127.0.0.1:8000.
2. **Frontend** (Node.js and React): [frontend/README.md](frontend/README.md).
   Installing Node.js and starting the app at http://127.0.0.1:5173.

Day to day, keep two terminals open:

- `python manage.py runserver` in `backend/`, with the virtual environment active.
- `npm run dev` in `frontend/`.

Then open **http://127.0.0.1:5173**. Use `127.0.0.1`, not `localhost`: Google
sign-in is registered for that exact address.

After installing, sign in and invite other people. Nobody can sign up without
an invite.

## Where the data lives
The database and uploaded resumes are stored in the `data/` folder inside the
project. To keep them elsewhere, set `JOBTRACKER_DATA_DIR` in `.env` to the
folder you want and restart the app. To move existing data, stop the app, copy
the contents of `data/` to the new folder, then set the variable.

## Backup
- **Whole site (you, the owner):** `python manage.py backup_site <folder>`
  makes a dated copy of the database and the uploaded files in that folder and
  keeps the newest 14. To restore, stop the app and copy a backup's files back.
  Steps are in [documentation/deployment.md](documentation/deployment.md).
- **Each person's own data:** every user can download a zip of their own data
  and resumes from the app (`GET /api/v1/account/export`). It is a personal
  copy; restoring a single user from it is not built.

## Admin fallback login
If Google is unreachable, sign in at `/admin/` with an admin account. Create one
with:

```
python manage.py createsuperuser
```

Use a different email or username from your Google account. If the admin
account has the same email as your Google account, Google sign-in with that
email signs into that same account (`SOCIALACCOUNT_EMAIL_AUTHENTICATION=True`)
and may wipe its password, which breaks this fallback. Leaving the email blank
is fine.

## Putting it on a host later
See [documentation/deployment.md](documentation/deployment.md): environment
variables, HTTPS, Google redirect URIs, email, Gunicorn and nightly backups.
For a free host, follow
[documentation/deploy-pythonanywhere.md](documentation/deploy-pythonanywhere.md).

## Tests
- Backend, from the `backend` folder: `python -m pytest -q`
- Frontend, from the `frontend` folder: `npm test`
- End to end (a real browser against a test server), from the `frontend` folder:
  `npm run e2e`. It starts its own Django (port 8001) and Vite (port 5174) with a throw-away
  database in `frontend/e2e/.data`, so it never touches your real data or a running dev server.
  First time: `npx playwright install chromium` (or set `E2E_CHANNEL=chrome` to use installed Chrome).

For a local login without email setup, create a user with a verified email (from `backend`):
`python manage.py create_verified_user --email you@example.com --password "Your-pass-123" [--staff]`.
Run it again to reset that user's password.
