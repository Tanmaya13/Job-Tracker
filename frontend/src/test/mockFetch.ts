import { vi } from "vitest";

type Route = unknown | ((body: any) => unknown) | { status: number; body: unknown };
export type Call = { method: string; url: string; body: any; headers: Record<string, string> };

// Replaces fetch with a fake. Keys look like "POST /api/v1/application/list".
// A route value is a response body, a function(body) returning one, or {status, body}.
export function mockFetch(routes: Record<string, Route>): Call[] {
  const calls: Call[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init: RequestInit = {}) => {
      const method = (init.method ?? "GET").toUpperCase();
      const headers = (init.headers ?? {}) as Record<string, string>;
      let body: any = init.body;
      if (typeof body === "string") body = JSON.parse(body);
      calls.push({ method, url, body, headers });

      const key = `${method} ${url}`;
      if (!(key in routes)) throw new Error(`mockFetch: no route for "${key}"`);
      let route = routes[key];
      if (typeof route === "function") route = route(body);

      let status = 200;
      let payload = route;
      if (route && typeof route === "object" && "status" in route && "body" in route) {
        status = (route as { status: number }).status;
        payload = (route as { body: unknown }).body;
      }
      return new Response(payload === undefined ? null : JSON.stringify(payload), {
        status,
        headers: { "Content-Type": "application/json" },
      });
    }),
  );
  return calls;
}
