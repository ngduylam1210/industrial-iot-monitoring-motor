import { test, expect } from "./fixtures";

const live = { connection: "Connected", control_supported: true, port: "COM8", detail: "USB fixture",
  motor_running: false, fault: 0, ml_enabled: false, quality: "NO_DATA", latest: null, history: [],
  pwm: 50, output_pwm: 0, direction: "cw", retry_state: 0, model: "fixture", threshold: -0.01,
  decision_function: null, consecutive: 0, anomaly_seconds: 0, confirmed: false, alarm: "ML_OFF", model_error: null };

test("rotor quay rõ, đảo chiều và dừng theo readback; mất USB không suy đoán đã dừng", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  let state = { ...live };
  await page.route("**/api/motor/live", (route) => route.fulfill({ json: state }));
  await page.goto("/iot-monitoring/");
  const rotor = page.locator(".motor-animation-rotor");
  const drawing = page.locator(".motor-animation");
  const playing = () => rotor.evaluate((element) => getComputedStyle(element).animationPlayState);
  await expect(drawing).toHaveAttribute("data-running", "false");
  expect(await playing()).toBe("paused");
  state = { ...state, motor_running: true };
  await expect(drawing).toHaveAttribute("data-running", "true");
  expect(await playing()).toBe("running");
  const frame = await rotor.evaluate((element) => getComputedStyle(element).transform);
  await expect.poll(() => rotor.evaluate((element) => getComputedStyle(element).transform)).not.toBe(frame);
  state = { ...state, direction: "ccw" };
  await expect(drawing).toHaveAttribute("data-direction", "ccw");
  expect(await rotor.evaluate((element) => getComputedStyle(element).animationDirection)).toBe("reverse");
  state = { ...state, control_supported: false };
  await expect(drawing).toHaveAttribute("data-running", "false");
  await expect(drawing).toContainText("Chưa xác nhận chuyển động");
  expect(await playing()).toBe("paused");
  state = { ...state, connection: "Disconnected" };
  await expect(drawing).toContainText("Chưa xác nhận chuyển động");
});

test("minh họa sáng/tối trên mobile và tôn trọng reduced-motion", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 844 });
  await page.route("**/api/motor/live", (route) => route.fulfill({ json: { ...live, motor_running: true } }));
  await page.goto("/iot-monitoring/");
  const drawing = page.locator(".motor-animation");
  await expect(drawing).toHaveAttribute("data-running", "true");
  expect(await page.locator(".motor-animation-rotor").evaluate((element) => getComputedStyle(element).animationName)).toBe("none");
  await page.getByRole("button", { name: "Chuyển sang giao diện sáng", exact: true }).click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await drawing.scrollIntoViewIfNeeded();
  await drawing.screenshot({ path: "test-results/motor-animation-light.png" });
});
