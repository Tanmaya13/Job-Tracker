import { describe, expect, it } from "vitest";
import { screen } from "@testing-library/react";
import { Route, Routes } from "react-router";
import VerifyEmail from "./VerifyEmail";
import { mockFetch } from "../../test/mockFetch";
import { renderPage } from "../../test/renderPage";

const VERIFY = "POST /_allauth/browser/v1/auth/email/verify";

function page() {
  return renderPage(
    <Routes>
      <Route path="/verify-email/:key" element={<VerifyEmail />} />
    </Routes>,
    { route: "/verify-email/abc123", me: null },
  );
}

describe("VerifyEmail", () => {
  it("verifies_once_and_shows_sign_in_link", async () => {
    const calls = mockFetch({ [VERIFY]: { status: 401, body: { status: 401 } } });
    page();
    expect(await screen.findByText("Email verified. You can sign in now.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute("href", "/sign-in");
    expect(calls).toHaveLength(1);
    expect(calls[0].body).toEqual({ key: "abc123" });
  });

  it("bad_key_shows_expired_message", async () => {
    mockFetch({ [VERIFY]: { status: 400, body: { status: 400, errors: [{ message: "Invalid key" }] } } });
    page();
    expect(await screen.findByText("This link is invalid or has expired.")).toBeInTheDocument();
  });
});
