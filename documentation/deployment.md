# Deployment notes

Jobs Tracker is ready to deploy but is not deployed yet. This page lists what a
future host needs. It does not pick a host. For the free PythonAnywhere plan,
follow [deploy-pythonanywhere.md](deploy-pythonanywhere.md) instead.

## Settings (environment variables)
Set these in `.env` or in the host's environment. Anything not listed keeps its
default. Only `DJANGO_SECRET_KEY` is required.

| Variable | What it does | Default |
|---|---|---|
| `DJANGO_SECRET_KEY` | Long random secret. Keep it private. | required |
| `DEBUG` | `True` only for local development. Turns on `/api/docs` and prints emails to the console. | `False` |
| `ALLOWED_HOSTS` | Comma-separated host names the app answers to | `127.0.0.1,localhost` |
| `JOBTRACKER_DATA_DIR` | Folder for the database and uploads. Point it at the host's persistent disk. | `<repo root>/data` |
| `SQLITE_JOURNAL_MODE` | `WAL` or `DELETE`. Use `DELETE` when the data folder is on network storage. | `WAL` |
| `JOBTRACKER_ADMIN_EMAILS` | Admins: no invite needed, they become staff and manage invites. The old name `JOBTRACKER_ALLOWED_EMAILS` is still honoured when this is blank. | blank |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google sign-in keys | blank |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | SMTP mail for invites, email verification and password reset | blank / 587 / True |
| `FRONTEND_URL` | Address of the React app (used in email links). On a host: the site's own `https://` address. | `http://127.0.0.1:5173` |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated https origins of the app. On a host: the site's own `https://` address. | `http://127.0.0.1:5173` |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | `True` behind HTTPS | `False` |
| `SECURE_SSL_REDIRECT` | `True` to redirect http to https | `False` |
| `BEHIND_HTTPS_PROXY` | `True` when the host terminates HTTPS and forwards `X-Forwarded-Proto`. Set it together with `SECURE_SSL_REDIRECT`, otherwise the redirect loops. | `False` |
| `SECURE_HSTS_SECONDS` | HTTPS-only for this many seconds (for example `31536000`) once HTTPS works | `0` |
| `GUNICORN_BIND`, `GUNICORN_WORKERS`, `GUNICORN_THREADS`, `GUNICORN_TIMEOUT` | Gunicorn settings | `127.0.0.1:8000`, 2, 4, 60 |

## First run (new installation or the v1 owner)
Do these in order, from the `backend/` folder:

1. `python manage.py migrate`
2. `python manage.py assign_owner <owner email>`. This gives all data from
   version 1 to the owner. If the owner already has an account (for example
   from signing in with Google in version 1) it is reused; otherwise one is
   created. On a fresh installation with no old data it simply creates the
   owner's account.
3. Start the app.
4. Sign in as the owner and invite everyone else (they cannot sign up without
   an invite).

## Steps for a future host
1. **Persistent disk.** Put `JOBTRACKER_DATA_DIR` on storage that survives
   restarts and redeploys. The database and the uploaded resumes both live
   there.
2. **Domain and HTTPS.** Point a domain at the host and serve the app over
   HTTPS. Then set `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `FRONTEND_URL`,
   `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`,
   `SECURE_SSL_REDIRECT=True`, `BEHIND_HTTPS_PROXY=True` (when the host terminates HTTPS) and, once everything works, `SECURE_HSTS_SECONDS`.
3. **Google redirect URI.** In Google Cloud, add
   `https://<your domain>/accounts/google/login/callback/` to the authorised
   redirect URIs (see `google-oauth-setup.md`). The site and the API share one
   address, so this is the only redirect URI needed.
4. **Email (SMTP).** Set the `EMAIL_*` variables and `DEFAULT_FROM_EMAIL`.
   Without them invites, email verification and password reset cannot send mail.
5. **Build the frontend.** Django serves the built React app itself (through
   WhiteNoise), so there is one site and one address. On every deploy run:
   ```
   cd frontend && npm ci && npm run build
   cd ../backend && python manage.py collectstatic --noinput
   ```
   `npm run build` makes `frontend/dist`; `collectstatic` gathers the Django
   admin's files into `backend/staticfiles`. Set `FRONTEND_URL` and
   `CSRF_TRUSTED_ORIGINS` to the site's own `https://` address. Without a
   build, the site answers "Frontend not built".
6. **Run the app** with Gunicorn from `backend/`:
   `gunicorn jobtracker.wsgi -c gunicorn.conf.py`, behind the host's HTTPS
   front end.
7. **Nightly backup.** Schedule this with the host's scheduler:
   `python manage.py backup_site <backup folder>`.
   Each run creates a dated folder (`YYYYMMDD-HHMMSS`) holding a consistent
   copy of the database (`jobtracker.sqlite3`) and the uploaded files
   (`media`), and deletes the oldest folders beyond the newest 14
   (change it with `--keep N`). It covers every user at once. Use a backup
   folder on a different disk or an encrypted off-server location, so a lost
   disk does not take the backups with it.

## Restoring a backup
1. Stop the app.
2. Copy `jobtracker.sqlite3` from the chosen backup folder into the data
   directory (replacing the current file), and delete any `jobtracker.sqlite3-wal`
   and `jobtracker.sqlite3-shm` files next to it.
3. Replace the `media` folder in the data directory with the backup's `media`
   folder.
4. Start the app.

This restores the whole site. Restoring a single user is not supported: the
per-user "download my data" zip is a personal copy to keep, not a restore file.
