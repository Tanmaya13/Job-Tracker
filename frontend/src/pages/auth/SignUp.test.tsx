import { describe, expect, it } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router";
import SignUp from "./SignUp";
import { mockFetch } from "../../test/mockFetch";
import { renderPage } from "../../test/renderPage";

const SIGNUP = "POST /_allauth/browser/v1/auth/signup";

function page() {
  return renderPage(
    <Routes>
      <Route path="/sign-up" element={<SignUp />} />
      <Route path="/verify-email" element={<h1>Check your inbox page</h1>} />
    </Routes>,
    { route: "/sign-up", me: null },
  );
}

async function fill(password: string, confirm: string) {
  await userEvent.type(screen.getByLabelText("Email"), "new@b.com");
  await userEvent.type(screen.getByLabelText("Password"), password);
  await userEvent.type(screen.getByLabelText("Confirm password"), confirm);
  await userEvent.click(screen.getByRole("button", { name: "Create account" }));
}

describe("SignUp", () => {
  it("password_mismatch_blocks_submit_without_a_request", async () => {
    const calls = mockFetch({});
    page();
    await fill("one-password-1", "other-password-2");
    expect(await screen.findByText("Passwords do not match.")).toBeInTheDocument();
    expect(calls).toHaveLength(0);
  });

  it("invite_only_error_shows_under_email", async () => {
    mockFetch({
      [SIGNUP]: {
        status: 400,
        body: { status: 400, errors: [{ message: "Access is by invitation. Ask the owner to invite this email.", param: "email" }] },
      },
    });
    page();
    await fill("same-password-1", "same-password-1");
    expect(await screen.findByText("Access is by invitation. Ask the owner to invite this email.")).toBeInTheDocument();
  });

  it("pending_verification_goes_to_check_inbox_page", async () => {
    mockFetch({
      [SIGNUP]: { status: 401, body: { status: 401, data: { flows: [{ id: "verify_email", is_pending: true }] } } },
    });
    page();
    await fill("same-password-1", "same-password-1");
    expect(await screen.findByText("Check your inbox page")).toBeInTheDocument();
  });
});
