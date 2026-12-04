// Starts an isolated Django for the e2e tests: its own empty data folder, port 8001.
// It never touches the owner's real data folder or dev server.
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, rmSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const frontend = path.resolve(here, "..");
const backend = path.resolve(frontend, "..", "backend");
const dataDir = path.resolve(here, ".data");

const python =
  process.env.E2E_PYTHON ??
  (process.platform === "win32"
    ? path.resolve(frontend, "../.venv/Scripts/python.exe")
    : path.resolve(frontend, "../.venv/bin/python"));

rmSync(dataDir, { recursive: true, force: true });
mkdirSync(dataDir, { recursive: true });

// Django reads the owner's .env too, and real environment variables win over it. So every setting
// in settings.py gets an explicit safe value here: nothing from .env (mail server, Google keys,
// secure cookies...) can reach the test server, and no real mail can be sent.
const env = {
  ...process.env,
  JOBTRACKER_DATA_DIR: dataDir,
  DEBUG: "True",
  DJANGO_SECRET_KEY: "e2e-only",
  ALLOWED_HOSTS: "127.0.0.1,localhost",
  CSRF_TRUSTED_ORIGINS: "http://127.0.0.1:5174",
  FRONTEND_URL: "http://127.0.0.1:5174",
  GOOGLE_CLIENT_ID: "",
  GOOGLE_CLIENT_SECRET: "",
  JOBTRACKER_ADMIN_EMAILS: "",
  JOBTRACKER_ALLOWED_EMAILS: "",
  EMAIL_HOST: "", // with DEBUG=True mail goes to the console backend anyway, nothing is sent
  EMAIL_PORT: "",
  EMAIL_HOST_USER: "",
  EMAIL_HOST_PASSWORD: "",
  EMAIL_USE_TLS: "False",
  DEFAULT_FROM_EMAIL: "e2e@example.com",
  SESSION_COOKIE_SECURE: "False",
  CSRF_COOKIE_SECURE: "False",
  SECURE_SSL_REDIRECT: "False",
  BEHIND_HTTPS_PROXY: "False",
  SECURE_HSTS_SECONDS: "0",
};

function fail(step, error) {
  const hint = error?.code === "ENOENT" ? ` Python not found at ${python}: create the .venv or set E2E_PYTHON.` : "";
  console.error(`e2e backend: ${step} failed.${hint}${error?.message ? ` (${error.message})` : ""}`);
  process.exit(1);
}

function manage(step, ...args) {
  const result = spawnSync(python, ["manage.py", ...args], { cwd: backend, env, stdio: "inherit" });
  if (result.error) fail(step, result.error);
  if (result.status !== 0) fail(`${step} (exit code ${result.status})`);
}

manage("migrate", "migrate", "--noinput");
// The e2e email and password are also in e2e/helpers.ts: change both together.
manage("create_verified_user", "create_verified_user", "--email", "e2e@example.com", "--password", "E2e-pass-12345");

// --noreload keeps it a single process, so stopping it stops Django.
const server = spawn(python, ["manage.py", "runserver", "127.0.0.1:8001", "--noreload"], {
  cwd: backend,
  env,
  stdio: "inherit",
});
server.on("error", (error) => fail("runserver", error));
server.on("exit", (code) => process.exit(code ?? 0));
for (const signal of ["SIGTERM", "SIGINT"]) {
  process.on(signal, () => server.kill());
}
process.on("exit", () => server.kill());
