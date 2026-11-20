# Jobs Tracker

A private, single-user job-application tracker that runs on your own computer
(Django and SQLite). It tracks applications through a pipeline, reminds you to
follow up, compares offers and counts down your job hunt and notice period.
Features and how the numbers are calculated are in
[documentation/application-overview.md](documentation/application-overview.md).

## First run (Windows)

1. Create the environment and install packages:
   ```
   py -3.11 -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill it in. Set the Google keys by
   following [documentation/google-oauth-setup.md](documentation/google-oauth-setup.md).
3. Create the database: `python manage.py migrate`
4. Start the app: `python manage.py runserver`
5. Open **http://127.0.0.1:8000/** and sign in with Google.

Use `127.0.0.1`, not `localhost`: Google sign-in is registered for that exact
address. Never run the server on `0.0.0.0`, which would expose it to your
network.

## Where the data lives
The database and uploaded resumes are stored in the `data/` folder inside the
project. To keep them elsewhere, set `JOBTRACKER_DATA_DIR` in `.env` to the
folder you want and restart the app. To move existing data, stop the app, copy
the contents of `data/` to the new folder, then set the variable.

## Backup and restore
- Backup: on the **My hunt settings** page, click **Download backup**. You get a
  zip with all data and your uploaded resumes.
- Restore: into a fresh installation (after `migrate`, with no data added), run
  `python manage.py restore_backup <file.zip>`. It refuses to run over existing
  data, refuses foreign or unsafe backups, and writes nothing if a check fails.

## Admin fallback login
If Google is unreachable, sign in at `/admin/` with an admin account. Create one
with:

```
python manage.py createsuperuser
```

Use a different email or username from your Google account. If the admin
account has the same email as your Google account, Google sign-in falls into
allauth's signup form instead of signing you in. Leaving the email blank is
fine.

## Tests
`python -m pytest -q`
