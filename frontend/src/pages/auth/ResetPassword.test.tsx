import { describe, expect, it } from "vitest";
import { Route, Routes } from "react-router";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ResetPassword from "./ResetPassword";
import { mockFetch } from "../../test/mockFetch";
import { renderPage } from "../../test/renderPage";

describe("ResetPassword", () => {
  it("bad_or_used_key_shows_the_message", async () => {
    mockFetch({
      "POST /_allauth/browser/v1/auth/password/reset": {
        status: 400,
        body: { status: 400, errors: [{ message: "The password reset token was invalid.", param: "key" }] },
      },
    });
    renderPage(
      <Routes>
        <Route path="/reset-password/:key" element={<ResetPassword />} />
      </Routes>,
      { route: "/reset-password/old-key", me: null },
    );
    await userEvent.type(screen.getByLabelText("New password"), "new-secret-1");
    await userEvent.type(screen.getByLabelText("Confirm password"), "new-secret-1");
    await userEvent.click(screen.getByRole("button", { name: "Change password" }));
    expect(await screen.findByText("The password reset token was invalid.")).toBeInTheDocument();
  });
});
