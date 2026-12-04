import { describe, it, expect } from "vitest";
import { ApiError } from "./api";
import { login, changePassword } from "./auth";
import { mockFetch } from "./test/mockFetch";

describe("auth", () => {
  it("login_401_with_pending_verify_email_flow_is_returned_not_thrown", async () => {
    mockFetch({
      "POST /_allauth/browser/v1/auth/login": {
        status: 401,
        body: {
          status: 401,
          data: { flows: [{ id: "verify_email", is_pending: true }] },
          meta: { is_authenticated: false },
        },
      },
    });
    const res = await login("a@b.com", "pw");
    expect(res.status).toBe(401);
    expect(res.data.flows[0].id).toBe("verify_email");
  });

  it("login_400_throws_first_error_message", async () => {
    const message = "Access is by invitation. Ask the owner to invite this email.";
    mockFetch({
      "POST /_allauth/browser/v1/auth/login": {
        status: 400,
        body: { status: 400, errors: [{ message, param: "email" }] },
      },
    });
    const err = (await login("a@b.com", "pw").catch((e) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.message).toBe(message);
    expect(err.fieldErrors.email).toEqual([message]);
  });

  it("change_password_omits_empty_current_password", async () => {
    const calls = mockFetch({
      "POST /_allauth/browser/v1/account/password/change": { status: 200, body: { status: 200 } },
    });
    await changePassword("", "newpass123");
    expect(calls[0].body).toEqual({ new_password: "newpass123" });
    await changePassword("old", "newpass123");
    expect(calls[1].body).toEqual({
      current_password: "old",
      new_password: "newpass123",
    });
  });
});
