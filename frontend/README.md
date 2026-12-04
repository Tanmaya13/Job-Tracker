# Jobs Tracker: frontend (React)

The web app people use: React, TypeScript and Bootstrap, built with Vite. It
talks to the Django backend, so set up and start the backend first:
[../backend/README.md](../backend/README.md).

All commands below run in the `frontend` folder.

## 1. Install Node.js

You need Node.js **20.19 or newer** (22 LTS or later is recommended). Check with
`node -v`. npm comes with Node.

| System  | How to install |
|---------|----------------|
| Windows | Download the LTS installer from https://nodejs.org. Or: `winget install OpenJS.NodeJS.LTS` |
| Ubuntu  | Ubuntu's own `nodejs` package is too old. Use nvm: `curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh \| bash`, open a new terminal, then `nvm install --lts` |
| macOS   | `brew install node` (install Homebrew first from https://brew.sh) |

Open a new terminal after installing so `node` and `npm` are found.

## 2. Install the packages

```
cd frontend
npm install
```

Run it again whenever `package.json` changes.

## 3. Run the app in development

Keep the backend running (`python manage.py runserver` in `backend/`), then in a
second terminal:

```
cd frontend
npm run dev
```

Open **http://127.0.0.1:5173**. The page reloads by itself when you change the
code. The dev server passes `/api`, `/_allauth` (sign-in) and `/accounts/`
(Google's return address) on to Django at http://127.0.0.1:8000, so both must
be running.

- Use `127.0.0.1`, not `localhost`, or Google sign-in fails.
- Google sign-in from port 5173 needs
  `http://127.0.0.1:5173/accounts/google/login/callback/` in Google Cloud (see
  [../documentation/google-oauth-setup.md](../documentation/google-oauth-setup.md)).

## 4. Build the app (how a host serves it)

```
cd frontend
npm run build
```

This writes the finished app to `frontend/dist`. Django serves it itself:
restart `runserver` and open **http://127.0.0.1:8000**, with no Vite server
needed. On a phone or desktop, the browser offers to install it as an app.

## Checks and tests

| Command | What it does |
|---------|--------------|
| `npm run lint` | Type-checks the code |
| `npm test` | Unit tests (Vitest) |
| `npm run e2e` | End-to-end tests in a real browser (Playwright) |

The end-to-end tests start their own Django (port 8001) and Vite (port 5174)
with a throw-away database in `frontend/e2e/.data`, so they never touch your
real data or a server you already have running. They need the backend's
`.venv` set up first ([../backend/README.md](../backend/README.md), step 2).

The first time, install the test browser:

```
npx playwright install chromium
```

On Ubuntu, Playwright may also need system libraries:
`npx playwright install --with-deps chromium`. To use the Chrome you already
have instead, set `E2E_CHANNEL=chrome`:

| System          | Command |
|-----------------|---------|
| Windows (PowerShell) | `$env:E2E_CHANNEL="chrome"; npm run e2e` |
| Ubuntu / macOS  | `E2E_CHANNEL=chrome npm run e2e` |

If your Python environment is not in `../.venv`, point the tests at it with
`E2E_PYTHON` (the full path to its `python` program).

## Common problems

- **The page shows "Something went wrong" or nothing loads**: the backend isn't
  running, or it shows an error in its terminal. Start or check it.
- **`npm` or `node` not found**: open a new terminal after installing Node.js.
- **Vite says the Node version is too old**: install Node 22 LTS (step 1).
- **Port 5173 is already in use**: another `npm run dev` is still running. Close
  it, or stop the process using that port.
