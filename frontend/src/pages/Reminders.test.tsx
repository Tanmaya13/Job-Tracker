import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Reminders from "./Reminders";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";
import type { Reminder } from "../types";

function reminder(id: number, title: string, done = false): Reminder {
  return {
    id,
    application: { id: 3, company_name: "Acme", role_title: "Engineer" },
    title,
    due_at: "2026-12-05T09:00:00Z",
    done,
  };
}

const LIST = "POST /api/v1/reminder/list";

function listRoute(state: Record<string, Reminder[]>) {
  return (body: { state: string }) => {
    const rows = state[body.state] ?? [];
    return { count: rows.length, results: rows };
  };
}

describe("Reminders", () => {
  it("reminders_loads_three_states_and_ticking_moves_row_and_refreshes_me", async () => {
    const state: Record<string, Reminder[]> = {
      overdue: [reminder(1, "Call Priya")],
      upcoming: [reminder(2, "Send resume")],
      done: [reminder(3, "Old task", true)],
    };
    const calls = mockFetch({
      [LIST]: listRoute(state),
      "POST /api/v1/application/list": { count: 0, results: [] },
      "PUT /api/v1/reminder/1": () => {
        state.done = [reminder(1, "Call Priya", true), ...state.done];
        state.overdue = [];
        return { message: "ok", data: {} };
      },
    });
    const refreshMe = vi.fn(async () => {});
    renderPage(<Reminders />, { refreshMe });

    await screen.findByText("Call Priya");
    expect(screen.getByText("Send resume")).toBeInTheDocument();
    const listBodies = calls.filter((c) => c.url.endsWith("reminder/list")).map((c) => c.body);
    expect(listBodies).toEqual([
      { state: "overdue", page_size: 200, order_by: "due_at", order_type: "asc" },
      { state: "upcoming", page_size: 200, order_by: "due_at", order_type: "asc" },
      { state: "done", page_size: 200, order_by: "due_at", order_type: "desc" },
    ]);
    // Done is collapsed by default.
    expect(screen.queryByText("Old task")).not.toBeInTheDocument();

    await userEvent.click(screen.getByLabelText("Mark Call Priya done"));
    await waitFor(() => expect(refreshMe).toHaveBeenCalled());
    await userEvent.click(await screen.findByRole("button", { name: /Done/ }));
    expect(await screen.findByText("Old task")).toBeInTheDocument();
    expect(screen.getByLabelText("Mark Call Priya not done")).toBeChecked();
  });

  it("standalone_reminder_sends_null_application", async () => {
    const calls = mockFetch({
      [LIST]: listRoute({}),
      "POST /api/v1/application/list": { count: 0, results: [] },
      "POST /api/v1/reminder": { message: "ok", data: {} },
    });
    renderPage(<Reminders />);
    await screen.findByLabelText("Title");
    await userEvent.type(screen.getByLabelText("Title"), "Renew passport");
    await userEvent.type(screen.getByLabelText("Due date and time"), "2026-12-10T10:00");
    await userEvent.click(screen.getByRole("button", { name: "Add reminder" }));
    await waitFor(() => expect(calls.some((c) => c.method === "POST" && c.url.endsWith("/reminder"))).toBe(true));
    const post = calls.find((c) => c.method === "POST" && c.url.endsWith("/reminder"))!;
    expect(post.body).toEqual({ application_id: null, title: "Renew passport", due_at: "2026-12-10T10:00" });
  });
});
