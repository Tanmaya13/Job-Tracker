import { expect, test } from "@playwright/test";
import { dashboardHeading, signIn, submitSignInForm } from "./helpers";

test("a bad password shows an error", async ({ page }) => {
  await page.goto("/sign-in");
  await submitSignInForm(page, "wrong-password-1");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page).toHaveURL(/\/sign-in/);
});

test("a good password lands on the dashboard, and signing out returns to sign-in", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Account menu" }).click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/sign-in$/);
});

test("opening the board signed out goes to sign-in and comes back after signing in", async ({ page }) => {
  await page.goto("/board");
  await expect(page).toHaveURL(/\/sign-in\?next=%2Fboard$/);
  await submitSignInForm(page);
  await expect(page).toHaveURL(/\/board$/);
  await expect(page.getByRole("heading", { name: "Board" })).toBeVisible();
  await expect(dashboardHeading(page)).toHaveCount(0);
});
