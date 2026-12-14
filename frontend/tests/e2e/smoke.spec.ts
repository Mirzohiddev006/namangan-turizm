import { expect, test } from "@playwright/test";

test("home shows KPI values with sources", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Namangan turizmi");
  await expect(page.getByText("2 201")).toBeVisible({ timeout: 8000 });
});

test("districts table opens a source popover", async ({ page }) => {
  await page.goto("/tumanlar");
  await page.getByRole("button", { name: /manbani ko'rsatish/ }).first().click();
  await expect(page.getByText("Manbani ochish")).toBeVisible();
});

test("district profile and empty hotels page", async ({ page }) => {
  await page.goto("/tumanlar/chortoq");
  await expect(page.getByRole("heading", { name: "Chortoq tumani" })).toBeVisible();
  await page.goto("/mehmonxonalar");
  await expect(page.getByText("Mehmonxonalar ro'yxati hali yo'q")).toBeVisible();
});
