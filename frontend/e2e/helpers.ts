import { expect, type Page } from "@playwright/test";

// The same email and password are used by e2e/start-backend.mjs to create the user: change both together.
export const E2E_EMAIL = "e2e@example.com";
export const E2E_PASSWORD = "E2e-pass-12345";

// Fills and submits the sign-in form (the page must already be on it).
export async function submitSignInForm(page: Page, password = E2E_PASSWORD) {
  await page.getByLabel("Email").fill(E2E_EMAIL);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

// The dashboard heading is the greeting, e.g. "Good morning, e2e".
export function dashboardHeading(page: Page) {
  return page.getByRole("heading", { level: 1, name: /^Good (morning|afternoon|evening)/ });
}

// Signs in through the email form and waits for the dashboard heading.
export async function signIn(page: Page) {
  await page.goto("/sign-in");
  await submitSignInForm(page);
  await expect(dashboardHeading(page)).toBeVisible();
}
