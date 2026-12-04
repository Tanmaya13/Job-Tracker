import { describe, expect, it } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Settings from "./Settings";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";

const hunt = {
  hunt_start_date: "2026-10-01",
  resignation_date: null,
  notice_period_days: 90,
  last_working_day_override: null,
};

describe("Settings", () => {
  it("hunt_settings_loads_and_saves_with_field_errors", async () => {
    let fail = true;
    const calls = mockFetch({
      "GET /api/v1/hunt-settings": hunt,
      "POST /api/v1/resume/list": { count: 0, results: [] },
      "PUT /api/v1/hunt-settings": () =>
        fail
          ? { status: 400, body: { message: "Invalid", error: { notice_period_days: ["Ensure this value is greater than or equal to 1."] } } }
          : { message: "Saved", data: hunt },
    });
    renderPage(<Settings />);
    const days = await screen.findByLabelText("Notice period (days)");
    expect(days).toHaveValue(90);
    expect(screen.getByLabelText("Hunt start date")).toHaveValue("2026-10-01");

    await userEvent.clear(days);
    await userEvent.type(days, "0");
    await userEvent.click(screen.getByRole("button", { name: "Save settings" }));
    expect(await screen.findByText("Ensure this value is greater than or equal to 1.")).toBeInTheDocument();
    expect(days).toHaveValue(0);

    fail = false;
    await userEvent.click(screen.getByRole("button", { name: "Save settings" }));
    await screen.findByText("Saved");
    const puts = calls.filter((c) => c.method === "PUT");
    expect(puts[1].body).toEqual({ ...hunt, notice_period_days: 0 });
  });

  it("resume_upload_sends_label_and_file_and_shows_extension_error", async () => {
    const calls = mockFetch({
      "GET /api/v1/hunt-settings": hunt,
      "POST /api/v1/resume/list": { count: 1, results: [{ id: 5, label: "Main CV", uploaded_on: "2026-11-01T10:00:00+05:30" }] },
      "POST /api/v1/resume": { status: 400, body: { message: "Invalid", error: { file: ["Only PDF, DOC or DOCX files are allowed."] } } },
    });
    renderPage(<Settings />);
    const link = await screen.findByRole("link", { name: "Main CV" });
    expect(link).toHaveAttribute("href", "/api/v1/resume/5/download");

    await userEvent.type(screen.getByLabelText("Label"), "New CV");
    await userEvent.upload(screen.getByLabelText("File"), new File(["x"], "cv.txt", { type: "text/plain" }), { applyAccept: false });
    await userEvent.click(screen.getByRole("button", { name: "Upload resume" }));
    expect(await screen.findByText("Only PDF, DOC or DOCX files are allowed.")).toBeInTheDocument();

    const upload = calls.find((c) => c.method === "POST" && c.url === "/api/v1/resume");
    const form = upload?.body as FormData;
    expect(form).toBeInstanceOf(FormData);
    expect(form.get("label")).toBe("New CV");
    expect((form.get("file") as File).name).toBe("cv.txt");
  });
});
