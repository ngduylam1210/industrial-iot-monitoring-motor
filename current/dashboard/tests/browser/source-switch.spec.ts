import { test, expect } from "./fixtures";

test("mất agent vẫn ở màn hình phần cứng và khóa điều khiển", async ({ page }) => {
  await page.route("**/api/motor/live", (route) => route.fulfill({ status: 503, body: "Unavailable" }));
  await page.goto("/iot-monitoring/");
  const controls = page.getByRole("region", { name: "Điều khiển PWM" });
  await expect(controls.getByRole("button", { name: "Chạy động cơ", exact: true })).toBeDisabled();
  await expect(controls).toContainText("Chưa sẵn sàng");
});
