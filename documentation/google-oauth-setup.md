# Google sign-in setup

Jobs Tracker lets people sign in with their Google account (or with email and
password). This is a one-time setup in Google Cloud. Testing mode is enough for
a small group, so you never need to publish the app or go through Google's
verification.

## 1. Create a Google Cloud project
1. Go to https://console.cloud.google.com/ and sign in with your Google account.
2. Create a new project (for example "Jobs Tracker") and select it.

## 2. Set up the OAuth consent screen
1. Open **APIs & Services → OAuth consent screen**.
2. Choose user type **External** and fill in the app name and your email.
3. Leave the publishing status as **Testing**.
4. Under **Test users**, add your Gmail address and the Gmail address of each
   person you invite. Only listed test users can sign in with Google while the
   app is in Testing mode.

## 3. Create the OAuth client
1. Open **APIs & Services → Credentials → Create credentials → OAuth client ID**.
2. Application type: **Web application**.
3. Under **Authorised redirect URIs**, add exactly these two:
   - `http://127.0.0.1:8000/accounts/google/login/callback/` (the built app, served by Django)
   - `http://127.0.0.1:5173/accounts/google/login/callback/` (the Vite dev server)

   On a real host, also add `https://<your domain>/accounts/google/login/callback/`.
4. Create it and copy the **client ID** and **client secret**.

## 4. Put the keys in `.env`
Copy `.env.example` to `.env` if you have not already, then set:

```
GOOGLE_CLIENT_ID=<your client ID>
GOOGLE_CLIENT_SECRET=<your client secret>
```

## 5. Set the admin email and invite people
In `.env`, list the admin address(es), separated by commas:

```
JOBTRACKER_ADMIN_EMAILS=you@gmail.com
```

Run `python manage.py migrate` and then `python manage.py assign_owner <your email>`
once before you start the app (see the README). Admins need no invite and become staff. (An old `.env` that still has
`JOBTRACKER_ALLOWED_EMAILS` keeps working: it is used when
`JOBTRACKER_ADMIN_EMAILS` is blank or missing.)

Everyone else needs an invite: add their email in the app's Admin → Invites screen (the
`POST /api/v1/invite` endpoint). Django admin at `/admin/` can manage invites only for an
account made with `createsuperuser`. Signing up with Google or with email and
password works only for an invited address, and Google must report it as
verified. Existing accounts keep signing in as before.

## Where sign-in starts and where Google sends you back
- Google sends you back to the same address you started from. Django builds the
  return address from the address in your browser.
- Started on `http://127.0.0.1:8000` (the built app): Google returns to
  `http://127.0.0.1:8000/accounts/google/login/callback/`.
- Started on `http://127.0.0.1:5173` (the Vite dev server): Google returns to
  `http://127.0.0.1:5173/accounts/google/login/callback/`. The dev server
  passes `/api`, `/_allauth` and `/accounts/` on to Django, so Django still
  finishes the sign-in.
- Each address must be listed in step 3, otherwise Google answers
  `redirect_uri_mismatch`.

## Use 127.0.0.1, not localhost
Use `127.0.0.1` in the browser, not `localhost`: the redirect URI registered
with Google uses `127.0.0.1`, and signing in from a `localhost` address fails
with a redirect URI mismatch.

## Troubleshooting
- **redirect_uri_mismatch:** the address you opened the app on (port 8000 or
  5173) has no matching URI in step 3, or you opened the app through `localhost`.
- **Access blocked / not a test user:** add your Gmail under Test users.
- **"Access is by invitation" in the app:** the email is not invited and not
  in `JOBTRACKER_ADMIN_EMAILS`, or Google did not report it as verified.
- **Google unreachable:** use the admin fallback at `/admin/` (see the README).
