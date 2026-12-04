import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

test("dragging a card to another column moves it", async ({ page }) => {
  const company = `Drag Co ${Date.now()}`;
  await signIn(page);
  await page.getByRole("button", { name: "New", exact: true }).click();
  await page.getByLabel("Company").fill(company);
  await page.getByLabel("Role").fill("Engineer");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page).toHaveURL(/\/applications\/\d+$/);

  await page.goto("/board");
  const applied = page.getByRole("region", { name: "Applied" });
  const screening = page.getByRole("region", { name: "Screening" });
  const card = applied.locator(".board-card", { hasText: company });
  await expect(card).toBeVisible();

  const from = (await card.boundingBox())!;
  const to = (await screening.boundingBox())!;
  await page.mouse.move(from.x + from.width / 2, from.y + 10);
  await page.mouse.down();
  await page.mouse.move(from.x + from.width / 2 + 10, from.y + 20); // passes the 5px activation distance
  await page.mouse.move(to.x + to.width / 2, to.y + Math.min(20, to.height / 2), { steps: 15 });
  await page.mouse.up();

  await expect(screening.getByText(company)).toBeVisible();
  await page.reload();
  await expect(page.getByRole("region", { name: "Screening" }).getByText(company)).toBeVisible();
});
