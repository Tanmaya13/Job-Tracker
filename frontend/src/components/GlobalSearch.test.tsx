import { describe, expect, it } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router";
import GlobalSearch from "./GlobalSearch";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";

const SEARCH = "POST /api/v1/search";
const rows = {
  results: [
    { type: "application", id: 7, title: "Acme · Engineer", subtitle: "Applied" },
    { type: "contact", id: 3, title: "Asha Rao", subtitle: "Recruiter at Acme" },
  ],
};

function page() {
  return renderPage(
    <Routes>
      <Route path="/" element={<GlobalSearch />} />
      <Route path="/applications/:id" element={<h1>Application page</h1>} />
      <Route path="/contacts/:id" element={<h1>Contact page</h1>} />
    </Routes>,
  );
}

describe("GlobalSearch", () => {
  it("does_not_search_under_two_characters", async () => {
    const calls = mockFetch({ [SEARCH]: rows });
    page();
    await userEvent.type(screen.getByRole("searchbox", { name: "Search" }), "a");
    await new Promise((resolve) => setTimeout(resolve, 400));
    expect(calls).toHaveLength(0);
    expect(screen.queryAllByRole("link")).toHaveLength(0);
  });

  it("debounces_and_lists_application_and_contact_results", async () => {
    const calls = mockFetch({ [SEARCH]: rows });
    page();
    await userEvent.type(screen.getByRole("searchbox", { name: "Search" }), "acme");
    const app = await screen.findByRole("link", { name: /Acme · Engineer/ });
    expect(app).toHaveAttribute("href", "/applications/7");
    expect(screen.getByRole("link", { name: /Asha Rao/ })).toHaveAttribute("href", "/contacts/3");
    expect(calls).toHaveLength(1); // four keystrokes, one request
    expect(calls[0].body).toEqual({ q: "acme" });
  });

  it("enter_opens_highlighted_result", async () => {
    mockFetch({ [SEARCH]: rows });
    page();
    await userEvent.type(screen.getByRole("searchbox", { name: "Search" }), "acme");
    await screen.findByRole("link", { name: /Asha Rao/ });
    await userEvent.keyboard("{ArrowDown}{Enter}");
    expect(await screen.findByText("Contact page")).toBeInTheDocument();
  });

  it("enter_does_not_open_results_of_an_older_query", async () => {
    mockFetch({ [SEARCH]: rows });
    page();
    const box = screen.getByRole("searchbox", { name: "Search" });
    await userEvent.type(box, "acm");
    await screen.findByRole("link", { name: /Asha Rao/ });
    await userEvent.type(box, "e{Enter}"); // Enter before the new search has answered
    expect(screen.queryByText("Application page")).not.toBeInTheDocument();
    expect(screen.queryByText("Contact page")).not.toBeInTheDocument();
  });

  it("shows_no_matches_and_escape_closes", async () => {
    mockFetch({ [SEARCH]: { results: [] } });
    page();
    await userEvent.type(screen.getByRole("searchbox", { name: "Search" }), "zzz");
    expect(await screen.findByText("No matches")).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByText("No matches")).not.toBeInTheDocument();
  });
});
