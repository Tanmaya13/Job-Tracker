# Google sign-in setup

Jobs Tracker signs you in with your Google account. This is a one-time setup in
Google Cloud. Testing mode is enough for a single user, so you never need to
publish the app or go through Google's verification.

## 1. Create a Google Cloud project
1. Go to https://console.cloud.google.com/ and sign in with your Google account.
2. Create a new project (for example "Jobs Tracker") and select it.

## 2. Set up the OAuth consent screen
1. Open **APIs & Services → OAuth consent screen**.
2. Choose user type **External** and fill in the app name and your email.
3. Leave the publishing status as **Testing**.
4. Under **Test users**, add your Gmail address. Only listed test users can
   sign in while the app is in Testing mode.

## 3. Create the OAuth client
1. Open **APIs & Services → Credentials → Create credentials → OAuth client ID**.
2. Application type: **Web application**.
3. Under **Authorised redirect URIs**, add exactly:
   `http://127.0.0.1:8000/accounts/google/login/callback/`
4. Create it and copy the **client ID** and **client secret**.

## 4. Put the keys in `.env`
Copy `.env.example` to `.env` if you have not already, then set:

```
GOOGLE_CLIENT_ID=<your client ID>
GOOGLE_CLIENT_SECRET=<your client secret>
```

## 5. Set the allowed email
In `.env`, list the Gmail address(es) allowed to sign in, separated by commas:

```
JOBTRACKER_ALLOWED_EMAILS=you@gmail.com
```

Google must report the address as verified, otherwise sign-in is refused.

## Use 127.0.0.1, not localhost
The browser address must be exactly `http://127.0.0.1:8000`. Do not use
`localhost`: the redirect URI registered with Google uses `127.0.0.1`, and
signing in from a `localhost` address fails with a redirect URI mismatch.

## Troubleshooting
- **redirect_uri_mismatch:** the URI in Google Cloud differs from the one
  above, or you opened the app through `localhost`.
- **Access blocked / not a test user:** add your Gmail under Test users.
- **Access denied page in the app:** the email is not in
  `JOBTRACKER_ALLOWED_EMAILS`.
- **Google unreachable:** use the admin fallback at `/admin/` (see the README).
