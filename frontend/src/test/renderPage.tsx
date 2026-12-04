import type { ReactElement } from "react";
import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { AuthContext } from "../context/AuthContext";
import { ToastProvider } from "../context/ToastContext";
import type { Me } from "../types";

export const testUser: Me = { id: 1, email: "me@example.com", name: "Me", is_staff: false, overdue_reminders: 0 };

type Options = {
  route?: string;
  me?: Me | null; // null = signed out
  signOut?: () => Promise<void>;
  refreshMe?: () => Promise<void>;
};

// Renders a page as if the browser were at `route`, signed in as `me`.
// ToastProvider also draws the toasts, so tests can look for them on screen.
export function renderPage(ui: ReactElement, options: Options = {}) {
  const { route = "/", me = testUser, signOut = async () => {}, refreshMe = async () => {} } = options;
  const auth = { me, loading: false, justSignedOut: false, refreshMe, signOut };
  return render(
    <AuthContext.Provider value={auth}>
      <ToastProvider>
        <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
      </ToastProvider>
    </AuthContext.Provider>,
  );
}
