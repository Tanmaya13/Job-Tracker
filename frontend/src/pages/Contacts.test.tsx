import { describe, expect, it } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router";
import Contacts from "./Contacts";
import ContactDetailPage from "./ContactDetail";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";
import type { Contact, ContactDetail } from "../types";

function contact(id: number, name: string): Contact {
  return {
    id,
    name,
    role: "recruiter",
    company: { id: 1, name: "Acme" },
    email: `${name.toLowerCase()}@acme.com`,
    phone: "999",
    linkedin_url: "https://linkedin.com/in/x",
    notes: "",
  };
}

describe("Contacts", () => {
  it("contacts_search_sends_body_and_lists_rows", async () => {
    const calls = mockFetch({
      "POST /api/v1/contact/list": { count: 1, results: [contact(1, "Priya")] },
    });
    renderPage(<Contacts />);
    await screen.findAllByText("Priya");
    expect(calls[0].body).toEqual({ search: "", page: 1, page_size: 50, order_by: "name" });

    await userEvent.type(screen.getByLabelText("Search contacts"), "pri");
    await waitFor(() => expect(calls[calls.length - 1].body).toMatchObject({ search: "pri", page: 1, order_by: "name" }));
    expect(screen.getAllByText("Recruiter").length).toBeGreaterThan(0);
  });

  it("load_more_appends_and_failed_page_retries_same_page", async () => {
    let failPage2 = true;
    const calls = mockFetch({
      "POST /api/v1/contact/list": (body: { page: number }) => {
        if (body.page === 1) return { count: 2, results: [contact(1, "Priya")] };
        if (failPage2) return { status: 500, body: { message: "Server broke" } };
        return { count: 2, results: [contact(2, "Rahul")] };
      },
    });
    renderPage(<Contacts />);
    await screen.findAllByText("Priya");

    await userEvent.click(screen.getByRole("button", { name: "Load more" }));
    expect(await screen.findByText("Server broke")).toBeInTheDocument();
    expect(screen.getAllByText("Priya").length).toBeGreaterThan(0);

    failPage2 = false;
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    await screen.findAllByText("Rahul");
    expect(calls.map((c) => c.body.page)).toEqual([1, 2, 2]);
    expect(screen.queryByText("Server broke")).not.toBeInTheDocument();
  });

  it("changing_search_back_to_an_earlier_value_starts_at_page_one", async () => {
    const calls = mockFetch({
      "POST /api/v1/contact/list": (body: { search: string; page: number }) => {
        if (body.search === "ab") return { count: 1, results: [contact(3, "Abel")] };
        return body.page === 1
          ? { count: 2, results: [contact(1, "Priya")] }
          : { count: 2, results: [contact(2, "Rahul")] };
      },
    });
    renderPage(<Contacts />);
    await screen.findAllByText("Priya");
    await userEvent.click(screen.getByRole("button", { name: "Load more" }));
    await screen.findAllByText("Rahul");

    const box = screen.getByLabelText("Search contacts");
    await userEvent.type(box, "ab");
    await screen.findAllByText("Abel");
    await userEvent.clear(box); // back to the first (empty) search
    await screen.findAllByText("Priya");

    const last = calls[calls.length - 1].body;
    expect(last).toMatchObject({ search: "", page: 1 });
    expect(screen.queryByText("Rahul")).not.toBeInTheDocument();
    expect(screen.queryByText("Abel")).not.toBeInTheDocument();
  });

  it("contact_detail_lists_linked_applications", async () => {
    const detail: ContactDetail = {
      ...contact(5, "Priya"),
      applications: [{ id: 9, company_name: "Acme", role_title: "Engineer", status: "applied" }],
    };
    mockFetch({ "GET /api/v1/contact/5": detail });
    renderPage(
      <Routes>
        <Route path="/contacts/:id" element={<ContactDetailPage />} />
      </Routes>,
      { route: "/contacts/5" },
    );
    await screen.findByText("Linked applications");
    const link = await screen.findByRole("link", { name: /Acme · Engineer/ });
    expect(link).toHaveAttribute("href", "/applications/9");
    expect(screen.getByText("Applied")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "priya@acme.com" })).toHaveAttribute("href", "mailto:priya@acme.com");
    expect(screen.getByRole("link", { name: "999" })).toHaveAttribute("href", "tel:999");
  });
});
