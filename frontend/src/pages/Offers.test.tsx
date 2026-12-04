import { describe, expect, it } from "vitest";
import { screen } from "@testing-library/react";
import Offers from "./Offers";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";
import type { OfferCompareRow } from "../types";

function offer(id: number, company: string, total: string, extra: Partial<OfferCompareRow> = {}): OfferCompareRow {
  return {
    id,
    application_id: id * 10,
    fixed_ctc: "20.00",
    variable: "2.00",
    joining_bonus: null,
    esops_other: "",
    buyout: "no",
    joining_date: null,
    location: "Pune",
    benefits_notes: "",
    decision_deadline: "2026-12-10",
    total_ctc: total,
    company_name: company,
    role_title: "Engineer",
    is_best: false,
    deadline_state: "ok",
    ...extra,
  };
}

describe("Offers", () => {
  it("offers_marks_best_and_soon_deadline", async () => {
    mockFetch({
      "GET /api/v1/offer/compare": {
        results: [
          offer(1, "Acme", "22.00", { is_best: true, deadline_state: "soon" }),
          offer(2, "Globex", "18.00", { deadline_state: "past", decision_deadline: "2026-11-01" }),
        ],
      },
    });
    renderPage(<Offers />);
    const acme = await screen.findByRole("link", { name: /Acme/ });
    expect(acme).toHaveAttribute("href", "/applications/10");
    expect(screen.getAllByText("Best")).toHaveLength(1);
    expect(screen.getByText("22.00 L").closest("td")).toHaveTextContent("Best");
    expect(screen.getByText("10 Dec 2026")).toHaveStyle({ color: "#BA1A1A", fontWeight: "700" });
    expect(screen.getByText("1 Nov 2026")).toHaveStyle({ color: "#6B7280" });
  });

  it("offers_empty_state", async () => {
    mockFetch({ "GET /api/v1/offer/compare": { results: [] } });
    renderPage(<Offers />);
    expect(await screen.findByText("No offers yet. Add one from an application's page.")).toBeInTheDocument();
    expect(document.body).not.toHaveTextContent("NaN");
  });

  it("offers_all_null_amounts_show_dash_not_zero_total", async () => {
    mockFetch({
      "GET /api/v1/offer/compare": {
        results: [offer(1, "Acme", "0.00", { fixed_ctc: null, variable: null, joining_bonus: null, buyout: "", decision_deadline: null, deadline_state: null })],
      },
    });
    renderPage(<Offers />);
    await screen.findByRole("link", { name: /Acme/ });
    expect(screen.queryByText("0.00 L")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Acme · Engineer" })).toBeInTheDocument();
    for (const label of ["Fixed", "Variable", "Joining bonus", "Total", "Buyout", "Joining date", "Decision deadline"]) {
      expect(screen.getByRole("rowheader", { name: label }).closest("tr")).toHaveTextContent("—");
    }
  });
});
