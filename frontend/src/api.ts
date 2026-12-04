import { GENERIC_ERROR, SESSION_ENDED } from "./constants";

export class ApiError extends Error {
  status: number;
  fieldErrors: Record<string, string[]>;

  constructor(status: number, message: string, fieldErrors: Record<string, string[]> = {}) {
    super(message);
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

// The message to show the user for any error caught in a page.
export function errorMessage(e: unknown): string {
  return e instanceof ApiError ? e.message : GENERIC_ERROR;
}

// Django rotates the CSRF cookie at sign-in, so read it fresh on every request.
export function readCsrfCookie(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]*)/);
  return match ? decodeURIComponent(match[1]) : "";
}

let onUnauthorized: () => void = () => {};

// A 401 from /api/v1 means "signed out". The handler sends the user to sign-in.
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn;
}

async function request<T>(method: string, path: string, body?: unknown, isForm = false): Promise<T> {
  const headers: Record<string, string> = {};
  if (method !== "GET") headers["X-CSRFToken"] = readCsrfCookie();
  let payload: BodyInit | undefined;
  if (isForm) {
    payload = body as FormData; // the browser sets the multipart header itself
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  const response = await fetch(`/api/v1/${path}`, {
    method,
    headers,
    body: payload,
    credentials: "same-origin",
  });

  // The body is not always JSON (for example a proxy error page).
  let data: any = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    if (response.status === 401) {
      onUnauthorized();
      throw new ApiError(401, SESSION_ENDED);
    }
    const fieldErrors = data && typeof data.error === "object" && data.error !== null ? data.error : {};
    throw new ApiError(response.status, data?.message ?? GENERIC_ERROR, fieldErrors);
  }
  return data as T;
}

export const api = {
  get: <T>(path: string) => request<T>("GET", path),
  post: <T>(path: string, body?: unknown) => request<T>("POST", path, body),
  put: <T>(path: string, body: unknown) => request<T>("PUT", path, body),
  del: <T>(path: string) => request<T>("DELETE", path),
  upload: <T>(path: string, formData: FormData) => request<T>("POST", path, formData, true),
};

// Called once at start-up so the csrftoken cookie exists before the first POST.
export async function ensureCsrf(): Promise<void> {
  await api.get("csrf");
}
