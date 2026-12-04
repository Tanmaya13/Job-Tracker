import { describe, expect, it } from "vitest";
import { Route, Routes, useLocation } from "react-router";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ApplicationForm from "./ApplicationForm";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";
import { todayInAppZone } from "../format";
import type { Application } from "../types";

const base = {
  "POST /api/v1/company/list": { count: 1, results: [{ id: 1, name: "Acme" }] },
  "POST /api/v1/resume/list": { count: 1, results: [{ id: 7, label: "CV 2026", uploaded_on: "2026-01-01T00:00:00Z" }] },
  "POST /api/v1/contact/list": { count: 1, results: [{ id: 3, name: "Rita Recruiter" }] },
};

function existing(): Application {
  return {
    id: 5,
    company: { id: 1, name: "Acme" },
    role_title: "Engineer",
    job_url: "",
    source: "linkedin",
    date_applied: "2026-12-01",
    status: "screening",
    status_label: "Screening",
    location: "Pune",
    work_mode: "",
    salary_range: "",
    resume: { id: 7, label: "CV 2026" },
    priority: "high",
    notes: "",
    contact_ids: [3],
    created_on: "2026-12-01T05:00:00Z",
    modified_on: "2026-12-02T05:00:00Z",
  };
}

// Shows the router's location key, which changes on every navigation (the real detail page reloads on it).
function DetailPage() {
  return (
    <>
      <div>Detail page</div>
      <p data-testid="location-key">{useLocation().key}</p>
    </>
  );
}

function renderForm(route: string) {
  return renderPage(
    <Routes>
      <Route path="/applications/new" element={<ApplicationForm />} />
      <Route path="/applications/:id/edit" element={<ApplicationForm />} />
      <Route path="/applications/:id" element={<DetailPage />} />
    </Routes>,
    { route },
  );
}

async function fillRequired(company = "Acme", role = "Engineer") {
  await userEvent.type(await screen.findByLabelText("Company"), company);
  await userEvent.type(screen.getByLabelText("Role title"), role);
}

describe("ApplicationForm", () => {
  it("future_date_error_shows_under_date_and_keeps_values", async () => {
    mockFetch({
      ...base,
      "POST /api/v1/application": {
        status: 400,
        body: { message: "Date applied cannot be in the future.", error: { date_applied: ["Date applied cannot be in the future."] } },
      },
    });
    renderForm("/applications/new");
    await fillRequired("Globex", "Designer");

    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    const alerts = await screen.findAllByText("Date applied cannot be in the future.");
    expect(alerts).toHaveLength(2); // the alert at the top and the message under the field
    expect(screen.getByLabelText("Date applied")).toHaveAccessibleDescription("Date applied cannot be in the future.");
    expect(screen.getByLabelText("Company")).toHaveValue("Globex");
    expect(screen.getByLabelText("Role title")).toHaveValue("Designer");
    expect(screen.getByRole("button", { name: "Save" })).toBeEnabled();
  });

  it("edit_never_sends_status_and_sends_company_name", async () => {
    const calls = mockFetch({
      ...base,
      "GET /api/v1/application/5": existing(),
      "PUT /api/v1/application/5": { message: "Saved", data: existing() },
    });
    renderForm("/applications/5/edit");
    await waitFor(() => expect(screen.getByLabelText("Company")).toHaveValue("Acme"));
    expect(screen.queryByLabelText("Status")).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByText("Detail page")).toBeInTheDocument();
    const put = calls.find((c) => c.method === "PUT")!;
    expect(put.body).not.toHaveProperty("status");
    expect(put.body).toMatchObject({
      company_name: "Acme",
      role_title: "Engineer",
      resume_id: 7,
      contact_ids: [3],
      date_applied: "2026-12-01",
      work_mode: "",
    });
  });

  it("double_submit_sends_one_request", async () => {
    const calls = mockFetch({
      ...base,
      "POST /api/v1/application": { message: "Created", data: existing(), offer_follow_up: false },
    });
    renderForm("/applications/new");
    await fillRequired();

    const save = screen.getByRole("button", { name: "Save" });
    await userEvent.dblClick(save);

    await screen.findByText("Detail page");
    expect(calls.filter((c) => c.method === "POST" && c.url === "/api/v1/application")).toHaveLength(1);
  });

  it("new_with_status_applied_today_offers_follow_up", async () => {
    const calls = mockFetch({
      ...base,
      "POST /api/v1/application": { message: "Created", data: existing(), offer_follow_up: true },
    });
    renderForm("/applications/new");
    await fillRequired();
    expect(screen.getByLabelText("Status")).toHaveValue("applied");
    expect(screen.getByLabelText("Date applied")).toHaveValue(todayInAppZone());

    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByText("Add follow-up reminder in 10 days?")).toBeInTheDocument();
    const create = calls.find((c) => c.url === "/api/v1/application")!;
    expect(create.body).toMatchObject({ company_name: "Acme", status: "applied", source: "other", priority: "med" });
  });

  it("follow_up_add_reloads_the_open_detail_page", async () => {
    mockFetch({
      ...base,
      "POST /api/v1/application": { message: "Created", data: existing(), offer_follow_up: true },
      "POST /api/v1/reminder": { message: "ok" },
    });
    renderForm("/applications/new");
    await fillRequired();
    await userEvent.click(screen.getByRole("button", { name: "Save" }));
    await screen.findByText("Add follow-up reminder in 10 days?");

    const keyBefore = screen.getByTestId("location-key").textContent;
    window.history.pushState({}, "", "/applications/5"); // MemoryRouter does not move the real URL
    await userEvent.click(screen.getByRole("button", { name: "Add" }));
    await waitFor(() => expect(screen.getByTestId("location-key").textContent).not.toBe(keyBefore));
  });

  it("foreign_resume_error_shows_under_resume", async () => {
    mockFetch({
      ...base,
      "POST /api/v1/application": {
        status: 400,
        body: { message: "Resume not found.", error: { resume_id: ["Resume not found."] } },
      },
    });
    renderForm("/applications/new");
    await fillRequired();
    await userEvent.selectOptions(screen.getByLabelText("Resume"), "CV 2026");

    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    await waitFor(() => expect(screen.getByLabelText("Resume")).toHaveAccessibleDescription("Resume not found."));
  });
});
