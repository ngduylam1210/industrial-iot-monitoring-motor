# WEB-001 — 2026-12-12

## Triển khai HTTPS Internet — 2026-12-14

Trạng thái hiện hành: **PUBLIC_QUICK_TUNNEL_VERIFIED_PENDING_BENCH_AND_GIT**.
Các ghi nhận chưa có URL/công cụ tunnel phía dưới thuộc các phiên cũ.

Theo yêu cầu chủ dự án, đã tải cloudflared portable từ kho Cloudflare chính
thức: phiên bản **2026.12.0**, đặt tại `current/.local/bin/cloudflared.exe`.
Không cài driver hay system service. Xác nhận Admin hiện tại đã đổi mật
khẩu, không dùng mật khẩu bootstrap; không phát hiện STM32 CDC 0483:5740.

Ban đầu đã phát hiện agent local đang chạy, PID 17432, chưa bật Secure cookie.
Sau khi xác nhận đúng đường dẫn agent dự án, khởi động lại trong chế độ
HTTPS Internet; DB tài khoản giữ nguyên, các phiên đăng nhập cũ hết hiệu lực.
Agent/tunnel hiện chạy nền, record tại `current/.local/web/latest.json`.
URL: **https://thunder-rear-relief-hit.trycloudflare.com** (URL tạm).

Đã triển khai `start_web.ps1 -Internet`: kiểm tra Admin, từ chối port 8765
đang dùng, tải/tìm cloudflared, build, tạo Quick Tunnel HTTP/2 và chạy agent
loopback với `--secure-cookie`. Script giữ UTF-8 BOM và cấu hình UTF-8 cho
stdout Python/PowerShell. Đã sửa lỗi cp1252 khi xuất thông báo Python.
`stop_internet.ps1` đối chiếu PID/tên/lệnh trước khi dừng phiên đã ghi nhận.

| Kiểm tra | Kết quả |
|---|---|
| Build production trong lần triển khai | PASS, 1987 module, 6,31 giây |
| Cloudflared kết nối edge | PASS, Registered tunnel connection, sin24, HTTP/2 |
| GET HTTPS `/` | **200**, HTML 1151 byte |
| GET HTTPS `/api/auth/session` chưa có cookie | **401** |
| GET HTTPS `/api/motor/live` chưa có cookie | **401** |
| Chrome mở URL Internet, màn hình 390×844 | **PASS**: Login hiển thị, không hiện điều khiển trước đăng nhập, telemetry API 401 |
| Cổng kiểm tra Admin: 5 pytest | **5 PASS**, 1,30 giây |
| Launcher thực thi harness PowerShell 5.1 | PASS, giữ tiếng Việt/tham số/cwd; không mở COM trong harness |
| Script dừng: harness khớp PID và PID không liên quan | PASS, mọi Stop-Process được stub; phiên thật vẫn chạy |

Các kiểm tra API HTTPS và Chrome thực hiện qua mạng ngoài sandbox sau khi
kết nối trong sandbox bị từ chối. Công cụ đọc web không truy cập được URL
tạm, nhưng urllib và Chrome ngoài sandbox xác nhận thành công; không lấy
log tunnel đơn thuần làm bằng chứng trang đã truy cập được. Ảnh tại
`current/dashboard/.verification/public-login.png` (bỏ qua Git).

Không đăng nhập thay chủ dự án bằng mật khẩu riêng, không gửi RUN/PWM/HALT,
không nạp firmware hay xác nhận đo thực. Agent chạy nhưng chưa có thiết bị
USB CDC tương ứng. Các P0/bench/Git vẫn mở. URL tạm hoạt động khi PC và
agent/tunnel còn chạy; không cam kết uptime hoặc tên miền ổn định. Hướng dẫn
chạy/dừng và domain cố định: `current/dashboard/docs/INTERNET.md`.
Commit đề xuất: `WEB-001: triển khai HTTPS Internet qua Cloudflare Tunnel`.

Status: **IMPLEMENTED_PARTIALLY_VERIFIED_PENDING_DEPLOYMENT_AND_BENCH**. Not Done.

## Follow-up — hardware screen visibility, 2026-12-12

Owner reported seeing only simulation in `current/dashboard`. Confirmed port
5173 serves another application (EL ENG), agent port 8765 was not listening,
and the existing dist bundle predated the new remote controls. Production build
now succeeds in this environment (Vite 7.3.7, 2018 transformed modules, TypeScript
PASS). The production-build BLOCKED entries below describe the earlier attempt.

Added an always-visible source selector for real hardware and simulation,
retaining real hardware as the default and no simulation fallback on API failure.
Clarified `.env.example`: mock transport applies only to the demo screen.
Vite dev/preview and Playwright now use dedicated port 18764 with strictPort.

Started the existing agent and preview server. Verified HTTP 200 for dashboard
and proxied `/api/motor/live` at `http://127.0.0.1:18764/`. Agent responds:
`Disconnected`, `port:null`, `Chờ STM32 USB CDC 0483:5740`, controls unavailable.
Serial enumeration lists COM4/5/6/7 without USB VID/PID and no matching STM32 CDC;
no unknown COM device was opened and no motor command was sent.

Three browser regression tests added for default hardware, return from demo,
offline control locking and mobile visibility. Browser execution remains BLOCKED:
Playwright worker `spawn EPERM`; isolated headless Chrome also fails OS IPC access.
No browser PASS or hardware connection is claimed. Runtime process IDs/logs are
in ignored `current/dashboard/.verification/hardware-view/`.

Owner requested Markdown review, web access and PWM/direction controls. Read
project instructions/state/backlog/sprint, engineering decisions/risks,
dashboard README/API/verification and hardware debug notes before changing
the motor path. Existing uncommitted P0-007/P0-008 and data work were retained.

## Implemented

- Agent serves built dashboard plus API on one origin with private access code
  and HttpOnly/SameSite cookie. HTTPS supports Secure cookie. No secrets in Vite.
- Live dashboard controls PWM 0/25/50/75/100%, run, halt, CW/CCW; old firmware
  capability stays disabled. Displays commanded duty and firmware output duty.
- Serial worker remains the sole COM owner. One outstanding command, matching
  ACK, 3 s timeout, no automatic retries and cancellation on disconnect.
- USB ISR queues requests; main loop changes motor state. Halt cancels pending
  retry without clearing protection. Direction requires stopped state for 2 s
  and encoder |RPM| < 1. Remote run stops after 3.5 s without agent Q heartbeat.
- Reverse PWM complement follows TI DRV8871 truth table. PWM 0 coasts. Existing
  warning caps output at 50%; no electrical threshold/pin/timer changes.
- Browser polling expires after 2.5 s without an HTTP response. Agent loss
  disables controls. Browser close/Internet loss alone does not stop a motor
  while its PC agent continues sending Q; deployment guide states this policy.
- Launch script, Release build tool and Internet/LAN instructions added in
  [WEB_DEPLOYMENT.md](../current/dashboard/docs/WEB_DEPLOYMENT.md).

## Executed evidence

| Check | Result |
|---|---|
| Python agent + new web tests | **22 PASS** |
| Firmware protection/remote ARM behavioral suites | **2 modules SKIPPED**, test-only `unicorn` unavailable |
| Frontend core tests, `node --test --test-isolation=none tests/core.test.ts` | **15 PASS** |
| TypeScript `npx.cmd tsc -b` | **PASS** |
| Release firmware, `python -B current/tools/build_firmware.py` | **PASS, 35 sources** |
| Release size | text 42,448 B, data 848 B, bss 8,560 B; text + data 43,296 B |
| Frontend production build | **BLOCKED**, Vite/esbuild child process `spawn EPERM` |
| Browser tests | **NOT RUN**, current frontend production build blocked; additional remote controls scenario prepared |
| Public URL | **NOT DEPLOYED**, hosting selection/configuration pending; `cloudflared` absent from PATH |
| Board flash/bench | **NOT PERFORMED** |

Release artifacts are under `current/dashboard/.verification/web-control/release/`
(ignored generated files), not the previous P0-008 binaries. Existing linker
RWX LOAD segment warning persists. Existing Debug/Flash capacity mismatch
R-017 is not closed by the smaller Release build.

PC tests cover capability freshness, invalid PWM/types, running direction and
fault/retry interlocks, wrong ACK rejection, single serial send, stop priority,
expired queued commands, disconnect cancellation, authentication/cookies,
POST header requirement and static path traversal.

Prepared ARM tests exercise production remote functions and PWM complement,
but were not executed. Attempted test dependency installation could not resolve
`unicorn` in the available package source. Do not count prepared tests as PASS.
An initial Python test assertion needed heartbeat-aware expectations; fixed.
An HTTP fixture initially hit restricted pytest temporary directory permissions;
using a dedicated generated workspace directory allowed all 22 PC tests to pass.

`npm run build` first exposed an invalid button variant; corrected and TypeScript
passed. Build still fails on sandbox child spawning, including with native Vite
config loading. Plain `npm test` also hit child spawn restrictions; Node's
`--test-isolation=none` ran all 15 core tests successfully. Existing `dist/` is
not evidence of this change; rebuild it successfully before serving the web app.

## Bench and deployment gates

1. Verify actual DIR wiring. `main.h/.ioc` use PB0; historical PA1 documentation
   disagrees. The change does not remap pins or claim the installed board matches.
2. On the bench, verify coast at PWM 0 and halt, correct duty/polarity at all
   presets in both directions, stable stopped reversal interlock and unchanged
   sensor/overcurrent/undervoltage behavior.
3. Verify halt during retry cannot restart, remote Q loss stops remote runs,
   PB12 reset leaves motor stopped and no stale ACK/timeout restarts a motor.
4. Rebuild frontend outside the restricted child-process environment; run
   browser login/control/error/mobile checks. Start agent with a private code.
5. Select LAN or HTTPS tunnel, configure operator-owned deployment and verify
   access from another device. No public URL has been created in this session.
6. Record bench/deployment evidence and Git traceability before marking Done.

Hardware P0 status remains open. ACK is firmware acceptance, not physical motion
or safety certification. Sources: [TI DRV8871 datasheet](https://www.ti.com/lit/ds/symlink/drv8871.pdf)
and [Cloudflare Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/).
