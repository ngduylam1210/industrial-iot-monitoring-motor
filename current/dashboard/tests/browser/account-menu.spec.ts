import { test, expect } from "./fixtures";

const live = { connection: "Connected", control_supported: true, port: "COM8", detail: "USB fixture",
  motor_running: false, fault: 0, ml_enabled: false, quality: "NO_DATA", latest: null, history: [],
  pwm: 50, output_pwm: 0, direction: "cw", retry_state: 0, model: "fixture", threshold: -0.01,
  decision_function: null, consecutive: 0, anomaly_seconds: 0, confirmed: false, alarm: "ML_OFF", model_error: null };

test.beforeEach(async ({ page }) => {
  await page.route("**/api/motor/live", (route) => route.fulfill({ json: live }));
});

test("menu tài khoản gọn, đóng bằng Escape và trả focus", async ({ page }) => {
  await page.goto("/iot-monitoring/");
  const trigger = page.getByRole("button", { name: "Tài khoản", exact: true });
  await expect(trigger).toBeVisible();
  await expect(page.getByRole("button", { name: "Đăng xuất", exact: true })).not.toBeVisible();
  await trigger.focus();
  await page.keyboard.press("Enter");
  const dialog = page.getByRole("dialog", { name: "Tài khoản", exact: true });
  await expect(dialog).toBeVisible();
  await expect(trigger).toHaveAttribute("aria-expanded", "true");
  await expect(dialog.getByRole("link", { name: "Quản lý tài khoản" })).toBeVisible();
  await expect(dialog.getByRole("button", { name: "Đóng menu tài khoản" })).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(dialog.getByRole("button", { name: "Đăng xuất", exact: true })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(dialog.getByRole("button", { name: "Đóng menu tài khoản" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(dialog).not.toBeVisible();
  await expect(trigger).toBeFocused();
  await expect(trigger).toHaveAttribute("aria-expanded", "false");
});

test("Login tối gọn, nút nổi và không tràn trên màn hình 320px", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.route("**/api/auth/session", (route) => route.fulfill({ status: 401, json: {} }));
  await page.goto("/iot-monitoring/");
  const login = page.getByRole("button", { name: "Đăng nhập", exact: true });
  await expect(login).toBeVisible();
  expect(await login.evaluate((el) => getComputedStyle(el).boxShadow)).not.toBe("none");
  const form = await page.locator("form").boundingBox();
  expect(form!.width).toBeLessThanOrEqual(320);
  expect(form!.x).toBeGreaterThanOrEqual(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: "test-results/login-dark-320.png" });
});

test("nền tối đồng màu và mọi nút đang bật có bóng cạnh cứng", async ({ page }) => {
  await page.goto("/iot-monitoring/");
  await page.getByRole("button", { name: "Tài khoản", exact: true }).click();
  const styles = await page.locator(".monitor, .monitor *").evaluateAll((elements) => elements.map((element) => {
    const css = getComputedStyle(element);
    return { image: css.backgroundImage, filter: css.filter, backdrop: css.backdropFilter };
  }));
  for (const css of styles) {
    expect(css.image).not.toMatch(/gradient/i);
    expect(css.filter).not.toMatch(/blur|drop-shadow/);
    expect(css.backdrop).not.toContain("blur");
  }
  const buttons = await page.locator(".monitor button:enabled, .monitor .monitor-outline, .monitor-sidebar nav a").evaluateAll((elements) => elements
    .filter((el) => el.getBoundingClientRect().height > 0).map((el) => ({ label: el.textContent, shadow: getComputedStyle(el).boxShadow, width: el.getBoundingClientRect().width, height: el.getBoundingClientRect().height })));
  for (const button of buttons) {
    expect(button.shadow, String(button.label)).not.toBe("none");
    expect(button.shadow, String(button.label)).not.toMatch(/0px 0px [1-9]\d*px/);
    expect(button.width).toBeGreaterThanOrEqual(44);
    expect(button.height).toBeGreaterThanOrEqual(44);
  }
  await expect(page.locator("linearGradient, radialGradient")).toHaveCount(0);
  await page.getByRole("button", { name: "Đăng xuất", exact: true }).hover();
  expect(await page.getByRole("button", { name: "Đăng xuất", exact: true }).evaluate((el) => getComputedStyle(el).backgroundColor)).toBe("rgb(77, 36, 44)");
  await page.keyboard.press("Escape");
  const run = page.getByRole("button", { name: "Chạy động cơ", exact: true });
  await run.hover();
  const hoverShadow = await run.evaluate((el) => getComputedStyle(el).boxShadow);
  const dimensions = [...hoverShadow.matchAll(/(-?\d+(?:\.\d+)?)px/g)].map((match) => Number(match[1]));
  expect(dimensions.length).toBeGreaterThan(0);
  expect(dimensions.filter((_, index) => index % 4 === 2).every((blur) => blur === 0)).toBe(true);
});

test("menu mobile 320px: form mật khẩu, hủy, đóng và không tràn", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/iot-monitoring/");
  await page.getByRole("button", { name: "Tài khoản", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Tài khoản", exact: true });
  await dialog.getByRole("button", { name: "Đổi mật khẩu", exact: true }).click();
  await expect(dialog.getByLabel("Mật khẩu hiện tại")).toBeVisible();
  expect(await dialog.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true);
  await dialog.getByRole("button", { name: "Hủy", exact: true }).click();
  await expect(dialog.getByRole("button", { name: "Đăng xuất", exact: true })).toBeVisible();
  await page.screenshot({ path: "test-results/account-menu-320.png" });
  await dialog.getByRole("button", { name: "Đóng menu tài khoản" }).click();
  await expect(dialog).not.toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("đăng xuất từ menu thu hồi phiên và trở về Login", async ({ page }) => {
  let loggedOut = false;
  await page.route("**/api/auth/logout", (route) => { loggedOut = true; return route.fulfill({ json: { ok: true } }); });
  await page.goto("/iot-monitoring/");
  await page.getByRole("button", { name: "Tài khoản", exact: true }).click();
  await page.route("**/api/auth/session", (route) => route.fulfill({ status: 401, json: {} }));
  await page.getByRole("button", { name: "Đăng xuất", exact: true }).click();
  await expect(page.getByRole("button", { name: "Đăng nhập", exact: true })).toBeVisible();
  expect(loggedOut).toBe(true);
});
