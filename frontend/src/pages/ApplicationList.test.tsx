import { describe, expect, it } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ApplicationList from "./ApplicationList";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";
import type { Application } from "../types";

function app(id: number, company: string): Application {
  return {
    id,
    company: { id, name: company },
    role_title: "Engineer",
    job_url: "",
    source: "linkedin",
    date_applied: "2026-12-01",
    status: "applied",
    status_label: "Applied",
    location: "",
    work_mode: "",
    salary_range: "",
    resume: null,
    priority: "med",
    notes: "",
    contact_ids: [],
    created_on: "2026-12-01T05:00:00Z",
    modified_on: "2026-12-02T05:00:00Z",
  };
}

const LIST = "POST /api/v1/application/list";

describe("ApplicationList", () => {
  it("sends_search_filters_and_sort_in_list_body", async () => {
    const calls = mockFetch({ [LIST]: { count: 1, results: [app(1, "Acme")] } });
    renderPage(<ApplicationList />);
    await screen.findAllByText("Acme");

    await userEvent.type(screen.getByLabelText("Search applications"), "acme");
    await userEvent.click(screen.getByRole("button", { name: "Status" }));
    await userEvent.click(screen.getByLabelText("Applied"));
    await userEvent.click(screen.getByRole("button", { name: /^Source/ }));
    await userEvent.click(screen.getByLabelText("LinkedIn"));
    await userEvent.click(screen.getByRole("button", { name: /^Priority/ }));
    await userEvent.click(screen.getByLabelText("High"));
    await userEvent.selectOptions(screen.getByLabelText("Sort by"), "Company");

    await waitFor(() =>
      expect(calls[calls.length - 1].body).toEqual({
        search: "acme",
        status: ["applied"],
        source: ["linkedin"],
        priority: ["high"],
        order_by: "company",
        order_type: "asc",
        page: 1,
        page_size: 50,
      }),
    );
    // The first request used the defaults.
    expect(calls[0].body).toMatchObject({ order_by: "modified_on", order_type: "desc", search: "", status: [] });
  });

  it("load_more_requests_next_page_and_appends", async () => {
    const calls = mockFetch({
      [LIST]: (body: { page: number }) =>
        body.page === 1 ? { count: 2, results: [app(1, "Acme")] } : { count: 2, results: [app(2, "Globex")] },
    });
    renderPage(<ApplicationList />);
    await screen.findAllByText("Acme");

    await userEvent.click(screen.getByRole("button", { name: "Load more" }));

    await screen.findAllByText("Globex");
    expect(screen.getAllByText("Acme").length).toBeGreaterThan(0);
    expect(calls[calls.length - 1].body.page).toBe(2);
    expect(screen.queryByRole("button", { name: "Load more" })).not.toBeInTheDocument();
  });

  it("empty_with_filters_vs_without_filters_messages", async () => {
    mockFetch({ [LIST]: { count: 0, results: [] } });
    renderPage(<ApplicationList />);
    expect(await screen.findByText("No applications yet")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Quick add" })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /^Priority/ }));
    await userEvent.click(screen.getByLabelText("High"));

    expect(await screen.findByText("No applications match")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Quick add" })).not.toBeInTheDocument();
  });

  it("load_more_failure_shows_error_and_try_again_repeats_same_page", async () => {
    let failPage2 = true;
    const calls = mockFetch({
      [LIST]: (body: { page: number }) => {
        if (body.page === 1) return { count: 3, results: [app(1, "Acme")] };
        if (failPage2) {
          failPage2 = false;
          return { status: 500, body: { message: "Server broke" } };
        }
        return { count: 3, results: [app(2, "Globex")] };
      },
    });
    renderPage(<ApplicationList />);
    await screen.findAllByText("Acme");

    await userEvent.click(screen.getByRole("button", { name: "Load more" }));
    expect(await screen.findByText("Server broke")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Load more" })).not.toBeInTheDocument();
    expect(screen.getAllByText("Acme").length).toBeGreaterThan(0);

    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    await screen.findAllByText("Globex");
    expect(calls.map((c) => c.body.page)).toEqual([1, 2, 2]);
    expect(screen.queryByText("Server broke")).not.toBeInTheDocument();
  });

  it("filter_change_failure_shows_error_not_old_rows", async () => {
    mockFetch({
      [LIST]: (body: { priority: string[] }) =>
        body.priority.length > 0
          ? { status: 500, body: { message: "Server broke" } }
          : { count: 1, results: [app(1, "Acme")] },
    });
    renderPage(<ApplicationList />);
    await screen.findAllByText("Acme");

    await userEvent.click(screen.getByRole("button", { name: /^Priority/ }));
    await userEvent.click(screen.getByLabelText("High"));

    expect(await screen.findByText("Server broke")).toBeInTheDocument();
    expect(screen.queryByText("Acme")).not.toBeInTheDocument();
  });
});
