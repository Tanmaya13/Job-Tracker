import { afterEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes, useLocation } from "react-router";
import QuickAddModal from "./QuickAddModal";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";

const COMPANIES = "POST /api/v1/company/list";
const CREATE = "POST /api/v1/application";
const REMINDER = "POST /api/v1/reminder";

const companies = { count: 1, results: [{ id: 1, name: "Acme" }] };
const created = (offerFollowUp: boolean) => ({
  message: "Application added",
  data: { id: 42, company: { id: 1, name: "Acme" }, role_title: "Engineer" },
  offer_follow_up: offerFollowUp,
});

// Shows the router's location key, which changes on every navigation (the detail page reloads on it).
function ApplicationPage() {
  return (
    <>
      <h1>Application page</h1>
      <p data-testid="location-key">{useLocation().key}</p>
    </>
  );
}

// The modal sits outside the routes, like in Layout, so it stays mounted after the quick add navigates.
function page(refreshMe = async () => {}) {
  return renderPage(
    <>
      <QuickAddModal show onClose={() => {}} />
      <Routes>
        <Route path="/" element={null} />
        <Route path="/applications/:id" element={<ApplicationPage />} />
      </Routes>
    </>,
    { refreshMe },
  );
}

async function fill(company: string, role: string) {
  await userEvent.type(screen.getByLabelText("Company"), company);
  await userEvent.type(screen.getByLabelText("Role"), role);
}

describe("QuickAddModal", () => {
  afterEach(() => vi.useRealTimers());

  it("needs_company_and_role", async () => {
    const calls = mockFetch({ [COMPANIES]: companies });
    page();
    await userEvent.type(screen.getByLabelText("Company"), "Acme");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Company and role are required");
    expect(calls.filter((c) => c.url.endsWith("/application"))).toHaveLength(0);
  });

  it("double_click_save_sends_one_request", async () => {
    const calls = mockFetch({ [COMPANIES]: companies, [CREATE]: created(false) });
    page();
    await fill("Acme", "Engineer");
    await userEvent.dblClick(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("Application page")).toBeInTheDocument();
    expect(calls.filter((c) => c.method === "POST" && c.url.endsWith("/application"))).toHaveLength(1);
  });

  it("offers_follow_up_and_adds_reminder_with_ten_day_due_date", async () => {
    vi.useFakeTimers({ toFake: ["Date"], now: new Date("2026-12-03T10:00:00Z") });
    const calls = mockFetch({ [COMPANIES]: companies, [CREATE]: created(true), [REMINDER]: { message: "ok" } });
    let refreshed = 0;
    page(async () => {
      refreshed += 1;
    });
    await fill("Acme", "Engineer");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("Add follow-up reminder in 10 days?")).toBeInTheDocument();
    expect(calls.find((c) => c.url.endsWith("/application"))?.body).toEqual({
      company_name: "Acme",
      role_title: "Engineer",
    });

    const keyBefore = screen.getByTestId("location-key").textContent;
    window.history.pushState({}, "", "/applications/42"); // MemoryRouter does not move the real URL
    await userEvent.click(screen.getByRole("button", { name: "Add" }));
    // The open application page is told to reload (new location key) so its Reminders card shows the new reminder.
    await waitFor(() => expect(screen.getByTestId("location-key").textContent).not.toBe(keyBefore));
    expect(await screen.findByText("Reminder added")).toBeInTheDocument();
    const reminder = calls.find((c) => c.url.endsWith("/reminder"));
    expect(reminder?.body).toEqual({
      application_id: 42,
      title: "Follow up · Acme",
      due_at: "2026-12-13T10:00:00.000Z",
    });
    expect(refreshed).toBe(1);
  });

  it("api_error_keeps_typed_values_and_shows_message", async () => {
    mockFetch({
      [COMPANIES]: companies,
      [CREATE]: { status: 400, body: { message: "Company name is too long" } },
    });
    page();
    await fill("Acme", "Engineer");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Company name is too long");
    expect(screen.getByLabelText("Company")).toHaveValue("Acme");
    expect(screen.getByLabelText("Role")).toHaveValue("Engineer");
    await waitFor(() => expect(screen.getByRole("button", { name: "Save" })).toBeEnabled());
  });
});
