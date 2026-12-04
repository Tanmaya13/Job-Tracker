import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import RequireAuth from "./RequireAuth";
import RequireStaff from "./RequireStaff";
import { AuthProvider } from "../context/AuthContext";
import { api } from "../api";
import { mockFetch } from "../test/mockFetch";
import { renderPage } from "../test/renderPage";

// Shows where the router is, so tests can check the "next" value.
function SignInStub() {
  const location = useLocation();
  return <p>Sign in page {location.search}</p>;
}

function routes() {
  return (
    <Routes>
      <Route path="/sign-in" element={<SignInStub />} />
      <Route element={<RequireAuth />}>
        <Route path="/board" element={<h1>Board page</h1>} />
        <Route element={<RequireStaff />}>
          <Route path="/staff-only" element={<h1>Staff page</h1>} />
        </Route>
      </Route>
    </Routes>
  );
}

describe("RequireAuth", () => {
  it("signed_out_user_is_sent_to_sign_in_with_next", async () => {
    renderPage(routes(), { route: "/board?tab=2", me: null });
    expect(await screen.findByText(/Sign in page/)).toHaveTextContent("?next=%2Fboard%3Ftab%3D2");
  });

  it("api_401_mid_session_redirects_to_sign_in_with_next", async () => {
    function Board() {
      return <button onClick={() => api.get("application/list").catch(() => {})}>Reload</button>;
    }
    mockFetch({
      "GET /api/v1/csrf": {},
      "GET /api/v1/me": { id: 1, email: "a@b.com", name: "A", is_staff: false, overdue_reminders: 0 },
      "GET /api/v1/application/list": { status: 401, body: { message: "Not signed in" } },
    });
    render(
      <MemoryRouter initialEntries={["/board"]}>
        <AuthProvider>
          <Routes>
            <Route path="/sign-in" element={<SignInStub />} />
            <Route element={<RequireAuth />}>
              <Route path="/board" element={<Board />} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );
    await userEvent.click(await screen.findByRole("button", { name: "Reload" }));
    expect(await screen.findByText(/Sign in page/)).toHaveTextContent("?next=%2Fboard");
  });

  it("non_staff_sees_not_found_on_staff_route", async () => {
    renderPage(routes(), { route: "/staff-only" });
    expect(await screen.findByText("Page not found")).toBeInTheDocument();
    expect(screen.queryByText("Staff page")).not.toBeInTheDocument();
  });
});
