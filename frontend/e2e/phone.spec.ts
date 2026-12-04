import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

test("phone layout hides the sidebar and shows the bottom tabs", async ({ page }) => {
  await signIn(page);
  await expect(page.getByRole("navigation", { name: "Main", exact: true })).toBeHidden();
  await expect(page.getByRole("navigation", { name: "Main tabs" })).toBeVisible();
});

test("the FAB opens quick add", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Quick add application" }).click();
  await expect(page.getByLabel("Company")).toBeVisible();
});

test("the board shows status pills and Move to... moves a card", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Quick add application" }).click();
  const company = `Phone Co ${Date.now()}`;
  await page.getByLabel("Company").fill(company);
  await page.getByLabel("Role").fill("Tester");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page).toHaveURL(/\/applications\/\d+$/);

  await page.goto("/board");
  await page.getByRole("button", { name: /^Applied \d+$/ }).click();
  await page.getByLabel(`Move ${company} to another stage`).selectOption({ label: "Technical" });

  await page.reload();
  await page.getByRole("button", { name: /^Technical \d+$/ }).click();
  await expect(page.getByText(company)).toBeVisible();
});

test("More lists Contacts, Offers and Settings", async ({ page }) => {
  await signIn(page);
  await page.goto("/more");
  await expect(page.getByRole("link", { name: "Contacts" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Offers" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Settings" })).toBeVisible();
});
