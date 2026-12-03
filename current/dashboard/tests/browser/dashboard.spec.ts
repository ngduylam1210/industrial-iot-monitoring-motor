import { test, expect } from "@playwright/test";

test("điều khiển, khóa dừng khẩn, đặt lại và nhật ký", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Đã kết nối", { exact: true })).toBeVisible();
  const controls = page.locator("#control");
  await controls
    .getByRole("button", { name: "Khởi động", exact: true })
    .click();
  await expect(
    controls.getByRole("button", { name: "Khởi động", exact: true }),
  ).toBeDisabled();
  await expect(
    page.getByText("ĐANG CHẠY", { exact: true }).first(),
  ).toBeVisible();
  await controls
    .getByRole("button", { name: "Dừng khẩn", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText(
    "Dừng khẩn đang được giữ",
  );
  await expect(
    controls.getByRole("button", { name: "Khởi động", exact: true }),
  ).toBeDisabled();
  await controls.getByRole("button", { name: "Đặt lại", exact: true }).click();
  await expect(
    controls.getByRole("button", { name: "Khởi động", exact: true }),
  ).toBeEnabled();
  await expect(page.locator("#logs")).toContainText("Đặt lại hệ thống");
});

test("tạo lỗi cảm biến không được hiển thị thành số 0", async ({ page }) => {
  await page.goto("/");
  const controls = page.locator("#control");
  await expect(
    controls.getByRole("button", { name: "Kiểm thử", exact: true }),
  ).toBeEnabled();
  await controls.getByRole("button", { name: "Kiểm thử", exact: true }).click();
  await controls
    .getByRole("button", { name: "Khởi động", exact: true })
    .click();
  await controls
    .getByRole("button", { name: "Mất cảm biến", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("Mất cảm biến");
  await expect(
    page
      .getByRole("article", { name: "Dòng điện", exact: true })
      .locator(".kpi-value strong"),
  ).toHaveText("—");
});

test("ngắt và kết nối lại; không hiển thị phép đo cũ như dữ liệu hiện tại", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Ngắt kết nối", exact: true }).click();
  await expect(
    page
      .getByRole("article", { name: "Điện áp", exact: true })
      .locator(".kpi-value strong"),
  ).toHaveText("—");
  await expect(
    page
      .locator("#control")
      .getByRole("button", { name: "Khởi động", exact: true }),
  ).toBeDisabled();
  await page.getByRole("button", { name: "Kết nối", exact: true }).click();
  await expect(
    page
      .locator("#control")
      .getByRole("button", { name: "Khởi động", exact: true }),
  ).toBeEnabled();
});

test("bàn phím, hộp thoại và giao diện sáng lưu qua tải lại", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Chuyển sang giao diện sáng" })
    .focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.getByRole("button", { name: "Cài đặt", exact: true }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).not.toBeVisible();
});

for (const width of [1440, 1280, 1024, 768, 390, 320]) {
  test(`bố cục ${width}px không tràn trang ở cả hai giao diện`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/");
    await expect(
      page
        .locator("#control")
        .getByRole("button", { name: "Khởi động", exact: true }),
    ).toBeEnabled();
    for (const theme of ["dark", "light"]) {
      if (theme === "light")
        await page
          .getByRole("button", { name: "Chuyển sang giao diện sáng" })
          .click();
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth,
        ),
      ).toBe(true);
      expect(
        await page
          .locator(".chart-container")
          .evaluate((el) => el.getBoundingClientRect().height),
      ).toBeGreaterThanOrEqual(220);
      if (width < 768) {
        await expect(page.locator(".mobile-controls")).toBeVisible();
        const control = await page.locator("#control").boundingBox(),
          kpi = await page.locator(".kpi-grid").boundingBox();
        expect(control!.y).toBeLessThan(kpi!.y);
      }
      await page.screenshot({
        path: `test-results/dashboard-${width}-${theme}.png`,
        fullPage: true,
      });
    }
  });
}
