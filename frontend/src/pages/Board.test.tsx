import { describe, expect, it, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import BoardPage from "./Board";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";
import type { Board } from "../types";

const card = (id: number, company: string, extra = {}) => ({
  id,
  company_name: company,
  role_title: "Engineer",
  source: "linkedin",
  priority: "med",
  days_in_stage: 3,
  ...extra,
});

function board(): Board {
  return {
    columns: [
      { status: "wishlist", label: "Wishlist", applications: [card(1, "Acme", { priority: "high", days_in_stage: 1 })] },
      { status: "applied", label: "Applied", applications: [] },
      { status: "screening", label: "Screening", applications: [] },
    ],
  };
}

const column = (label: string) => screen.getByRole("region", { name: label, hidden: true });

describe("BoardPage", () => {
  it("renders_columns_cards_and_high_tag", async () => {
    mockFetch({ "GET /api/v1/board": board() });
    renderPage(<BoardPage />);

    expect(await screen.findByText("Acme")).toBeInTheDocument();
    const wishlist = column("Wishlist");
    expect(within(wishlist).getByText("HIGH")).toBeInTheDocument();
    expect(within(wishlist).getByText("LinkedIn · 1 day")).toBeInTheDocument();
    expect(within(column("Applied")).queryByText("Acme")).not.toBeInTheDocument();
  });

  it("filters_go_into_the_board_request", async () => {
    const calls = mockFetch({
      "GET /api/v1/board": board(),
      "GET /api/v1/board?source=linkedin&priority=high&show_closed=1": board(),
    });
    renderPage(<BoardPage />);
    await screen.findByText("Acme");

    await userEvent.selectOptions(screen.getByLabelText("Source"), "linkedin");
    await userEvent.selectOptions(screen.getByLabelText("Priority"), "high");
    await userEvent.click(screen.getByLabelText("Show closed"));

    await waitFor(() =>
      expect(calls.map((c) => c.url)).toContain("/api/v1/board?source=linkedin&priority=high&show_closed=1"),
    );
  });

  it("move_to_updates_column_and_calls_status_api", async () => {
    const calls = mockFetch({
      "GET /api/v1/board": board(),
      "POST /api/v1/application/1/status": { message: "Moved", data: {}, follow_up: null },
    });
    renderPage(<BoardPage />);
    await screen.findByText("Acme");

    await userEvent.selectOptions(screen.getByLabelText("Move Acme to another stage"), "screening");

    await waitFor(() => expect(within(column("Screening")).getByText("Acme")).toBeInTheDocument());
    expect(within(column("Wishlist")).queryByText("Acme")).not.toBeInTheDocument();
    const post = calls.find((c) => c.method === "POST");
    expect(post?.body).toEqual({ status: "screening" });
  });

  it("failed_move_returns_card_and_shows_error", async () => {
    mockFetch({
      "GET /api/v1/board": board(),
      "POST /api/v1/application/1/status": { status: 400, body: { message: "Nope", error: "Nope" } },
    });
    renderPage(<BoardPage />);
    await screen.findByText("Acme");

    await userEvent.selectOptions(screen.getByLabelText("Move Acme to another stage"), "screening");

    expect(await screen.findByText("Nope")).toBeInTheDocument();
    expect(within(column("Wishlist")).getByText("Acme")).toBeInTheDocument();
    expect(within(column("Screening")).queryByText("Acme")).not.toBeInTheDocument();
  });

  it("moving_to_applied_offers_follow_up_and_adds_reminder", async () => {
    let refreshed = 0;
    const calls = mockFetch({
      "GET /api/v1/board": board(),
      "POST /api/v1/application/1/status": {
        message: "Moved",
        data: {},
        follow_up: { title: "Follow up · Acme", due_at: "2026-12-13T10:00" },
      },
      "POST /api/v1/reminder": { message: "Added", data: {} },
    });
    renderPage(<BoardPage />, { refreshMe: async () => void refreshed++ });
    await screen.findByText("Acme");

    await userEvent.selectOptions(screen.getByLabelText("Move Acme to another stage"), "applied");
    expect(await screen.findByText("Add follow-up reminder in 10 days?")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Add" }));

    await waitFor(() => expect(refreshed).toBe(1));
    const reminder = calls.find((c) => c.url === "/api/v1/reminder");
    expect(reminder?.body).toEqual({ application_id: 1, title: "Follow up · Acme", due_at: "2026-12-13T10:00" });
  });

  it("empty_board_shows_quick_add_hint", async () => {
    mockFetch({
      "GET /api/v1/board": { columns: board().columns.map((c) => ({ ...c, applications: [] })) },
    });
    renderPage(<BoardPage />);

    expect(await screen.findByText("No applications yet")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Quick add" })).toBeInTheDocument();
    expect(column("Applied")).toBeInTheDocument();
  });

  it("second_move_survives_when_first_fails", async () => {
    let failFirst: () => void = () => {};
    const b = board();
    b.columns[0].applications.push(card(2, "Beta"));
    // Move 1 answers 400 after the second move; move 2 succeeds at once.
    const calls: string[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init: RequestInit = {}) => {
        const method = init.method ?? "GET";
        calls.push(`${method} ${url}`);
        const json = (status: number, body: unknown) =>
          new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
        if (method === "GET") return json(200, b);
        if (url.endsWith("/application/1/status"))
          return new Promise<Response>((resolve) => {
            failFirst = () => resolve(json(400, { message: "Nope", error: "Nope" }));
          });
        return json(200, { message: "Moved", data: {}, follow_up: null });
      }),
    );
    renderPage(<BoardPage />);
    await screen.findByText("Acme");

    await userEvent.selectOptions(screen.getByLabelText("Move Acme to another stage"), "screening");
    await userEvent.selectOptions(screen.getByLabelText("Move Beta to another stage"), "screening");
    await waitFor(() => expect(calls).toContain("POST /api/v1/application/2/status"));
    failFirst();

    await screen.findByText("Nope");
    expect(within(column("Wishlist")).getByText("Acme")).toBeInTheDocument();
    expect(within(column("Screening")).getByText("Beta")).toBeInTheDocument();
  });

  it("phone_column_falls_back_when_selected_closed_column_disappears", async () => {
    const closed: Board = {
      columns: [...board().columns, { status: "rejected", label: "Rejected", applications: [] }],
    };
    mockFetch({ "GET /api/v1/board": board(), "GET /api/v1/board?show_closed=1": closed });
    renderPage(<BoardPage />);
    await screen.findByText("Acme");
    await userEvent.click(screen.getByLabelText("Show closed"));
    await userEvent.click(await screen.findByRole("button", { name: "Rejected 0" }));
    await userEvent.click(screen.getByLabelText("Show closed"));

    await waitFor(() => expect(screen.queryByRole("button", { name: "Rejected 0" })).not.toBeInTheDocument());
    expect(screen.getByRole("button", { pressed: true })).toBeInTheDocument();
  });

  it("filters_with_no_match_show_filter_message", async () => {
    mockFetch({
      "GET /api/v1/board": board(),
      "GET /api/v1/board?source=naukri": { columns: board().columns.map((c) => ({ ...c, applications: [] })) },
    });
    renderPage(<BoardPage />);
    await screen.findByText("Acme");
    await userEvent.selectOptions(screen.getByLabelText("Source"), "naukri");

    expect(await screen.findByText("No applications match these filters")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Quick add" })).not.toBeInTheDocument();
  });
});
