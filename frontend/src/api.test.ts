import { describe, it, expect, vi } from "vitest";
import { api, ApiError, setUnauthorizedHandler } from "./api";
import { mockFetch } from "./test/mockFetch";

describe("api", () => {
  it("sends_csrf_header_read_from_cookie_at_request_time", async () => {
    const calls = mockFetch({ "POST /api/v1/thing": { ok: true } });
    document.cookie = "csrftoken=a";
    await api.post("thing", {});
    document.cookie = "csrftoken=b";
    await api.post("thing", {});
    expect(calls[0].headers["X-CSRFToken"]).toBe("a");
    expect(calls[1].headers["X-CSRFToken"]).toBe("b");
  });

  it("get_sends_no_csrf_header", async () => {
    const calls = mockFetch({ "GET /api/v1/thing": { ok: true } });
    await api.get("thing");
    expect(calls[0].headers["X-CSRFToken"]).toBeUndefined();
  });

  it("400_throws_api_error_with_message_and_field_errors", async () => {
    const msg = "Date applied cannot be in the future.";
    mockFetch({
      "POST /api/v1/thing": {
        status: 400,
        body: { message: msg, error: { date_applied: [msg] } },
      },
    });
    const err = (await api.post("thing", {}).catch((e) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(400);
    expect(err.message).toBe(msg);
    expect(err.fieldErrors.date_applied).toEqual([msg]);
  });

  it("401_calls_unauthorized_handler_then_throws", async () => {
    mockFetch({ "GET /api/v1/thing": { status: 401, body: { message: "No" } } });
    const order: string[] = [];
    setUnauthorizedHandler(() => order.push("handler"));
    await api.get("thing").catch(() => order.push("thrown"));
    expect(order).toEqual(["handler", "thrown"]);
    setUnauthorizedHandler(() => {});
  });

  it("non_json_500_throws_generic_message", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("<html>boom</html>", { status: 500 })),
    );
    const err = (await api.get("thing").catch((e) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(500);
    expect(err.message).toBe("Something went wrong. Please try again.");
    expect(err.fieldErrors).toEqual({});
  });

  it("upload_sends_form_data_without_json_content_type", async () => {
    const calls = mockFetch({ "POST /api/v1/resume": { ok: true } });
    const form = new FormData();
    form.append("label", "CV");
    await api.upload("resume", form);
    expect(calls[0].body).toBeInstanceOf(FormData);
    expect(calls[0].headers["Content-Type"]).toBeUndefined();
  });
});
