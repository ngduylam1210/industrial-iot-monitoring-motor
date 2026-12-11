import { test, expect } from "@playwright/test";

test("điều khiển, khóa dừng khẩn, đặt lại và nhật ký", async ({ page }) => {
  await page.goto("/?demo=1");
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
  await page.goto("/?demo=1");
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
  await page.goto("/?demo=1");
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
  await page.goto("/?demo=1");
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
    await page.goto("/?demo=1");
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

test("USB CDC: mẫu qua API, bật/tắt PB13 và reset cảnh báo PC", async ({ page }) => {
  let mlEnabled = false;
  let resetCount = 0;
  const payload = (alarm = mlEnabled ? "ANOMALY" : "ML_OFF") => {
    const sample = {
      ms: 2100, mV: 12040, mA: 321, mW: 3865, rpm: 117,
      ml_enabled: mlEnabled, alarm, received_at: "2026-12-10T09:00:00+07:00",
    };
    return {
      connection: "Connected", port: "COM8", detail: "USB CDC · protocol v1",
      ml_enabled: mlEnabled, motor_running: true, fault: 0, latest: sample,
      history: [{ ...sample, ms: 2000 }, sample], quality: "OK",
      model: "isolation_forest_v5_augmented", threshold: -0.01396,
      decision_function: mlEnabled ? -0.03 : null,
      consecutive: mlEnabled && !resetCount ? 22 : 0,
      anomaly_seconds: mlEnabled && !resetCount ? 2.1 : 0,
      confirmed: mlEnabled && !resetCount, alarm, model_error: null,
    };
  };
  await page.route("**/api/motor/live", (route) => route.fulfill({ json: payload() }));
  await page.route("**/api/motor/reset-alarm", async (route) => {
    expect(route.request().method()).toBe("POST");
    expect(route.request().headers()["x-motor-agent"]).toBe("1");
    resetCount++;
    await route.fulfill({ json: payload() });
  });
  await page.goto("/");
  await expect(page.getByText("Connected · COM8")).toBeVisible();
  await expect(page.getByText("PB13 · ML OFF")).toBeVisible();
  await expect(page.getByRole("article", { name: "Điện áp" })).toContainText("12.040");
  await expect(page.getByRole("table")).toContainText("117");
  await expect(page.locator(".live-chart")).toHaveCount(4);
  await expect(page.getByText(/nhiệt độ|°C/i)).toHaveCount(0);
  mlEnabled = true;
  await expect(page.getByText("PB13 · ML ON")).toBeVisible();
  await expect(page.getByText("Cảnh báo đã duy trì đủ 2 giây.")).toBeVisible();
  await page.getByRole("button", { name: "Reset cảnh báo PC" }).click();
  await expect(page.getByText("Đã reset bộ đếm trên PC.")).toBeVisible();
  expect(resetCount).toBe(1);
});
