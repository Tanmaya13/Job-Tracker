import { describe, expect, it } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { render } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { AuthProvider } from "../context/AuthContext";
import { ToastProvider } from "../context/ToastContext";
import RequireAuth from "./RequireAuth";
import Layout from "./Layout";
import { mockFetch } from "../test/mockFetch";
import { renderPage, testUser } from "../test/renderPage";

// The desktop and phone navigation are both in the page (CSS hides one), so
// most lookups use getAllBy.
function SignInStub() {
  const location = useLocation();
  return (
    <>
      <h1>Sign in page</h1>
      <span data-testid="where">{location.pathname + location.search}</span>
    </>
  );
}

function page(me = testUser) {
  mockFetch({ "POST /api/v1/company/list": { count: 0, results: [] } });
  return renderPage(
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<h1>Home page</h1>} />
      </Route>
    </Routes>,
    { me },
  );
}

describe("Layout", () => {
  it("shows_staff_only_admin_link_for_staff", () => {
    const { unmount } = page({ ...testUser, is_staff: true });
    expect(screen.getAllByRole("link", { name: "Invites" }).length).toBeGreaterThan(0);
    unmount();
    page({ ...testUser, is_staff: false });
    expect(screen.queryByRole("link", { name: "Invites" })).not.toBeInTheDocument();
  });

  it("overdue_badge_shows_count_and_hides_at_zero", () => {
    const { unmount } = page({ ...testUser, overdue_reminders: 3 });
    expect(screen.getAllByLabelText("3 overdue reminders").length).toBeGreaterThan(0);
    unmount();
    page({ ...testUser, overdue_reminders: 0 });
    expect(screen.queryByLabelText(/overdue reminders/)).not.toBeInTheDocument();
  });

  it("sign_out_calls_logout_and_returns_to_plain_sign_in", async () => {
    // Real AuthProvider, so signing out really clears "me" (as in the app).
    const calls = mockFetch({
      "GET /api/v1/csrf": {},
      "GET /api/v1/me": testUser,
      "DELETE /_allauth/browser/v1/auth/session": { status: 401 },
      "POST /api/v1/company/list": { count: 0, results: [] },
    });
    render(
      <MemoryRouter initialEntries={["/applications"]}>
        <AuthProvider>
          <ToastProvider>
            <Routes>
              <Route path="/sign-in" element={<SignInStub />} />
              <Route element={<RequireAuth />}>
                <Route element={<Layout />}>
                  <Route path="/applications" element={<h1>Applications page</h1>} />
                </Route>
              </Route>
            </Routes>
          </ToastProvider>
        </AuthProvider>
      </MemoryRouter>,
    );
    await userEvent.click((await screen.findAllByRole("button", { name: "Account menu" }))[0]);
    await userEvent.click(screen.getByRole("button", { name: "Sign out" }));
    expect(await screen.findByText("Sign in page")).toBeInTheDocument();
    expect(calls.some((c) => c.method === "DELETE")).toBe(true);
    expect(screen.getByTestId("where")).toHaveTextContent("/sign-in");
    expect(screen.getByTestId("where")).not.toHaveTextContent("next");
  });

  it("nav_icon_buttons_have_aria_labels", () => {
    page();
    for (const button of screen.getAllByRole("button")) {
      expect(button).toHaveAccessibleName();
    }
    expect(screen.getByRole("button", { name: "Quick add application" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Open search" })).toBeInTheDocument();
  });

  it("opens_quick_add_from_the_new_button", async () => {
    page();
    await userEvent.click(screen.getByRole("button", { name: "New" }));
    expect(await screen.findByLabelText("Company")).toBeInTheDocument();
  });
});
