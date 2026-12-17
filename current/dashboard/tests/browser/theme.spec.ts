import { test, expect } from "./fixtures";

const live = { connection: "Disconnected", control_supported: false, port: null, detail: "Chờ USB",
  motor_running: null, fault: null, ml_enabled: null, quality: "NO_DATA", latest: null, history: [],
  model: "fixture", threshold: -0.01, decision_function: null, consecutive: 0, anomaly_seconds: 0,
  confirmed: false, alarm: null, model_error: null };

test("Login và Admin dùng chung lựa chọn sáng/tối", async ({ page }) => {
  await page.route("**/api/admin/users", (route) => route.fulfill({ json: { users: [] } }));
  await page.goto("/iot-monitoring/?admin=1");
  await page.getByRole("button", { name: "Chuyển sang giao diện sáng", exact: true }).click();
  expect(await page.locator("main.monitor").evaluate((element) => getComputedStyle(element).backgroundColor)).toBe("rgb(242, 245, 248)");
  await page.route("**/api/auth/session", (route) => route.fulfill({ status: 401, json: {} }));
  await page.goto("/iot-monitoring/");
  await expect(page.getByRole("button", { name: "Đăng nhập", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Chuyển sang giao diện tối", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Chuyển sang giao diện tối", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

for (const width of [320, 390, 1440]) {
  test(`đổi sáng/tối, lưu khi tải lại và không tràn ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.route("**/api/motor/live", (route) => route.fulfill({ json: live }));
    await page.goto("/iot-monitoring/");
    await expect(page.locator(".monitor-brand")).toHaveText("IoT Monitoring");
    await expect(page.getByText("KHÔNG GIAN THIẾT BỊ", { exact: true })).toHaveCount(0);
    const toggle = page.getByRole("button", { name: "Chuyển sang giao diện sáng", exact: true });
    await expect(toggle).toBeVisible();
    await toggle.click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await expect(page.locator(".monitor[data-monitor-theme]")).toHaveAttribute("data-monitor-theme", "light");
    expect(await page.locator(".monitor").evaluate((element) => getComputedStyle(element).backgroundColor)).toBe("rgb(242, 245, 248)");
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    const light = page.getByRole("button", { name: "Chuyển sang giao diện tối", exact: true });
    const box = await light.boundingBox();
    expect(box?.width).toBeGreaterThanOrEqual(44);
    expect(box?.height).toBeGreaterThanOrEqual(44);
    await page.reload();
    await expect(light).toBeVisible();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await page.getByRole("button", { name: "Tài khoản", exact: true }).click();
    expect(await page.getByRole("dialog").evaluate((element) => getComputedStyle(element).backgroundColor)).toBe("rgb(255, 255, 255)");
    await page.keyboard.press("Escape");
    await light.click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await expect(page.getByRole("button", { name: "Chạy động cơ", exact: true })).toBeDisabled();
  });
}
