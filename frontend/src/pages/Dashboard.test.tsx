import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import DashboardPage from "./Dashboard";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";
import type { Dashboard } from "../types";

// Each fake chart prints its props as JSON under its `id`, so a test can read what the page passed in.
vi.mock("react-chartjs-2", () => {
  const fake = (props: any) => (
    <pre data-testid={props.id}>{JSON.stringify({ data: props.data, options: props.options })}</pre>
  );
  return { Chart: fake, Bar: fake, Doughnut: fake };
});

const base: Dashboard = {
  greeting: "Good morning, Asha",
  today_label: "Thursday, 3 December",
  follow_ups_due: 2,
  countdown: {
    hunt_start: "2026-10-01",
    days_since_hunt: 63,
    last_working_day: "2027-01-15",
    notice_state: "serving",
    days_remaining: 43,
    working_days_remaining: 30,
    progress_pct: 52,
    total_days: 90,
  },
  kpis: {
    active: 12,
    applied_this_week: 4,
    interviews_this_week: 3,
    interviews_last_week: 1,
    response_rate: 25.4,
    response_rate_delta: 5,
    offers: 1,
    next_decision_days: 6,
  },
  funnel: [
    { status: "applied", label: "Applied", count: 10, avg_days: 4 },
    { status: "screening", label: "Screening", count: 3, avg_days: null },
  ],
  charts: {
    weekly: [
      { week_start: "2026-11-23", applied: 5, responses: 1 },
      { week_start: "2026-11-30", applied: 7, responses: 2 },
    ],
    callback: [
      { source: "linkedin", label: "LinkedIn", rate: 30, applied: 10 },
      { source: "naukri", label: "Naukri", rate: null, applied: 0 },
    ],
    breakdown: [
      { key: "active", label: "Active", count: 12 },
      { key: "rejected", label: "Rejected", count: 3 },
    ],
  },
  today: [
    { kind: "overdue", title: "Follow up · Razorpay", when_label: "overdue 2d", application_id: 7 },
    { kind: "reminder", title: "Call recruiter", when_label: "4:00 PM", application_id: null },
  ],
};

function chartProps(testId: string) {
  return JSON.parse(screen.getByTestId(testId).textContent ?? "{}");
}

describe("Dashboard", () => {
  it("renders_strip_values_and_week_chips", async () => {
    mockFetch({ "GET /api/v1/dashboard": base });
    renderPage(<DashboardPage />);
    expect(await screen.findByText("Good morning, Asha")).toBeInTheDocument();
    expect(screen.getByText(/Thursday, 3 December · 2 follow-ups due/)).toBeInTheDocument();
    expect(screen.queryByText(/1 follow-up due/)).toBeNull();
    expect(screen.getByText("63")).toBeInTheDocument();
    expect(screen.getByText("15 Jan 2027")).toBeInTheDocument();
    expect(screen.getByText("43")).toBeInTheDocument();
    expect(screen.getByText("/90 d")).toBeInTheDocument();
    expect(screen.getByText("30 working days")).toBeInTheDocument();
    expect(screen.getByText("+4")).toBeInTheDocument(); // applied this week
    expect(screen.getByText("last week 1")).toBeInTheDocument();
    expect(screen.getByText("25%")).toBeInTheDocument();
    expect(screen.getByText("decision in 6 d")).toBeInTheDocument();
    // chart data: weekly bar is the applied counts, labels have no year
    const bar = chartProps("weekly");
    expect(bar.data.datasets[0].data).toEqual([5, 7]);
    expect(bar.data.labels).toEqual(["23 Nov", "30 Nov"]);
    // null callback rate plots as 0
    expect(chartProps("callback").data.datasets[0].data).toEqual([30, 0]);
  });

  it("negative_response_delta_is_red_and_signed", async () => {
    const payload = { ...base, kpis: { ...base.kpis, response_rate_delta: -3 } };
    mockFetch({ "GET /api/v1/dashboard": payload });
    renderPage(<DashboardPage />);
    const chip = await screen.findByText("-3 pts");
    expect(chip).toHaveStyle({ color: "#BA1A1A", background: "#FDECEC" });
  });

  it("not_resigned_and_null_values_show_calm_text", async () => {
    const empty: Dashboard = {
      ...base,
      follow_ups_due: 0,
      countdown: {
        hunt_start: null,
        days_since_hunt: null,
        last_working_day: null,
        notice_state: "not_resigned",
        days_remaining: null,
        working_days_remaining: null,
        progress_pct: 0,
        total_days: null,
      },
      kpis: { ...base.kpis, active: 0, response_rate: null, response_rate_delta: null, next_decision_days: null, offers: 0 },
      funnel: [],
      charts: { weekly: [], callback: [], breakdown: [] },
      today: [],
    };
    mockFetch({ "GET /api/v1/dashboard": empty });
    const { container } = renderPage(<DashboardPage />);
    expect(await screen.findByText("Nothing needs you today.")).toBeInTheDocument();
    expect(screen.getByText("Not resigned yet")).toBeInTheDocument();
    expect(container.textContent).not.toMatch(/NaN|undefined|null/);
  });

  it("today_rows_link_to_their_application", async () => {
    mockFetch({ "GET /api/v1/dashboard": base });
    renderPage(<DashboardPage />);
    const link = await screen.findByRole("link", { name: "Follow up · Razorpay" });
    expect(link).toHaveAttribute("href", "/applications/7");
    expect(screen.getByText("Overdue 2d")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Call recruiter" })).toBeNull();
    expect(screen.getByText("Call recruiter")).toBeInTheDocument();
  });

  it("error_shows_try_again_which_reloads", async () => {
    let calls = 0;
    mockFetch({
      "GET /api/v1/dashboard": () => {
        calls += 1;
        return calls === 1 ? { status: 500, body: { message: "Boom" } } : base;
      },
    });
    renderPage(<DashboardPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Try again" }));
    await waitFor(() => expect(screen.getByText("Good morning, Asha")).toBeInTheDocument());
    expect(calls).toBe(2);
  });
});
