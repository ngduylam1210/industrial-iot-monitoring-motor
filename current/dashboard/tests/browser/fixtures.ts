import { test as base, expect } from "@playwright/test";
export const adminUser = { username: "admin", is_admin: true, active: true, must_change_password: false,
  permissions: ["telemetry", "start", "stop", "pwm", "direction", "ml", "reset_pc", "export", "demo", "change_password"] };
export const test = base.extend<{ authenticatedSession: void }>({
  authenticatedSession: [async ({ page }, use) => {
    await page.route("**/api/auth/session", (route) => route.fulfill({ json: { user: adminUser } }));
    await use();
  }, { auto: true }],
});
export { expect };
