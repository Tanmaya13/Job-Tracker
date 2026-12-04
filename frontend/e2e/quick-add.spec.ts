import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

test("quick add creates an application and offers a follow-up", async ({ page }) => {
  const company = `E2E Corp ${Date.now()}`;
  await signIn(page);
  await page.getByRole("button", { name: "New", exact: true }).click();
  await page.getByLabel("Company").fill(company);
  await page.getByLabel("Role").fill("QA");
  await page.getByRole("button", { name: "Save" }).click();

  await expect(page).toHaveURL(/\/applications\/\d+$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(company);
  await expect(page.getByLabel("Status")).toHaveValue("applied");

  await expect(page.getByText("Add follow-up reminder in 10 days?")).toBeVisible();
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByText(`Follow up · ${company}`)).toBeVisible();
});
