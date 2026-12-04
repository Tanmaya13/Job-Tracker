import { describe, expect, it, vi } from "vitest";
import { Link, Route, Routes } from "react-router";
import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ApplicationDetailPage from "./ApplicationDetail";
import { mockFetch } from "../../test/mockFetch";
import { renderPage } from "../../test/renderPage";
import type { ApplicationDetail } from "../../types";

function detail(): ApplicationDetail {
  return {
    id: 5,
    company: { id: 1, name: "Acme" },
    role_title: "Engineer",
    job_url: "https://acme.example/job",
    source: "linkedin",
    date_applied: "2026-12-01",
    status: "screening",
    status_label: "Screening",
    location: "Pune",
    work_mode: "hybrid",
    salary_range: "20-25 L",
    resume: { id: 7, label: "CV 2026" },
    priority: "high",
    notes: "Referred by Rita",
    contact_ids: [3],
    created_on: "2026-12-01T05:00:00Z",
    modified_on: "2026-12-02T05:00:00Z",
    timeline: [{ id: 11, from_status: "applied", to_status: "screening", changed_at: "2026-12-02T09:00:00Z" }],
    interviews: [
      {
        id: 21,
        application_id: 5,
        round_name: "Phone screen",
        scheduled_at: "2026-12-04T09:00:00Z",
        mode: "phone",
        interviewers: "Sam",
        questions: "",
        self_rating: 4,
        outcome: "pending",
        notes: "",
      },
    ],
    reminders: [{ id: 31, application: null, title: "Send thank-you note", due_at: "2026-12-10T09:00:00Z", done: false }],
    contacts: [
      { id: 3, name: "Rita Recruiter", role: "recruiter", company: { id: 1, name: "Acme" }, email: "", phone: "", linkedin_url: "", notes: "" },
    ],
    offer: {
      id: 41,
      application_id: 5,
      fixed_ctc: "20.00",
      variable: "2.00",
      joining_bonus: null,
      esops_other: "",
      buyout: "",
      joining_date: null,
      location: "",
      benefits_notes: "",
      decision_deadline: null,
      total_ctc: "22.00",
    },
  };
}

function renderDetail(refreshMe?: () => Promise<void>) {
  return renderPage(
    <Routes>
      <Route path="/applications/:id" element={<ApplicationDetailPage />} />
      <Route path="/applications" element={<div>List page</div>} />
    </Routes>,
    { route: "/applications/5", refreshMe },
  );
}

describe("ApplicationDetail", () => {
  it("renders_details_timeline_interviews_reminders_contacts_offer", async () => {
    mockFetch({ "GET /api/v1/application/5": detail() });
    renderDetail();

    expect(await screen.findByRole("heading", { name: /Acme/ })).toHaveTextContent("Engineer");
    const link = screen.getByRole("link", { name: "https://acme.example/job" });
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
    expect(screen.getByRole("link", { name: "CV 2026" })).toHaveAttribute("href", "/api/v1/resume/7/download");
    expect(screen.getByText("Applied → Screening")).toBeInTheDocument();
    expect(screen.getByText("2 Dec 2026, 2:30 PM")).toBeInTheDocument();
    expect(screen.getByText("Phone screen")).toBeInTheDocument();
    expect(screen.getByText("Send thank-you note")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Rita Recruiter" })).toHaveAttribute("href", "/contacts/3");
    expect(screen.getByText("22.00 L")).toBeInTheDocument();
  });

  it("status_change_updates_tag_and_offers_follow_up_on_applied", async () => {
    let current = detail();
    const calls = mockFetch({
      "GET /api/v1/application/5": () => current,
      "POST /api/v1/application/5/status": () => {
        current = { ...current, status: "applied", status_label: "Applied" };
        return {
          message: "Status updated.",
          data: current,
          follow_up: { title: "Follow up · Acme", due_at: "2026-12-13T09:00:00Z" },
        };
      },
    });
    renderDetail();

    await userEvent.selectOptions(await screen.findByLabelText("Status"), "applied");

    expect(await screen.findByText("Add follow-up reminder in 10 days?")).toBeInTheDocument();
    expect(calls.find((c) => c.url.endsWith("/status"))?.body).toEqual({ status: "applied" });
    await waitFor(() => expect(screen.getByLabelText("Status")).toBeEnabled());
    expect(screen.getByLabelText("Status")).toHaveValue("applied");
  });

  it("going_to_another_application_shows_its_own_data", async () => {
    mockFetch({
      "GET /api/v1/application/5": detail(),
      "GET /api/v1/application/6": { ...detail(), id: 6, company: { id: 2, name: "Globex" }, status: "offer", status_label: "Offer" },
    });
    renderPage(
      <>
        <Link to="/applications/6">Next</Link>
        <Routes>
          <Route path="/applications/:id" element={<ApplicationDetailPage />} />
        </Routes>
      </>,
      { route: "/applications/5" },
    );

    expect(await screen.findByLabelText("Status")).toHaveValue("screening");
    await userEvent.click(screen.getByRole("link", { name: "Next" }));
    expect(await screen.findByRole("heading", { name: /Globex/ })).toBeInTheDocument();
    expect(screen.getByLabelText("Status")).toHaveValue("offer");
  });

  it("interview_edit_keeps_kolkata_time_and_blank_rating_is_null", async () => {
    const d = detail();
    d.interviews[0] = { ...d.interviews[0], scheduled_at: "2026-12-05T09:00:00Z", self_rating: null };
    const calls = mockFetch({
      "GET /api/v1/application/5": d,
      "PUT /api/v1/interview/21": { message: "Saved", data: {} },
    });
    renderDetail();

    await userEvent.click(await screen.findByRole("button", { name: "Edit interview Phone screen" }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByLabelText("Date and time")).toHaveValue("2026-12-05T14:30");
    await userEvent.click(within(dialog).getByRole("button", { name: "Save" }));

    await waitFor(() => expect(calls.some((c) => c.method === "PUT")).toBe(true));
    expect(calls.find((c) => c.method === "PUT")?.body).toMatchObject({ scheduled_at: "2026-12-05T14:30", self_rating: null });
  });

  it("offer_blank_amounts_are_sent_as_null", async () => {
    const d = detail();
    d.offer = null;
    const calls = mockFetch({
      "GET /api/v1/application/5": d,
      "POST /api/v1/offer": { message: "Created", data: {} },
    });
    renderDetail();

    await userEvent.click(await screen.findByRole("button", { name: "Add offer" }));
    const dialog = await screen.findByRole("dialog");
    await userEvent.type(within(dialog).getByLabelText("Fixed CTC (lakhs per year)"), "18.5");
    await userEvent.click(within(dialog).getByRole("button", { name: "Save" }));

    await waitFor(() => expect(calls.some((c) => c.method === "POST")).toBe(true));
    expect(calls.find((c) => c.method === "POST")?.body).toMatchObject({
      application_id: 5,
      fixed_ctc: 18.5,
      variable: null,
      joining_bonus: null,
      buyout: "",
      joining_date: null,
      decision_deadline: null,
    });
  });

  it("deleting_a_reminder_asks_first", async () => {
    const calls = mockFetch({
      "GET /api/v1/application/5": detail(),
      "DELETE /api/v1/reminder/31": { message: "Deleted" },
    });
    renderDetail();

    await userEvent.click(await screen.findByRole("button", { name: "Delete reminder Send thank-you note" }));
    expect(calls.some((c) => c.method === "DELETE")).toBe(false);
    const dialog = await screen.findByRole("dialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Delete" }));
    await waitFor(() => expect(calls.filter((c) => c.method === "DELETE")).toHaveLength(1));
  });

  it("failed_reminder_add_keeps_typed_text", async () => {
    mockFetch({
      "GET /api/v1/application/5": detail(),
      "POST /api/v1/reminder": { status: 400, body: { message: "Due date is not valid." } },
    });
    renderDetail();

    await userEvent.type(await screen.findByLabelText("Reminder"), "Call Rita");
    fireEvent.change(screen.getByLabelText("Due date and time"), { target: { value: "2026-12-20T10:00" } });
    await userEvent.click(screen.getByRole("button", { name: "Add reminder" }));

    expect(await screen.findByText("Due date is not valid.")).toBeInTheDocument();
    expect(screen.getByLabelText("Reminder")).toHaveValue("Call Rita");
    expect(screen.getByLabelText("Due date and time")).toHaveValue("2026-12-20T10:00");
  });

  it("blank_reminder_add_shows_a_message", async () => {
    mockFetch({ "GET /api/v1/application/5": detail() });
    renderDetail();

    await userEvent.click(await screen.findByRole("button", { name: "Add reminder" }));

    expect(screen.getByText("Title and due date are required.")).toBeInTheDocument();
  });

  it("correcting_timeline_date_sends_naive_kolkata_time", async () => {
    const calls = mockFetch({
      "GET /api/v1/application/5": detail(),
      "PUT /api/v1/status-change/11": { message: "Saved", data: {} },
    });
    renderDetail();

    await userEvent.click(await screen.findByRole("button", { name: "Correct date" }));
    const input = screen.getByLabelText("Changed at");
    expect(input).toHaveValue("2026-12-02T14:30");
    fireEvent.change(input, { target: { value: "2026-12-05T14:30" } });
    await userEvent.click(screen.getByRole("button", { name: "Save date" }));

    await waitFor(() => expect(calls.some((c) => c.method === "PUT")).toBe(true));
    expect(JSON.stringify(calls.find((c) => c.method === "PUT")?.body)).toBe('{"changed_at":"2026-12-05T14:30"}');
  });

  it("ticking_reminder_done_puts_and_refreshes_me", async () => {
    const refreshMe = vi.fn(async () => {});
    const calls = mockFetch({
      "GET /api/v1/application/5": detail(),
      "PUT /api/v1/reminder/31": { message: "Saved", data: {} },
    });
    renderDetail(refreshMe);

    await userEvent.click(await screen.findByRole("checkbox", { name: "Mark Send thank-you note done" }));

    await waitFor(() => expect(refreshMe).toHaveBeenCalled());
    expect(calls.find((c) => c.method === "PUT")?.body).toEqual({
      title: "Send thank-you note",
      due_at: "2026-12-10T14:30",
      done: true,
    });
  });

  it("new_contact_is_created_then_linked", async () => {
    const calls = mockFetch({
      "GET /api/v1/application/5": detail(),
      "POST /api/v1/contact": {
        message: "Created",
        data: { id: 9, name: "Hari Manager", role: "other", company: { id: 1, name: "Acme" }, email: "", phone: "", linkedin_url: "", notes: "" },
      },
      "POST /api/v1/application/5/contact/9": { message: "Linked" },
    });
    renderDetail();

    await userEvent.click(await screen.findByRole("button", { name: "New contact" }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByLabelText("Company")).toHaveValue("Acme");
    await userEvent.type(within(dialog).getByLabelText("Name"), "Hari Manager");
    await userEvent.click(within(dialog).getByRole("button", { name: "Save" }));

    await waitFor(() => expect(calls.some((c) => c.url.endsWith("/application/5/contact/9"))).toBe(true));
    expect(calls.find((c) => c.method === "POST" && c.url.endsWith("/contact"))?.body).toMatchObject({
      name: "Hari Manager",
      company_name: "Acme",
    });
  });

  it("delete_asks_for_confirmation_then_returns_to_list", async () => {
    const calls = mockFetch({
      "GET /api/v1/application/5": detail(),
      "DELETE /api/v1/application/5": { message: "Deleted" },
    });
    renderDetail();

    await userEvent.click(await screen.findByRole("button", { name: "Delete" }));
    expect(calls.some((c) => c.method === "DELETE")).toBe(false);
    const dialog = await screen.findByRole("dialog");
    await userEvent.click(within(dialog).getByRole("button", { name: "Delete" }));

    expect(await screen.findByText("List page")).toBeInTheDocument();
    expect(calls.filter((c) => c.method === "DELETE")).toHaveLength(1);
  });

  it("other_users_id_404_shows_not_found", async () => {
    mockFetch({ "GET /api/v1/application/5": { status: 404, body: { message: "Not found." } } });
    renderDetail();
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
  });
});
