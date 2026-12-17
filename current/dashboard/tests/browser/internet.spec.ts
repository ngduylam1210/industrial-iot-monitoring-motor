import { test, expect } from "./fixtures";

const sample = { ms: 100, mV: 12000, mA: 210, mW: 2520, rpm: -23,
  received_at: "2026-12-14T10:20:30.000+07:00", session: 1, ml_enabled: false, alarm: "ML_OFF" };
const live = { connection: "Connected", port: "COM8", detail: "USB fixture", control_supported: true,
  pwm: 50, output_pwm: 0, direction: "cw", retry_state: 0, motor_running: false, fault: 0,
  ml_enabled: false, quality: "OK", latest: sample, history: [sample], last_sample_at: sample.received_at,
  model: "fixture", threshold: -0.01, decision_function: null, consecutive: 0,
  anomaly_seconds: 0, confirmed: false, alarm: "ML_OFF", model_error: null };

test("IoT Monitoring: mất agent giữ thời điểm cuối, khóa lệnh và tự phục hồi", async ({ page }) => {
  let offline = false;
  let stale = false;
  await page.route("**/api/motor/live", (route) => route.fulfill(offline ? { status: 503, json: {} } : { json: { ...live, quality: stale ? "STALE" : "OK" } }));
  await page.goto("/iot-monitoring/");
  await expect(page).toHaveTitle("IoT Monitoring");
  await expect(page.locator(".monitor-brand")).toContainText("IoT Monitoring");
  await expect(page.getByText(/Connected \/ agent/)).toContainText(sample.received_at);
  stale = true;
  await expect(page.getByText(/Stale \/ mẫu/)).toBeVisible();
  offline = true;
  await expect(page.getByText(/Agent Offline \/ mất kết nối PC/)).toContainText(sample.received_at);
  await expect(page.getByRole("button", { name: "Chạy động cơ", exact: true })).toBeDisabled();
  offline = false; stale = false;
  await expect(page.getByRole("button", { name: "Chạy động cơ", exact: true })).toBeEnabled();
});

test("mạng kiểm tra phiên lỗi không đăng xuất; 401 sau restart yêu cầu Login", async ({ page }) => {
  let session = 200;
  await page.route("**/api/motor/live", (route) => route.fulfill({ json: live }));
  await page.goto("/iot-monitoring/");
  await expect(page.getByRole("button", { name: "Chạy động cơ", exact: true })).toBeEnabled();
  await page.route("**/api/auth/session", (route) => session === 200 ? route.fallback() : route.fulfill({ status: session, json: {} }));
  session = 503;
  await expect(page.getByText(/Không xác minh được phiên qua mạng/)).toBeVisible({ timeout: 8000 });
  await expect(page.getByRole("button", { name: "Đăng nhập", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Chạy động cơ", exact: true })).toBeDisabled();
  session = 200;
  await expect(page.getByRole("button", { name: "Chạy động cơ", exact: true })).toBeEnabled({ timeout: 8000 });
  session = 401;
  await expect(page.getByRole("button", { name: "Đăng nhập", exact: true })).toBeVisible({ timeout: 8000 });
});
