import { ApiError, readCsrfCookie } from "./api";
import { GENERIC_ERROR } from "./constants";

const BASE = "/_allauth/browser/v1";

export type AuthResponse = {
  status: number;
  data?: any;
  meta?: { is_authenticated?: boolean };
  errors?: { message: string; param?: string }[];
};

async function call(method: string, path: string, body?: unknown): Promise<AuthResponse> {
  const headers: Record<string, string> = {};
  if (method !== "GET") headers["X-CSRFToken"] = readCsrfCookie();
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const response = await fetch(BASE + path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "same-origin",
  });
  let data: AuthResponse | null = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  // allauth answers 401 for "not signed in" and for a pending step such as
  // verify_email. Both are normal results, so return them instead of throwing.
  if (response.status === 200 || response.status === 401) {
    return data ?? { status: response.status };
  }

  const errors = data?.errors ?? [];
  const fieldErrors: Record<string, string[]> = {};
  for (const e of errors) {
    if (e.param) (fieldErrors[e.param] ??= []).push(e.message);
  }
  throw new ApiError(response.status, errors[0]?.message ?? GENERIC_ERROR, fieldErrors);
}

export const getConfig = () => call("GET", "/config");
export const getSession = () => call("GET", "/auth/session");
export const login = (email: string, password: string) => call("POST", "/auth/login", { email, password });
export const signup = (email: string, password: string) => call("POST", "/auth/signup", { email, password });
export const logout = () => call("DELETE", "/auth/session");
export const verifyEmail = (key: string) => call("POST", "/auth/email/verify", { key });
export const requestPasswordReset = (email: string) => call("POST", "/auth/password/request", { email });
export const resetPassword = (key: string, password: string) =>
  call("POST", "/auth/password/reset", { key, password });

export function changePassword(current: string, next: string) {
  const body: Record<string, string> = { new_password: next };
  if (current) body.current_password = current;
  return call("POST", "/account/password/change", body);
}

export const listProviders = () => call("GET", "/account/providers");
export const disconnectProvider = (provider: string, account: string) =>
  call("DELETE", "/account/providers", { provider, account });

// Google sign-in is a full-page redirect, so it needs a real form submit, not fetch.
export function startGoogle(process: "login" | "connect") {
  const fields: Record<string, string> = {
    provider: "google",
    callback_url: window.location.origin + (process === "connect" ? "/account" : "/"),
    process,
    csrfmiddlewaretoken: readCsrfCookie(),
  };
  const form = document.createElement("form");
  form.method = "post";
  form.action = `${BASE}/auth/provider/redirect`;
  for (const [name, value] of Object.entries(fields)) {
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = name;
    input.value = value;
    form.appendChild(input);
  }
  document.body.appendChild(form);
  form.submit();
}
