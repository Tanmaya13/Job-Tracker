# Deploying to PythonAnywhere (free plan)

Suits 1-2 users. The free plan gives one web app at
`https://USERNAME.pythonanywhere.com`, 512 MB of disk and a small daily CPU
allowance. **The web app expires after one month unless you renew it**, so set a
monthly reminder.

Replace `USERNAME` with your PythonAnywhere username everywhere below. It
becomes your web address, so choose it with that in mind.

## 1. On your PC: make the upload files
From the project folder, in PowerShell, with the app stopped:

```
cd frontend
npm ci
npm run build
tar -czf "$HOME\JobsTrackerUpload\dist.tar.gz" dist
cd ..\backend
..\.venv\Scripts\python.exe manage.py backup_site "$HOME\JobsTrackerUpload\data"
```

(Create the `JobsTrackerUpload` folder first if it does not exist.) The second
part makes a dated folder holding `jobtracker.sqlite3`. That file is your
private data: never commit it or put it on GitHub.

After the move, use only the hosted app. Changes made on your PC do not reach it.

## 2. Create the account and get the code
1. Sign up for the free plan at https://www.pythonanywhere.com.
2. Open **Consoles → Bash** and run:

```
git clone --branch feature/jobs-tracker --single-branch https://github.com/Tanmaya13/Job-Tracker.git
mkvirtualenv --python=/usr/bin/python3.13 jobtracker
pip install --no-cache-dir -r ~/Job-Tracker/backend/requirements.txt
mkdir -p ~/jobtracker-data ~/backups
```

If Python 3.13 is not there, use another version from 3.11 up, and pick the same
one in step 5.

## 3. Upload the files
In the **Files** tab:
- upload `dist.tar.gz` to `/home/USERNAME`
- upload `jobtracker.sqlite3` to `/home/USERNAME/jobtracker-data`
- if the dated backup folder also has a `media` folder (uploaded resumes), put
  its contents under `/home/USERNAME/jobtracker-data/media`, keeping the same
  folders inside

Then in the Bash console:

```
tar -xzf ~/dist.tar.gz -C ~/Job-Tracker/frontend
```

## 4. Settings
Make a new secret key (do not reuse the one from your PC):

```
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

In the **Files** tab create `/home/USERNAME/Job-Tracker/.env`:

```
DJANGO_SECRET_KEY=<the key you just made>
DEBUG=False
ALLOWED_HOSTS=USERNAME.pythonanywhere.com
JOBTRACKER_DATA_DIR=/home/USERNAME/jobtracker-data
SQLITE_JOURNAL_MODE=DELETE
JOBTRACKER_ADMIN_EMAILS=<your Gmail address>
GOOGLE_CLIENT_ID=<same as in the .env on your PC>
GOOGLE_CLIENT_SECRET=<same as in the .env on your PC>
FRONTEND_URL=https://USERNAME.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://USERNAME.pythonanywhere.com
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
BEHIND_HTTPS_PROXY=True
```

`SQLITE_JOURNAL_MODE=DELETE` matters: the default (WAL) is not safe on network
storage. `SECURE_SSL_REDIRECT` is left out because step 5 forces HTTPS instead.

Then in the Bash console:

```
workon jobtracker
cd ~/Job-Tracker/backend
python manage.py migrate
python manage.py collectstatic --noinput
```

Starting without old data? Also run `python manage.py assign_owner <your email>`.

## 5. Create the web app
1. **Web → Add a new web app → Manual configuration** (not "Django"), with the
   same Python version as in step 2.
2. **Virtualenv:** `jobtracker`
3. **WSGI configuration file:** open it, delete everything and paste:

```
import os
import sys

sys.path.insert(0, "/home/USERNAME/Job-Tracker/backend")
os.environ["DJANGO_SETTINGS_MODULE"] = "jobtracker.settings"

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
```

4. Turn on **Force HTTPS**.
5. Press **Reload**. No static file mappings are needed: the app serves its own.

## 6. Google sign-in
In Google Cloud, **APIs & Services → Credentials**, open the OAuth client and add
this authorised redirect URI:

`https://USERNAME.pythonanywhere.com/accounts/google/login/callback/`

A second person must also be listed under **Test users** (see
`google-oauth-setup.md`).

## 7. Check it
- The site opens over `https://` and shows the sign-in page.
- Google sign-in works and your applications are there.
- Adding an application works, and it is still there after **Reload**.
- It opens on your phone.

## Adding the second person
Email is not set up, so no invite email is sent. Add their address in
**Admin → Invites**, then send them the site link yourself; they sign in with
Google.

If Google sign-in cannot be used, make a password account in the Bash console:

```
workon jobtracker
cd ~/Job-Tracker/backend
python manage.py create_verified_user --email EMAIL --password "PASSWORD"
```

The same command resets a forgotten password, because the emailed reset link does
not work without email.

## Backup (weekly)
New free accounts do not appear to include scheduled tasks, so do this by hand:

```
workon jobtracker
cd ~/Job-Tracker/backend
python manage.py backup_site ~/backups --keep 3
tar -czf ~/backup.tar.gz -C ~ backups
```

Download `backup.tar.gz` from the **Files** tab and keep it off PythonAnywhere.
To restore, see "Restoring a backup" in `deployment.md`.

## Updating the app
Back up first. If the frontend changed, rebuild and upload `dist.tar.gz` again
(steps 1 and 3). Then:

```
workon jobtracker
cd ~/Job-Tracker && git pull
rm -r frontend/dist && tar -xzf ~/dist.tar.gz -C frontend
cd backend
pip install --no-cache-dir -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Press **Reload** in the Web tab.

## When something goes wrong
- **Error page:** read the **Error log** linked in the Web tab.
- **Bad Request (400):** `ALLOWED_HOSTS` does not match the address.
- **"Frontend not built":** `frontend/dist` is missing (step 3); Reload afterwards.
- **`redirect_uri_mismatch`:** the address in step 6 is not exactly right. If
  Google shows an `http://` address, check `BEHIND_HTTPS_PROXY=True`.
- **Disk full:** delete old folders in `~/backups` and `~/backup.tar.gz`.
