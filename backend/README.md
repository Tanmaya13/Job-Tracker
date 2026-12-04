# Jobs Tracker: backend (Django API)

The Django project: the JSON API, sign-in (email and password, or Google), the
admin pages, and serving the built frontend. The frontend setup is in
[../frontend/README.md](../frontend/README.md).

All commands below start in the **project folder** (the one that holds
`backend/`, `frontend/` and `README.md`) unless a step says `cd backend`.

## 1. Install Python

You need Python **3.10 to 3.13** (3.11 is the tested version). Check with
`python --version` (Windows) or `python3 --version` (Ubuntu, macOS).

| System  | How to install |
|---------|----------------|
| Windows | Download it from https://www.python.org/downloads/windows/ and tick **"Add python.exe to PATH"** in the installer. Or: `winget install Python.Python.3.11` |
| Ubuntu  | `sudo apt update && sudo apt install python3 python3-venv python3-pip` |
| macOS   | `brew install python@3.11` (install Homebrew first from https://brew.sh) |

## 2. Create the virtual environment and install packages

The environment lives in `.venv` in the project folder; the frontend's end-to-end
tests look for it there.

**Windows (PowerShell)**
```
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```
If PowerShell refuses to run `Activate.ps1`, run this once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. In Command Prompt
(cmd) use `.venv\Scripts\activate.bat` instead.

**Ubuntu / macOS**
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Activate the environment again in every new terminal before running
`python manage.py ...` (the prompt then starts with `(.venv)`).

## 3. Create the `.env` settings file

Copy the example to `.env` in the project folder:

| System          | Command |
|-----------------|---------|
| Windows         | `copy backend\.env.example .env` |
| Ubuntu / macOS  | `cp backend/.env.example .env` |

Open `.env` in an editor and set at least:

- `DJANGO_SECRET_KEY`: any long random string. To make one:
  `python -c "import secrets; print(secrets.token_urlsafe(50))"`
- `DEBUG=True`: for local use. It turns on the API docs and prints emails
  (invites, password resets) in the terminal instead of sending them.
- `JOBTRACKER_ADMIN_EMAILS`: your own email. Admins need no invite and can
  invite others.
- `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`: only for Google sign-in.
  Follow [../documentation/google-oauth-setup.md](../documentation/google-oauth-setup.md).
  Without them, sign in with email and password.

Never commit `.env`: it holds secrets.

## 4. Create the database and your account

```
cd backend
python manage.py migrate
python manage.py assign_owner you@example.com
```

- `migrate` creates the database, or upgrades an existing one. Run it again after
  every update of the code.
- `assign_owner` makes `you@example.com` the owner of any data that has no owner
  yet (data from version 1). On a fresh install it just creates your account. Run
  it once.
- **Upgrading from version 1?** Back up first:
  `python manage.py backup_site <a folder outside the project>`.

The database and uploaded résumés are kept in `data/` in the project folder
(or in `JOBTRACKER_DATA_DIR` if you set it in `.env`).

To sign in with email and password without any email setup, create a user
whose email is already verified (add `--staff` for an admin):
```
python manage.py create_verified_user --email you@example.com --password "Your-pass-123"
```
Run it again to reset that user's password.

## 5. Run the server

```
cd backend
python manage.py runserver
```

It runs at **http://127.0.0.1:8000**. Leave it running and start the frontend in
a second terminal ([../frontend/README.md](../frontend/README.md)).

- API docs: http://127.0.0.1:8000/api/docs (only with `DEBUG=True`).
- Use `127.0.0.1`, not `localhost`: Google sign-in is registered for that exact
  address.
- Never run it on `0.0.0.0`, which would open it to your whole network.

## Tests

```
cd backend
python -m pytest -q
```

## Common problems

- **`no such column ...` or `no such table ...`**: the database is older than the
  code. Stop the server, back up, run `python manage.py migrate`, start it again.
- **`ModuleNotFoundError: No module named 'django'`**: the virtual environment
  isn't active. Activate it (step 2).
- **`redirect_uri_mismatch` from Google**: see Troubleshooting in
  [../documentation/google-oauth-setup.md](../documentation/google-oauth-setup.md).
- **`python` not found on Ubuntu or macOS**: use `python3` until the virtual environment is
  active; inside it, `python` works.

Backups, the admin fallback login and hosting are covered in the main
[../README.md](../README.md).
