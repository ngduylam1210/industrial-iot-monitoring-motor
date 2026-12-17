# Risk Register

P0-012, explicit owner request: original scoring restored at all PWM levels;
uncalibrated/settling abstention removed. Known 75% domain mismatch/false
positive risk remains: original model results and automatic A/N bridge apply
again, with the original two-second confirmation. Red text indicates model
ANOMALY, not independently verified hardware fault. No threshold/model edits
or accuracy claim. See [P0-012-ORIGINAL-ML.md](P0-012-ORIGINAL-ML.md).

P0-011, 2026-12-15: owner restricts operation to forward and selected PWM
0/75/100; reverse/web ML commands are retired in API and firmware. This
removes those operating modes but does not resolve the unverified IN2 wiring,
stationary encoder noise, 75% ML calibration or hardware protection gates.
PB13-only ML mode and internal overload duty reduction remain. Old installed
firmware/agent must be updated; legacy reverse readback blocks RUN/nonzero PWM.
See [P0-011-FORWARD-ONLY.md](P0-011-FORWARD-ONLY.md).

P0-010, 2026-12-15: owner-reported false anomaly at 75% reproduced from the
registered model (53 mA below Normal training minimum 62 mA). Reduced/unknown
PWM and reverse now explicitly abstain; ML protection is unavailable there,
not a Normal verdict. Physical STM32 protection remains; existing AI A/faults
are not cleared by OFF/abstention. Need measured per-PWM Normal/fault runs and
independent validation before claiming support. Legacy 100% scoring and all
bench gates remain unaccepted. See [P0-010-WEB-ML.md](P0-010-WEB-ML.md).

WEB-003, 2026-12-14: xác thực username/password và quyền API đã kiểm tra
bằng HTTP/USB giả và Chrome. Bootstrap `admin / MotorAdmin!2026` là thông
tin công khai có chủ đích để cài local, bắt buộc đổi trước sử dụng; đổi trên
loopback trước mở LAN/Internet. Các P0 phần cứng vẫn giữ trạng thái hiện có.
Đăng xuất/thu hồi quyền không dừng lệnh đã tới firmware. DB và `.env` cần
được chủ máy bảo vệ/sao lưu ở cấp hệ điều hành. Chưa nghiệm thu bo thật.

| ID | Risk | Impact | Probability | Mitigation | Status |
|---|---|---|---|---|---|
| R-001 | PWM actually 1 kHz instead of 20 kHz | High | High | Verify RCC/APB/TIM2 and measure | OPEN |
| R-002 | Encoder mode/CPR mismatch | High | High | Verify datasheet + TIM3 config + measured counts | OPEN |
| R-003 | INA219 calibration mismatch | High | Medium | Recompute from Rshunt/Current_LSB and compare to reference | OPEN |
| R-004 | INA219 failure represented as zero | High | Medium | Add sensor fault state | OPEN |
| R-005 | Protection threshold exceeds practical driver/motor limit | High | Medium | verify motor + DRV8871 + RILIM + PSU | OPEN |
| R-006 | LCD or blocking delay disturbs sampling | Medium | Medium | measure loop jitter; separate display update | OPEN |
| R-007 | Dashboard UI-001: TypeScript và kiểm thử lõi đã PASS sau di chuyển; Vite build bị spawn EPERM, chưa có kiểm thử trình duyệt | Medium | High | Chạy build/Playwright trong môi trường cho phép esbuild tạo tiến trình; xem current/dashboard/docs/VERIFICATION.md | OPEN |
| R-008 | Nhầm START/STOP ghi dữ liệu với lệnh cơ cấu chấp hành khi tích hợp dashboard | High | Medium | Xác minh giao thức motor riêng, ACK và ưu tiên dừng; xem dashboard/docs/API.md | OPEN |
| R-009 | Driver trả -1.0 A khi đọc dòng lỗi nhưng Read_INA219 kiểm tra i_a < -10.0 A; có thể lọt lỗi đọc dòng riêng | High | High | Tạo thay đổi P0 riêng để thống nhất trạng thái lỗi và kiểm thử mất cảm biến; ORG-001 không thay firmware | OPEN |
| R-010 | CDC cần phân biệt START và STOP ghi telemetry từ công cụ cũ | High | High | P1-004 phân tích lệnh theo dòng. STOP tắt stream và giữ khóa lỗi. Kiểm chứng trên bo vẫn chờ. | VERIFY_REQUIRED |
| R-011 | Model lưu bởi scikit-learn 1.9.1 trong khi môi trường kiểm tra là 1.9.0; có cảnh báo khi nạp V2 | Medium | High | Ghi môi trường tái lập và kiểm tra tương thích riêng; không tự retrain hoặc ghi đè model | OPEN |
| R-012 | Root chưa là Git repository nên chưa có commit truy vết ORG-001 | Medium | High | Giữ manifest, hash, log và trạng thái VERIFIED_PENDING_GIT; chưa đánh dấu Done theo DoD | OPEN |
| R-013 | DATA-001 chỉ có các đoạn thời gian cùng phiên; chưa kiểm chứng phiên độc lập, nguồn thực nghiệm XLSX và nhãn kế thừa | High | High | Giữ nguồn/dòng/hash, embargo 5 s, công bố giới hạn; thu thêm phiên độc lập trước nghiệm thu ML | OPEN |
| R-014 | Giảm tỷ lệ anomaly hoặc đổi ngưỡng có thể che mất recall và gây hiểu nhầm cải thiện do dữ liệu | High | High | So sánh V4/V5 trên cùng test, giữ mọi ngưỡng và legacy stress test; báo recall từng loại lỗi, sự kiện, PR-AUC và FPR | OPEN |

| R-015 | PC ML alert previously had no A/N bridge; P0-007 now sends A/N but has no command ACK or bench stopping evidence | High | High | Test installed firmware, PWM stop, retry and reset; agent console says request sent, not stopped | VERIFY_REQUIRED |
| R-016 | Retry telemetry blackout previously prevented timely Normal/N; P0-008 bypasses startup filtering for Q retry samples | High | Medium | 4 ARM telemetry cases PASS; verify actual Normal/N and final 500 ms recovery during 1.5 s retry on board | VERIFY_REQUIRED |

| R-017 | Existing linker declares 128K Flash despite STM32F103C8 project identity; Debug text+data 68572 B exceeds 64K | High | High | Release -Os text+data 42108 B fits 64K; verify actual MCU capacity and align linker in separate P0 audit; do not flash oversized Debug image assuming 128K | OPEN |
| R-018 | Owner-requested 2 s stalled run and three 1.5 s retries may exceed unverified motor/driver thermal or supply limits | High | VERIFY_REQUIRED | Preserve independent 1.3 A / 500 ms, sensor and undervoltage cutoffs; bench validation required before safety acceptance | VERIFY_REQUIRED |
WEB-001 (2026-12-12): remote motor control is implemented but pending production
frontend build, public deployment and physical bench verification. Source DIR
PB0 conflicts with historical PA1 notes. Reverse PWM correction needs scope
and motor verification. Browser loss does not stop the motor while the agent
continues Q heartbeats; firmware watchdog covers agent/USB heartbeat loss for
remote RUN. See [WEB-001-VERIFICATION.md](WEB-001-VERIFICATION.md).
# WEB-005 — Internet và bản sao cloud

- Named Tunnel cần chủ dự án tạo route/DNS/token; connector trực tuyến không chứng minh
  origin hoặc phần cứng hoạt động. PC ngủ/tắt/USB mất làm điều khiển từ xa không sẵn sàng.
- Supabase queue ở RAM và có giới hạn; quá tải/restart có thể mất bản cloud. CSV/audit
  cục bộ vẫn cần sao lưu; không tự backfill/xóa dữ liệu hay mở policy anon.
- Service role và tunnel token là bí mật phía PC. Không đưa vào VITE_*, Git hoặc chia sẻ log.
- Đóng tab/logout không dừng motor khi agent vẫn gửi Q. ACK không thay xác nhận @STATE/RPM;
  thao tác vật lý và watchdog còn cần bàn thử, không đóng các P0 hiện có.

P0-009 (2026-12-15): owner reports stationary shaft at low duty despite 11 RPM
and reverse no-motion. Small ARR+1 arithmetic fix does not resolve physical
acceptance. IN2 PB0/PA1 mismatch, stationary encoder edges and startup duty
remain VERIFY_REQUIRED. Do not increase PWM or suppress RPM to conceal this.
See [P0-009-PWM-AUDIT.md](P0-009-PWM-AUDIT.md).
