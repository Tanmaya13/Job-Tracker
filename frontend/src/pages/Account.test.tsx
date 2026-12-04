import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Account from "./Account";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";

const providers = { status: 200, data: [] };

describe("Account", () => {
  it("delete_account_needs_matching_email_and_signs_out", async () => {
    const calls = mockFetch({
      "GET /_allauth/browser/v1/account/providers": providers,
      "POST /api/v1/account/delete": { message: "Deleted" },
    });
    const signOut = vi.fn(async () => {});
    renderPage(<Account />, { signOut });
    await userEvent.click(await screen.findByRole("button", { name: "Delete my account" }));

    const confirm = screen.getByRole("button", { name: "Delete account permanently" });
    expect(confirm).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Type your email to confirm"), "wrong@example.com");
    expect(confirm).toBeDisabled();

    await userEvent.clear(screen.getByLabelText("Type your email to confirm"));
    await userEvent.type(screen.getByLabelText("Type your email to confirm"), " ME@example.com ");
    expect(confirm).toBeEnabled();
    await userEvent.click(confirm);

    expect(await screen.findByText("Your account and data were deleted.")).toBeInTheDocument();
    expect(signOut).toHaveBeenCalled();
    expect(calls.find((c) => c.url === "/api/v1/account/delete")?.body).toEqual({ confirm_email: "me@example.com" });
  });

  it("change_password_when_signed_out_shows_no_success_and_refreshes_me", async () => {
    mockFetch({
      "GET /_allauth/browser/v1/account/providers": providers,
      "POST /_allauth/browser/v1/account/password/change": { status: 401, body: { status: 401 } },
    });
    const refreshMe = vi.fn(async () => {});
    renderPage(<Account />, { refreshMe });
    await userEvent.type(await screen.findByLabelText(/Current password/), "old");
    await userEvent.type(screen.getByLabelText("New password"), "new-secret-1");
    await userEvent.type(screen.getByLabelText("Confirm new password"), "new-secret-1");
    await userEvent.click(screen.getByRole("button", { name: "Change password" }));
    await waitFor(() => expect(refreshMe).toHaveBeenCalled());
    expect(screen.queryByText("Password changed.")).not.toBeInTheDocument();
  });

  it("change_password_errors_show_under_fields", async () => {
    mockFetch({
      "GET /_allauth/browser/v1/account/providers": providers,
      "POST /_allauth/browser/v1/account/password/change": {
        status: 400,
        body: {
          status: 400,
          errors: [
            { message: "Incorrect password.", param: "current_password" },
            { message: "Password too short.", param: "new_password" },
          ],
        },
      },
    });
    renderPage(<Account />);
    await userEvent.type(await screen.findByLabelText(/Current password/), "old");
    await userEvent.type(screen.getByLabelText("New password"), "abc");
    await userEvent.type(screen.getByLabelText("Confirm new password"), "abc");
    await userEvent.click(screen.getByRole("button", { name: "Change password" }));
    expect(await screen.findByText("Incorrect password.")).toBeInTheDocument();
    expect(screen.getByText("Password too short.")).toBeInTheDocument();
  });
});
