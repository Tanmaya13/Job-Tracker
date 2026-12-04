import { describe, expect, it } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router";
import SignIn from "./SignIn";
import { mockFetch } from "../../test/mockFetch";
import { renderPage } from "../../test/renderPage";

const CONFIG = "GET /_allauth/browser/v1/config";
const LOGIN = "POST /_allauth/browser/v1/auth/login";

const noGoogle = { status: 200, data: { account: {} } };
const withGoogle = {
  status: 200,
  data: { account: {}, socialaccount: { providers: [{ id: "google", name: "Google", flows: ["provider_redirect"] }] } },
};
const loggedIn = { status: 200, meta: { is_authenticated: true } };

function page(route: string) {
  return renderPage(
    <Routes>
      <Route path="/sign-in" element={<SignIn />} />
      <Route path="/board" element={<h1>Board page</h1>} />
      <Route path="/" element={<h1>Home page</h1>} />
    </Routes>,
    { route, me: null },
  );
}

async function fillAndSubmit() {
  await userEvent.type(screen.getByLabelText("Email"), "a@b.com");
  await userEvent.type(screen.getByLabelText("Password"), "secret-pass");
  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
}

describe("SignIn", () => {
  it("shows_google_button_only_when_provider_configured", async () => {
    mockFetch({ [CONFIG]: withGoogle });
    page("/sign-in");
    expect(await screen.findByRole("button", { name: /Continue with Google/ })).toBeInTheDocument();
  });

  it("hides_google_button_without_provider", async () => {
    mockFetch({ [CONFIG]: noGoogle });
    page("/sign-in");
    await screen.findByLabelText("Email");
    await waitFor(() => expect(screen.queryByRole("button", { name: /Google/ })).not.toBeInTheDocument());
  });

  it("successful_login_returns_to_next_path", async () => {
    mockFetch({ [CONFIG]: noGoogle, [LOGIN]: loggedIn });
    page("/sign-in?next=%2Fboard");
    await fillAndSubmit();
    expect(await screen.findByText("Board page")).toBeInTheDocument();
  });

  it("ignores_next_that_is_not_a_local_path", async () => {
    mockFetch({ [CONFIG]: noGoogle, [LOGIN]: loggedIn });
    page("/sign-in?next=https%3A%2F%2Fevil.example");
    await fillAndSubmit();
    expect(await screen.findByText("Home page")).toBeInTheDocument();
  });

  it("ignores_next_with_double_slash", async () => {
    mockFetch({ [CONFIG]: noGoogle, [LOGIN]: loggedIn });
    page("/sign-in?next=%2F%2Fevil.example");
    await fillAndSubmit();
    expect(await screen.findByText("Home page")).toBeInTheDocument();
  });

  it("ignores_next_with_backslash", async () => {
    mockFetch({ [CONFIG]: noGoogle, [LOGIN]: loggedIn });
    page("/sign-in?next=%2F%5Cevil.example");
    await fillAndSubmit();
    expect(await screen.findByText("Home page")).toBeInTheDocument();
  });

  it("ignores_next_that_points_back_to_sign_in", async () => {
    mockFetch({ [CONFIG]: noGoogle, [LOGIN]: loggedIn });
    page("/sign-in?next=%2Fsign-in%3Fnext%3D%2Fboard");
    await fillAndSubmit();
    expect(await screen.findByText("Home page")).toBeInTheDocument();
  });

  it("unverified_email_shows_check_inbox_message", async () => {
    mockFetch({
      [CONFIG]: noGoogle,
      [LOGIN]: { status: 401, body: { status: 401, data: { flows: [{ id: "verify_email", is_pending: true }] } } },
    });
    page("/sign-in");
    await fillAndSubmit();
    expect(await screen.findByText("Check your inbox to verify your email, then sign in.")).toBeInTheDocument();
  });

  it("wrong_password_shows_message_under_form", async () => {
    mockFetch({
      [CONFIG]: noGoogle,
      [LOGIN]: {
        status: 400,
        body: { status: 400, errors: [{ message: "The email address and/or password you specified are not correct." }] },
      },
    });
    page("/sign-in");
    await fillAndSubmit();
    expect(await screen.findByText(/not correct/)).toBeInTheDocument();
  });

  it("already_signed_in_409_goes_to_next_path", async () => {
    mockFetch({ [CONFIG]: noGoogle, [LOGIN]: { status: 409, body: { status: 409 } } });
    page("/sign-in?next=%2Fboard");
    await fillAndSubmit();
    expect(await screen.findByText("Board page")).toBeInTheDocument();
  });

  it("google_error_query_shows_invite_hint", async () => {
    mockFetch({ [CONFIG]: noGoogle });
    page("/sign-in?error=social_login_failure");
    expect(
      await screen.findByText(
        "Google sign-in didn't work. If this is your first time here, ask the owner to invite your email.",
      ),
    ).toBeInTheDocument();
  });
});
