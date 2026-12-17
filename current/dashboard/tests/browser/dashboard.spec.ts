import { test, expect } from "./fixtures";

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
  await page.goto("/iot-monitoring/");
  await expect(page.getByText("USB · COM8")).toBeVisible();
  await expect(page.getByText("PB13 · ML OFF")).toBeVisible();
  await expect(page.getByRole("article", { name: "Điện áp", exact: true })).toContainText("12,04");
  await page.getByRole("button", { name: "Mẫu đo · 2" }).click();
  await expect(page.getByRole("table")).toContainText("117");
  await expect(page.locator(".monitor-chart")).toHaveCount(4);
  await expect(page.getByText(/nhiệt độ|°C/i)).toHaveCount(0);
  mlEnabled = true;
  await expect(page.getByText("PB13 · ML ON")).toBeVisible();
  await expect(page.getByRole("alert")).toContainText("Bất thường liên tục ≥ 2 giây");
  await page.getByRole("button", { name: "Reset cảnh báo PC" }).click();
  await page.getByRole("button", { name: "Sự kiện", exact: false }).click();
  await expect(page.locator(".monitor-events")).toContainText("Đã reset bộ đếm trên PC.");
  expect(resetCount).toBe(1);
});


test("web motor controls send presets and lock direction while running", async ({ page }) => {
  let running = false;
  let pwm = 50;
  let direction = "cw";
  const commands: Array<{ type: string; value?: number | string }> = [];
  await page.route("**/api/motor/live", async (route) => {
    await route.fulfill({ json: {
      connection: "Connected", port: "COM8", detail: "USB CDC", ml_enabled: false,
      motor_running: running, fault: 0, latest: null, history: [], quality: "NO_DATA",
      model: "v5_augmented", decision_function: null, threshold: -0.01,
      consecutive: 0, anomaly_seconds: 0, confirmed: false, alarm: "ML_OFF", model_error: null,
      control_supported: true, pwm, output_pwm: running ? pwm : 0, direction, retry_state: 0,
    }});
  });
  await page.route("**/api/motor/command", async (route) => {
    const command = route.request().postDataJSON();
    commands.push(command);
    if (command.type === "pwm") pwm = command.value;
    if (command.type === "run") running = true;
    if (command.type === "halt") running = false;
    if (command.type === "direction") direction = command.value;
    await route.fulfill({ json: { accepted: true, id: commands.length } });
  });
  await page.goto("/iot-monitoring/");
  const controls = page.getByRole("region", { name: "Điều khiển PWM" });
  await controls.getByRole("button", { name: "PWM 75%", exact: true }).click();
  await expect(controls.getByRole("button", { name: "PWM 75%", exact: true })).toHaveAttribute("aria-pressed", "true");
  await controls.getByRole("button", { name: "Chạy động cơ", exact: true }).click();
  await expect(controls.getByRole("button", { name: "Nghịch", exact: true })).toBeDisabled();
  await controls.getByRole("button", { name: "Dừng động cơ", exact: true }).click();
  await expect(controls.getByRole("button", { name: "Nghịch", exact: true })).toBeEnabled();
  await controls.getByRole("button", { name: "Nghịch", exact: true }).click();
  await expect.poll(() => commands).toEqual([
    { type: "pwm", value: 25 }, { type: "run" }, { type: "halt" }, { type: "direction", value: "ccw" },
  ]);
});
