import { expect, test } from "./fixtures";
import { readFile } from "node:fs/promises";

function snapshot(overrides = {}) {
  const sample = { ms: 2100, mV: 12040, mA: 321, mW: 3865, rpm: 117,
    ml_enabled: false, alarm: "ML_OFF", received_at: new Date().toISOString(), session: 1 };
  return { connection: "Connected", port: "COM8", detail: "USB CDC · protocol v1",
    control_supported: true, pwm: 75, output_pwm: 0, direction: "cw", retry_state: 0,
    motor_running: false, fault: 0, ml_enabled: false, quality: "OK", latest: sample,
    history: [{ ...sample, ms: 2000 }, sample], model: "isolation_forest_v5_augmented",
    threshold: -0.01396, decision_function: null, consecutive: 0, anomaly_seconds: 0,
    confirmed: false, alarm: "ML_OFF", model_error: null, ...overrides };
}

test("kết quả ML gốc và dữ liệu ANOMALY màu đỏ trên cả hai theme", async ({ page }) => {
  const base = snapshot().latest;
  const history = [
    { ...base, ms: 100, alarm: "NORMAL", ml_enabled: true },
    { ...base, ms: 200, alarm: "ANOMALY", ml_enabled: true },
    { ...base, ms: 300, alarm: "ML_OFF", ml_enabled: false },
  ];
  let state = snapshot({ pwm: 75, output_pwm: 75, motor_running: true,
    ml_enabled: true, alarm: "ANOMALY", decision_function: -0.04, history });
  await page.route("**/api/motor/live", (r) => r.fulfill({ json: state }));
  await page.goto("/iot-monitoring/");
  await page.getByRole("button", { name: "Mẫu đo · 3", exact: true }).click();
  await expect(page.locator(".monitor-ml-values .ml-anomaly")).toHaveText("Bất thường");
  await expect(page.locator(".monitor-ml-footer")).toContainText("Bật/tắt ML bằng PB13");
  for (const theme of ["dark", "light"]) {
    if (theme === "light") await page.getByRole("button", { name: "Chuyển sang giao diện sáng", exact: true }).click();
    const table = page.locator(".monitor-table");
    await expect(table.locator("tr.is-anomaly")).toHaveCount(1);
    const red = theme === "dark" ? "rgb(255, 179, 179)" : "rgb(156, 32, 43)";
    for (const cell of await table.locator("tr.is-anomaly td").all()) {
      await expect(cell).toHaveCSS("color", red);
    }
    await expect(page.locator(".ml-anomaly")).toHaveCSS("color", red);
    for (const label of ["NORMAL", "ML_OFF"]) {
      const cell = table.getByRole("cell", { name: label, exact: true });
      expect(await cell.evaluate((node) => getComputedStyle(node).color)).not.toBe(red);
    }
    await expect(page.getByText(/ML_UNCALIBRATED|ML_SETTLING|Chưa hiệu chuẩn|Đang ổn định/)).toHaveCount(0);
  }
  state = snapshot({ ml_enabled: true, alarm: "NORMAL", decision_function: 0.1 });
  await expect(page.locator(".monitor-ml-values .ml-anomaly")).toHaveCount(0);
});

test("chỉ còn PWM 0/75/100, không có nút chiều quay hoặc ML web", async ({ page }) => {
  const requests: object[] = [];
  await page.route("**/api/motor/live", (r) => r.fulfill({ json: snapshot({ ml_control_supported: true }) }));
  await page.route("**/api/motor/command", (r) => {
    requests.push(r.request().postDataJSON());
    return r.fulfill({ json: { accepted: true, id: 98 } });
  });
  await page.goto("/iot-monitoring/");
  const presets = page.getByRole("group", { name: "Mức PWM" });
  await expect(presets.getByRole("button")).toHaveText(["0%", "75%", "100%"]);
  await expect(page.getByRole("button", { name: /Thuận|Nghịch|ML ON|ML OFF|Bật ML|Tắt ML/ })).toHaveCount(0);
  for (const value of [0, 75, 100]) {
    await page.getByRole("button", { name: `PWM ${value}%`, exact: true }).click();
    await expect(page.locator(".command-feedback")).toContainText("ACK #98");
  }
  expect(requests).toEqual([0, 75, 100].map((value) => ({ type: "pwm", value })));
});

test("phép đo đúng đơn vị; không có nhiệt độ; dữ liệu cũ và cảm biến lỗi thành dấu gạch", async ({ page }) => {
  let state = snapshot();
  await page.route("**/api/motor/live", (r) => r.fulfill({ json: state }));
  await page.goto("/iot-monitoring/");
  await expect(page.getByRole("article", { name: "Điện áp", exact: true })).toContainText("12,04");
  await expect(page.getByRole("article", { name: "Dòng điện", exact: true })).toContainText("321");
  await expect(page.locator(".monitor-chart")).toHaveCount(4);
  await expect(page.getByText(/nhiệt độ|°C/i)).toHaveCount(0);
  state = snapshot({ quality: "STALE" });
  await expect(page.getByRole("article", { name: "Điện áp", exact: true }).locator("strong")).toHaveText("—");
  state = snapshot({ fault: 1, quality: "SENSOR_FAULT" });
  await expect(page.getByRole("alert")).toContainText("Mất cảm biến INA219");
  await expect(page.getByRole("button", { name: "Chạy động cơ", exact: true })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Dừng động cơ", exact: true })).toBeEnabled();
});

test("lệnh chờ ACK, HALT ưu tiên và phản hồi cũ không ghi đè", async ({ page }) => {
  await page.route("**/api/motor/live", (r) => r.fulfill({ json: snapshot() }));
  let releaseRun: (() => void) | undefined;
  const commands: string[] = [];
  await page.route("**/api/motor/command", async (r) => {
    const command = r.request().postDataJSON();
    commands.push(command.type);
    expect(r.request().headers()["x-motor-agent"]).toBe("1");
    if (command.type === "run") {
      await new Promise<void>((resolve) => { releaseRun = resolve; });
      await r.fulfill({ status: 409, json: { error: "Lệnh bị hủy bởi yêu cầu dừng" } });
    } else await r.fulfill({ json: { accepted: true, id: 42 } });
  });
  await page.goto("/iot-monitoring/");
  await page.getByRole("button", { name: "Chạy động cơ", exact: true }).click();
  await expect(page.locator(".command-feedback")).toContainText("Đang chờ ACK");
  await expect(page.getByRole("button", { name: "PWM 75%", exact: true })).toBeDisabled();
  await page.getByRole("button", { name: "Dừng động cơ", exact: true }).click();
  await expect(page.locator(".command-feedback")).toContainText("ACK #42");
  releaseRun?.();
  await expect(page.locator(".monitor-events")).toContainText("Lệnh bị hủy");
  await expect(page.locator(".command-feedback")).toContainText("ACK #42");
  expect(commands).toEqual(["run", "halt"]);
});

test("mất agent không tự chuyển mô phỏng; từ chối lệnh không tự gửi lại", async ({ page }) => {
  let offline = false;
  let count = 0;
  await page.route("**/api/motor/live", (r) => offline ? r.fulfill({ status: 503 }) : r.fulfill({ json: snapshot() }));
  await page.route("**/api/motor/command", (r) => {
    count++;
    return r.fulfill({ status: 504, json: { error: "Hết thời gian chờ ACK; kết quả chưa xác định." } });
  });
  await page.goto("/iot-monitoring/");
  await page.getByRole("button", { name: "Chạy động cơ", exact: true }).click();
  await expect(page.locator(".command-feedback")).toContainText("chưa xác định");
  offline = true;
  await expect(page.getByRole("button", { name: "Chạy động cơ", exact: true })).toBeDisabled();
  await expect(page.locator(".monitor-intro-status")).toContainText("Chưa xác định");
  expect(count).toBe(1);
  await expect(page).not.toHaveURL(/demo=1/);
});

test("đăng nhập và reset PC không gửi lệnh motor", async ({ page }) => {
  let authenticated = false;
  let reset = 0;
  let command = 0;
  await page.route("**/api/motor/live", (r) => r.fulfill(authenticated ? { json: snapshot() } : { status: 401 }));
  await page.route("**/api/auth/session", (r) => r.fulfill(authenticated ? { json: { user: { username: "admin", is_admin: true, active: true, must_change_password: false, permissions: ["telemetry", "reset_pc"] } } } : { status: 401, json: {} }));
  await page.route("**/api/auth/login", async (r) => { authenticated = true; await r.fulfill({ json: { authenticated: true } }); });
  await page.route("**/api/motor/reset-alarm", (r) => { reset++; return r.fulfill({ json: snapshot() }); });
  await page.route("**/api/motor/command", (r) => { command++; return r.fulfill({ json: { accepted: true } }); });
  await page.goto("/iot-monitoring/");
  await page.getByLabel("Tên đăng nhập", { exact: true }).fill("admin");
  await page.getByLabel("Mật khẩu", { exact: true }).fill("ma-kiem-thu-khong-phai-bi-mat");
  await page.getByRole("button", { name: "Đăng nhập", exact: true }).click();
  await page.getByRole("button", { name: "Reset cảnh báo PC", exact: true }).click();
  await expect(page.locator(".monitor-events")).toContainText("Đã reset bộ đếm trên PC");
  expect(reset).toBe(1); expect(command).toBe(0);
});

test("xuất CSV giữ số đo gốc, RPM âm và chỉ một BOM", async ({ page }) => {
  const state = snapshot();
  state.history[1].rpm = -117;
  await page.route("**/api/motor/live", (r) => r.fulfill({ json: state }));
  await page.goto("/iot-monitoring/");
  await page.getByRole("button", { name: "Mẫu đo · 2" }).click();
  const downloaded = page.waitForEvent("download");
  await page.getByRole("button", { name: "Xuất CSV", exact: true }).click();
  const path = await (await downloaded).path();
  const content = await readFile(path!, "utf8");
  expect(content.startsWith("\uFEFF\"received_at\"")).toBe(true);
  expect(content).toContain(",12040,321,3865,-117,");
});

for (const width of [1440, 1280, 1024, 768, 390, 320]) {
  test(`màn hình tối ${width}px: bề mặt đồng màu, không tràn ngang`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.route("**/api/motor/live", (r) => r.fulfill({ json: snapshot() }));
    await page.goto("/iot-monitoring/");
    await expect(page.getByRole("heading", { name: "Điều khiển PWM" })).toBeVisible();
    for (const theme of ["dark"]) {
      await expect(page.locator(".monitor[data-monitor-theme]")).toHaveAttribute("data-monitor-theme", theme);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      const position = await page.locator(".monitor-sidebar").evaluate((element) => getComputedStyle(element).position);
      expect(position).toBe(width <= 760 ? "fixed" : "static");
      await page.screenshot({ path: `test-results/monitor-${width}-${theme}.png`, fullPage: true });
    }
  });
}

test("nút 3D lún khi giữ chuột; trạng thái ON chỉ đổi theo readback", async ({ page }) => {
  let running = false;
  let commands = 0;
  await page.route("**/api/motor/live", (r) => r.fulfill({ json: snapshot({ motor_running: running }) }));
  await page.route("**/api/motor/command", (r) => {
    commands++;
    return r.fulfill({ json: { accepted: true, id: 51 } });
  });
  await page.goto("/iot-monitoring/");
  const run = page.getByRole("button", { name: "Chạy động cơ", exact: true });
  const stop = page.getByRole("button", { name: "Dừng động cơ", exact: true });
  await expect(run).toBeEnabled();
  await expect(run).toHaveAttribute("aria-pressed", "false");
  await expect(stop).toHaveAttribute("aria-pressed", "true");
  await run.scrollIntoViewIfNeeded();
  const raised = await run.evaluate((el) => ({
    shadow: getComputedStyle(el).boxShadow,
    y: new DOMMatrix(getComputedStyle(el).transform).m42,
  }));
  expect(raised.shadow).not.toBe("none");
  await run.hover();
  await page.mouse.down();
  await expect.poll(() => run.evaluate((el) => new DOMMatrix(getComputedStyle(el).transform).m42)).toBeGreaterThan(raised.y);
  expect(commands).toBe(0);
  await page.screenshot({ path: "test-results/monitor-button-pressed.png" });
  await page.mouse.up();
  await expect(page.locator(".command-feedback")).toContainText("ACK #51");
  await expect(run).toHaveAttribute("aria-pressed", "false");
  running = true;
  await expect(run).toHaveAttribute("aria-pressed", "true");
  await expect(stop).toHaveAttribute("aria-pressed", "false");
  expect(commands).toBe(1);
});

test.describe("thao tác cảm ứng", () => {
  test.use({ hasTouch: true, isMobile: true });
  for (const viewport of [{ width: 320, height: 740 }, { width: 390, height: 844 }, { width: 844, height: 390 }]) {
    test(`điều hướng đáy, vùng chạm và không che nội dung ${viewport.width}×${viewport.height}`, async ({ page }) => {
      await page.setViewportSize(viewport);
      await page.route("**/api/motor/live", (r) => r.fulfill({ json: snapshot() }));
      await page.goto("/iot-monitoring/");
      const navigation = page.getByRole("navigation", { name: "Điều hướng giám sát" });
      await expect(navigation).toBeInViewport();
      expect(await page.locator(".monitor-sidebar").evaluate((el) => getComputedStyle(el).position)).toBe("fixed");
      const bounds = await page.locator(".monitor-sidebar").boundingBox();
      expect(bounds!.y + bounds!.height).toBeCloseTo(viewport.height, 0);
      for (const label of ["Điều khiển", "Tín hiệu", "Nhật ký", "Tổng quan"]) {
        const link = navigation.getByRole("link", { name: label, exact: true });
        const target = await link.getAttribute("href");
        await link.tap();
        await expect(link).toHaveAttribute("aria-current", "location");
        const section = await page.locator(target!).boundingBox();
        expect(section!.y).toBeGreaterThanOrEqual(0);
        expect(section!.y).toBeLessThan(bounds!.y);
      }
      const sizes = await page.locator(".monitor button, .monitor-sidebar nav a").evaluateAll((elements) => elements.filter((element) => element.getBoundingClientRect().height > 0).map((element) => {
        const box = element.getBoundingClientRect();
        return { label: element.textContent, width: box.width, height: box.height };
      }));
      for (const size of sizes) {
        expect(size.width, String(size.label)).toBeGreaterThanOrEqual(44);
        expect(size.height, String(size.label)).toBeGreaterThanOrEqual(44);
      }
      await page.locator(".monitor-footer").scrollIntoViewIfNeeded();
      const footer = await page.locator(".monitor-footer").boundingBox();
      expect(footer!.y + footer!.height).toBeLessThanOrEqual(bounds!.y);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      await page.screenshot({ path: `test-results/monitor-touch-${viewport.width}.png` });
    });
  }
});
