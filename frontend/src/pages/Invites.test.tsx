import { describe, expect, it } from "vitest";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Invites from "./Invites";
import { mockFetch } from "../test/mockFetch";
import { renderPage, testUser } from "../test/renderPage";

describe("Invites", () => {
  it("invites_revoke_hidden_for_joined_and_deactivate_calls_api", async () => {
    const calls = mockFetch({
      "POST /api/v1/invite/list": {
        count: 2,
        results: [
          { id: 1, email: "new@x.com", invited_by: "me@example.com", joined: false, created_on: "2026-11-01T10:00:00+05:30" },
          { id: 2, email: "old@x.com", invited_by: "me@example.com", joined: true, created_on: "2026-10-01T10:00:00+05:30" },
        ],
      },
      "POST /api/v1/user/list": {
        count: 1,
        results: [{ id: 7, email: "old@x.com", is_active: true, date_joined: "2026-10-02T10:00:00+05:30", last_login: null }],
      },
      "PUT /api/v1/user/7/active": { message: "User deactivated.", data: {} },
    });
    renderPage(<Invites />, { me: { ...testUser, is_staff: true } });
    await screen.findByText("new@x.com");
    expect(screen.getAllByRole("button", { name: /Revoke invite/ })).toHaveLength(1);
    expect(screen.getByRole("button", { name: "Revoke invite new@x.com" })).toBeInTheDocument();

    await userEvent.click(await screen.findByRole("button", { name: "Deactivate old@x.com" }));
    const dialog = await screen.findByRole("dialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Deactivate" }));
    await screen.findByText("User deactivated.");
    expect(calls.find((c) => c.method === "PUT")?.body).toEqual({ is_active: false });
  });
});
