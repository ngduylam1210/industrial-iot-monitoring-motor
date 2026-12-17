import { test, expect } from "@playwright/test";
const permissions = ["telemetry", "start", "stop", "pwm", "direction", "reset_pc", "export", "demo"];
const admin = { username: "admin", is_admin: true, active: true, must_change_password: false, permissions };
const live = { connection: "Connected", control_supported: true, port: "COM8", detail: "Fixture API",
  motor_running: false, fault: 0, ml_enabled: false, quality: "NO_DATA", latest: null, history: [],
  pwm: 50, output_pwm: 0, direction: "cw", retry_state: 0, model: "fixture", threshold: -0.01,
  decision_function: null, consecutive: 0, anomaly_seconds: 0, confirmed: false, alarm: "ML_OFF", model_error: null };

test("chưa đăng nhập chỉ thấy Login trên cả thật, demo, legacy và Admin", async ({ page }) => {
  let liveCalls = 0;
  await page.route("**/api/auth/session", (r) => r.fulfill({ status: 401, json: {} }));
  await page.route("**/api/motor/live", (r) => { liveCalls++; return r.fulfill({ json: live }); });
  for (const path of ["/iot-monitoring/", "/iot-monitoring/?demo=1", "/iot-monitoring/?legacy=1", "/iot-monitoring/?admin=1"]) {
    await page.goto(path);
    await expect(page.getByRole("button", { name: "Đăng nhập", exact: true })).toBeVisible();
    await expect(page.getByRole("navigation")).toHaveCount(0);
    await expect(page.getByRole("heading", { name: "Điều khiển PWM" })).toHaveCount(0);
  }
  expect(liveCalls).toBe(0);
});

for (const isAdmin of [true, false]) {
test(`${isAdmin ? "Admin" : "Người dùng"}: mật khẩu tạm buộc đổi trước telemetry và thu hồi phiên`, async ({ page }) => {
  let loggedIn = false;
  let changed = false;
  let liveCalls = 0;
  await page.route("**/api/auth/session", (r) => r.fulfill(loggedIn ? { json: { user: { ...admin, is_admin: isAdmin, permissions: ["telemetry"], must_change_password: true } } } : { status: 401, json: {} }));
  await page.route("**/api/auth/login", (r) => { loggedIn = true; return r.fulfill({ json: {} }); });
  await page.route("**/api/auth/password", (r) => { changed = true; loggedIn = false; return r.fulfill({ json: { ok: true } }); });
  await page.route("**/api/motor/live", (r) => { liveCalls++; return r.fulfill({ json: live }); });
  await page.goto("/iot-monitoring/");
  await page.getByLabel("Tên đăng nhập", { exact: true }).fill("admin");
  await page.getByLabel("Mật khẩu", { exact: true }).fill("MotorAdmin!2026");
  await page.getByRole("button", { name: "Đăng nhập", exact: true }).click();
  await page.getByLabel("Mật khẩu hiện tại", { exact: true }).fill("MotorAdmin!2026");
  await page.getByLabel("Mật khẩu mới", { exact: true }).fill("PersonalAdmin!2026");
  await page.getByLabel("Nhập lại mật khẩu mới", { exact: true }).fill("PersonalAdmin!2026");
  await page.getByRole("button", { name: "Lưu mật khẩu mới" }).click();
  await expect(page.getByRole("button", { name: "Đăng nhập", exact: true })).toBeVisible();
  expect(changed).toBe(true); expect(liveCalls).toBe(0);
});
}

test("người chỉ xem bị khóa lệnh; thu hồi quyền xem che dashboard", async ({ page }) => {
  let allowed = ["telemetry"];
  await page.route("**/api/auth/session", (r) => r.fulfill({ json: { user: { ...admin, username: "viewer", is_admin: false, permissions: allowed } } }));
  await page.route("**/api/motor/live", (r) => r.fulfill({ json: live }));
  await page.goto("/iot-monitoring/");
  for (const name of ["Chạy động cơ", "Dừng động cơ", "PWM 75%", "Reset cảnh báo PC", "Xuất CSV"]) {
    await expect(page.getByRole("button", { name, exact: true })).toBeDisabled();
  }
  await expect(page.getByText(/Một số thao tác đã khóa/)).toBeVisible();
  await page.getByRole("button", { name: "Tài khoản", exact: true }).click();
  await expect(page.getByRole("link", { name: "Quản lý tài khoản" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Đổi mật khẩu", exact: true })).toBeDisabled();
  allowed = [];
  await expect(page.getByRole("heading", { name: "Cần quyền truy cập" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Điều khiển PWM" })).toHaveCount(0);
});

test("Admin tạo tài khoản, đổi quyền và đặt mật khẩu tạm trên mobile", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route("**/api/auth/session", (r) => r.fulfill({ json: { user: admin } }));
  let users = [admin];
  const writes: Record<string, unknown>[] = [];
  await page.route("**/api/admin/users", (r) => {
    if (r.request().method() === "POST") {
      const payload = r.request().postDataJSON(); writes.push(payload);
      users = [...users, { ...admin, ...payload, active: true, must_change_password: true }];
    }
    return r.fulfill({ json: { users } });
  });
  await page.route("**/api/admin/user", (r) => { writes.push(r.request().postDataJSON()); return r.fulfill({ json: { users } }); });
  await page.goto("/iot-monitoring/?admin=1");
  await page.getByLabel("Tên đăng nhập mới").fill("operator");
  await page.getByLabel("Mật khẩu tạm", { exact: true }).fill("OperatorTemp!2026");
  await page.getByRole("button", { name: "Tạo tài khoản", exact: true }).click();
  const editor = page.getByRole("form", { name: "Tài khoản operator" });
  await editor.getByLabel("Dừng động cơ", { exact: true }).check();
  await editor.getByLabel("Chạy động cơ", { exact: true }).check();
  await editor.getByLabel("Cho phép tự đổi mật khẩu", { exact: true }).check();
  await editor.getByLabel("Mật khẩu tạm mới", { exact: false }).fill("OperatorReset!2026");
  await editor.getByRole("button", { name: "Lưu tài khoản" }).click();
  await expect(editor.getByRole("status")).toContainText("Đã lưu");
  expect(writes[0].username).toBe("operator");
  expect(writes[1].permissions).toEqual(expect.arrayContaining(["start", "stop", "change_password"]));
  expect(writes[1].password).toBe("OperatorReset!2026");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  const shadows = await page.locator(".admin-page button:enabled, .admin-page .monitor-outline").evaluateAll((buttons) => buttons.filter((button) => button.getBoundingClientRect().height > 0).map((button) => getComputedStyle(button).boxShadow));
  for (const shadow of shadows) expect(shadow).not.toBe("none");
  await page.screenshot({ path: "test-results/auth-admin-mobile.png", fullPage: true });
});

test("tài khoản thường chỉ hiện đổi mật khẩu khi Admin cấp quyền; thu hồi đóng form", async ({ page }) => {
  let granted = false;
  await page.route("**/api/auth/session", (r) => r.fulfill({ json: { user: {
    ...admin, username: "operator", is_admin: false,
    permissions: granted ? ["telemetry", "change_password"] : ["telemetry"],
  } } }));
  await page.route("**/api/motor/live", (r) => r.fulfill({ json: live }));
  await page.goto("/iot-monitoring/");
  await expect(page.getByRole("heading", { name: "Điều khiển PWM" })).toBeVisible();
  await page.getByRole("button", { name: "Tài khoản", exact: true }).click();
  const change = page.getByRole("button", { name: "Đổi mật khẩu", exact: true });
  await expect(change).toBeDisabled();
  granted = true;
  await expect(change).toBeEnabled();
  await change.click();
  await expect(page.getByRole("button", { name: "Lưu mật khẩu mới" })).toBeVisible();
  granted = false;
  await expect(change).toBeDisabled();
  await expect(page.getByRole("button", { name: "Lưu mật khẩu mới" })).toHaveCount(0);
});
