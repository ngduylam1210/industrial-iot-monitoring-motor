# Architecture Decision Records

## ADR-024 — Restore original inference and red anomaly text

P0-012, explicit owner request: remove uncalibrated/settling handling from
P0-010/ADR-022 and restore original per-valid-sample scoring when ML is ON.
No PWM gate, settling timer, or PWM-change alarm reset. Model/scaler/threshold
and the original two-second continuous-anomaly confirmation/A-N bridge remain.
Faults, invalid data, gaps, OFF and disconnect still reset PC continuity and
never generate a false Normal or clear a latched MCU fault.

ANOMALY table rows and current ML conclusion use the theme's red danger color;
the text label remains for accessibility. NORMAL and ML_OFF keep normal colors.
PB13-only ML mode and forward-only 0/75/100 controls remain. Restored scoring
does not fix known per-PWM training coverage: the reported 75% example will
again score ANOMALY and may invoke the existing protection bridge after its
original confirmation interval. No inference threshold is tuned to hide this.
This turn changes PC/web only; no firmware flash is required for this change.

## ADR-023 — Forward-only and three selected PWM levels

P0-011, owner request 2026-12-15: supersedes ADR-022's web ML mode control
and ADR-014's direction/arbitrary duty commands. Active web/API offer only
RUN/HALT and PWM 0/75/100. Retired direction and ML requests are rejected before
USB; stored permission names remain parseable for existing account compatibility
but have no control route or Admin checkbox. ML is controlled by physical PB13.

Firmware rejects the retired operations with negative ACK, rejects other
selected PWM values and advertises mlctl=0. Motor_Control coasts on any
unexpected reverse request. No pin/timer change. RUN/nonzero PWM from the
agent also require forward readback to avoid driving an old reverse-configured
firmware. Existing STOP/watchdog and all sensor/current/voltage/stall/AI faults
remain. The internal overload reduction to 50% remains a protection response,
not a selectable preset; the owner did not request removing physical protection.

P0-010's explicit ML abstention at uncalibrated 75%, logging and original-model
threshold stay. Older evidence is historical; no per-PWM calibration or hardware
acceptance is inferred from feature removal. See P0-011-FORWARD-ONLY.md.

## ADR-022 — ML mode from web and explicit uncalibrated PWM state

P0-010, owner request 2026-12-15, supersedes ADR-011's PB13-only authority.
Web uses explicit ML 0/1 commands, permission `ml`, firmware capability mlctl,
ACK and STATE readback. PB13 toggles the same MCU variable; reset defaults OFF.
Commands run in main, never start motor or clear ai_alarm_flag/protection.

The reported 75% sample scores -0.0395618 against the registered -0.0139606
threshold; training Normal current minimum is 62 mA, versus reported 53 mA.
No PWM-labelled validation exists in the registered training dataset. Do not
retune a threshold or add three rows as a new Normal dataset to conceal this.
Retain legacy scoring only at commanded/output 100% forward; other/unknown
contexts explicitly abstain (ML_UNCALIBRATED), with no automatic A or N.
This temporarily reduces ML protection coverage at unsupported setpoints;
it does not establish those points as safe. STM32 physical cutoffs remain.
Previously sent A and latched faults remain until existing valid recovery/reset.

Proposed 2 s software settling after context changes resets PC continuity,
then resumes existing scoring/2 s anomaly confirmation at the legacy setting.
Heartbeat updates with identical context do not extend settling. Record PWM,
output and direction in PC logs for subsequent measured per-PWM validation.
No model/scaler/dataset/threshold, pin/timer, or electrical limit changes.
100% itself still needs physical bench acceptance. See P0-010-WEB-ML.md.

## ADR-021 — Giai đoạn hiện tại dùng gateway PC, bỏ qua ESP32

Theo yêu cầu chủ dự án, ghi kế hoạch bổ sung tầng mạng/đo kiểm cho môn Thiết kế
hệ thống IoT; không thêm ESP32 trong giai đoạn hiện tại. Giữ STM32 ↔ USB CDC ↔ PC
và điều khiển REST có quyền/ACK. MQTT nếu triển khai sẽ ở PC, chỉ telemetry/trạng thái,
worker riêng và thực hiện sau các P0 còn actionable; không đưa MQTT vào firmware.
Đây là quyết định phạm vi và kế hoạch, chưa phải triển khai/kiểm chứng MQTT.
Chi tiết: current/dashboard/docs/IOT_NETWORK_PLAN.md. Không thay hoặc đóng các gate phần cứng.

## ADR-020 — Khôi phục lựa chọn sáng/tối

WEB-006: chủ dự án yêu cầu bỏ nhãn motor/INA219 và KHÔNG GIAN THIẾT BỊ,
thêm lại nút sáng/tối. Header giữ IoT Monitoring, bỏ cả nhãn phụ STM32 · INA219.
Yêu cầu này thay phần chỉ-dark của ADR-018; cả hai bảng màu vẫn đồng màu, không
gradient/glow, giữ nút nổi. ThemeProvider dùng chung cho Login/dashboard/Admin,
lưu `iot-monitoring-theme` trong localStorage, đọc sớm trước render để tránh nháy
sai bảng màu. Storage không dùng được vẫn cho phép đổi trong phiên hiện tại.
Không thay quyền, API, firmware hoặc trạng thái phần cứng.

## ADR-019 — IoT Monitoring dưới subpath và cloud chỉ là bản sao bất đồng bộ

WEB-005 theo yêu cầu chủ dự án: frontend base `/iot-monitoring/`, root chuyển hướng,
API giữ `/api/*` và cookie Path=/ để cùng origin. Dấu slash cuối là URL chuẩn,
query Admin được giữ khi redirect. Không thêm backend sở hữu USB hoặc thay firmware.
Named Tunnel dùng token môi trường, origin loopback và hostname `iot-monitoring.<domain>`;
connector service riêng vẫn được hỗ trợ bằng launcher -SecureCookie.

Supabase dùng worker nền, queue giới hạn 2.000, batch tối đa 100, UUID/idempotent
upsert và retry có backoff. Không có HTTP cloud trên luồng USB hoặc trong khóa auth.
SQLite/CSV giữ vai trò cục bộ; cloud có thể thiếu sự kiện sau đầy queue/restart, không
cam kết exactly-once hay tự backfill. Quyền cloud không thay quyền vận hành trên PC.
Thêm bảng audit SQLite và API Admin riêng; không lưu password/hash/session vào audit/cloud.
Phiên vẫn ở RAM: restart đăng nhập lại; lỗi mạng tạm thời giữ danh tính UI nhưng khóa
thao tác đến khi xác minh lại. Các P0 phần cứng và gate bàn thử/Git vẫn mở.

## ADR-018 — Dark solid và một menu tài khoản

Theo yêu cầu mới của chủ dự án WEB-004, giao diện hiện hành chỉ dùng nền
tối charcoal/slate đồng màu, viền rõ; bỏ gradient/blur/glow cả trong minh họa
motor. Nút nổi dùng highlight và bóng cạnh cứng có blur bằng 0, trạng thái
nhấn xuống; áp dụng cả nút modal, tài khoản, Admin, tab, nav và summary.

Gom thao tác tài khoản vào một nút mở dialog gốc của trình duyệt: desktop
ở góc phải, mobile dạng sheet có safe-area, hỗ trợ Escape/focus trap.
Không đưa lại banner lớn, màn hình demo hoặc Dashboard trước đã bỏ. Quyền
`demo` chỉ là trường tương thích có chú thích trong Admin, không mở route.

Yêu cầu mới quy định cấp/reset mật khẩu phải buộc đổi ở lần tiếp theo:
mọi mật khẩu tạm được đổi đúng một lần bằng mật khẩu hiện tại, sau đó user
thường không được tự đổi nữa nếu chưa được cấp `change_password`. Admin
vẫn có toàn quyền. Điều này thay phần miễn đổi lần đầu/reset trước đây;
không thay mật khẩu hoặc ép reset hàng loạt các tài khoản đã ổn định.
Giữ việc thu hồi phiên và mọi liên động/ACK/Q trước đây. Không sửa firmware.

## ADR-017 — HTTPS Internet qua agent USB hiện có

Theo yêu cầu chủ dự án đưa giao diện lên web, dùng Cloudflare Tunnel trỏ
vào agent loopback 8765, giữ cùng origin cho giao diện/API và cookie Secure.
Không đưa riêng dist lên hosting vì không nối được USB. Chế độ `-Internet`
kiểm tra Admin đã đổi mật khẩu trước khi tạo tunnel, không tạo DB/tài khoản
mới ở bước kiểm tra. Dùng cloudflared portable chính thức, không cài service.

Quick Tunnel cho URL tạm, đã kiểm tra truy cập HTTPS và Login/API thực.
Domain cố định cần tài khoản/tên miền của chủ dự án. PC giữ USB vẫn phải
bật/chạy agent; không thêm MCU/peripheral, không chỉnh firmware. Script
dừng phiên kiểm tra PID/tên/lệnh trước khi dừng tiến trình để tránh dừng
nhầm PID tái sử dụng. Đóng tab không tự dừng motor như chính sách hiện có.

## ADR-016 — Tài khoản do Admin cấp và quyền trước khi ghi USB

Cập nhật theo yêu cầu chủ dự án: chỉ Admin tự đổi mật khẩu mặc định.
Tài khoản thường cần quyền `change_password` do Admin cấp; UI ẩn nút/form
khi thiếu quyền và API trả 403. Tài khoản thường không được cấp quyền dùng
mật khẩu Admin đặt, không bị ép đổi ở lần đầu/reset. Với DB cũ, cờ đổi
bắt buộc chỉ có hiệu lực nếu là Admin hoặc đã có quyền tự đổi. Admin vẫn
có quyền reset mật khẩu mọi tài khoản; đổi/reset tiếp tục thu hồi phiên.

Theo yêu cầu chủ dự án WEB-003 ngày 2026-12-14, thay mã truy cập chung bằng
SQLite cục bộ, mật khẩu băm PBKDF2-HMAC-SHA256 600.000 vòng và phiên riêng.
Cài mới dùng `admin` / `MotorAdmin!2026`, bắt buộc đổi trước mọi thao tác.
Không có đăng ký; chỉ Admin cấp/reset/khóa tài khoản và đổi quyền.

Quyền bám khả năng hiện có: telemetry, RUN, HALT, PWM, chiều, reset bộ đếm
PC, CSV UI và mock demo. Không tạo lệnh chỉnh ngưỡng/hiệu chuẩn hay ngoại vi.
Frontend có cổng đăng nhập bao phủ cả legacy/demo/admin; backend kiểm tra
phiên/quyền cho từng API, rồi kiểm tra lại trước ghi USB với lệnh đang chờ.
Quyền Chạy cần quyền Dừng; không khóa Admin hoạt động cuối cùng. Đổi/reset
mật khẩu thu hồi phiên. DB ở `current/.local/` bỏ qua Git, tách khỏi dist.

Agent/serial/ML giữ kiến trúc hiện có. Không có API không xác thực ở
loopback nữa; WebSocket đề xuất cũ không được mở từ demo với cơ chế này.
Đăng xuất/thu hồi quyền không tự dừng motor; firmware bảo vệ độc lập như cũ.

## ADR-015 — Giao diện WEB-002 dùng đường USB hiện có

Trạng thái: ĐÃ KIỂM CHỨNG PHẦN MỀM, CHỜ BÀN THỬ — 2026-12-14.

Theo yêu cầu chủ dự án, màn hình `/` dùng phong cách kem/xanh lá từ
`ui-ux.jpg`. Giữ màn hình trước ở `/?legacy=1` và demo ở `/?demo=1`.
Dùng agent PC/REST cùng origin và lệnh USB có ACK của WEB-001; không thêm
backend độc lập, peripheral, MQTT hoặc thay firmware. Tăng bộ đệm PC lên
600 mẫu để hiển thị 60 giây ở 10 Hz, giữ xóa bộ đệm khi reconnect.

Giao diện chỉ cung cấp lệnh có trong firmware: PWM, chiều, RUN, HALT.
PB13 giữ quyền bật/tắt ML; reset PC không xóa lỗi STM32. Chờ ACK và trạng
thái đọc lại, ưu tiên HALT, không tự gửi lại RUN. Các P0 và giới hạn mất
Q của WEB-001 giữ nguyên; đóng tab không phải lệnh dừng.

Bổ sung theo yêu cầu chủ dự án: kiểu nút nổi 3D chỉ phản hồi thao tác,
không dự đoán trạng thái phần cứng. Nút Chạy/Dừng có đèn và `aria-pressed`
theo readback. Điều hướng dùng chung một component: sidebar trên desktop,
thanh cố định đáy trên màn hình hẹp/cảm ứng; không chứa lệnh motor. Theo dõi
cuộn để đánh dấu vùng hiện tại và chừa safe-area cùng khoảng cuối trang.

## ADR-014 — Web hosting and acknowledged USB motor commands

Status: IMPLEMENTED_PARTIALLY_VERIFIED — 2026-12-12, WEB-001, explicit owner request.

Extend the existing PC agent to serve the built dashboard and API from one
origin, with a private access code and HttpOnly session cookie. Use an HTTPS
tunnel for Internet access or direct LAN hosting. No new MCU, sensor or gateway
hardware. Static hosting alone cannot reach the PC's USB device.

Supersedes ADR-011's agent restriction only for the new acknowledged remote
protocol. Keep legacy START/STOP as telemetry controls. New M{id} RUN/HALT/PWM/
CW/CCW requests are queued by the USB ISR and applied in the main loop; ACK
means firmware acceptance, not proof of physical motion. Old firmware is
monitor-only. The PC does not retry commands after a timeout or reconnect.

Keep protection thresholds and pin/timer configuration. HALT preserves faults
and cancels retry by locking its existing state; recovery remains local PB12.
Direction requires 2 s stopped and |RPM| < 1, a conservative software interlock
that still needs bench verification. Logical duty is inverted for reverse
according to TI DRV8871's truth table; duty zero always coasts. Main loop uses
the selected duty and caps it at 50% for the existing warning reduction.

Remote RUN ownership stops after 3.5 s without agent Q heartbeat. Browser or
Internet loss while the agent remains running does not stop the motor. This
policy is disclosed in the deployment guide. Firmware builds and mocked PC
tests do not close hardware P0 items or authorize a claim of physical safety.
Source DIR is PB0; historical PA1 documentation is inconsistent, wiring remains
VERIFY_REQUIRED. No board is automatically flashed.

## ADR-001 — Keep STM32 as edge/data-acquisition controller
Status: ACCEPTED

STM32 handles motor control, encoder/RPM, INA219, protection and data preparation. ESP32/backend/ML are future layers.

## ADR-002 — Stabilize bare-metal before FreeRTOS
Status: ACCEPTED

The existing firmware is polling/bare-metal. Hardware correctness has priority over architectural refactoring.

## ADR-003 — 10 Hz measurement V1
Status: ACCEPTED

Measurement period is 100 ms. PWM frequency is separate and targeted at 20 kHz.

## ADR-004 — Treat specifications as evidence levels
Status: ACCEPTED

Every numeric parameter is labeled CONFIRMED, VERIFY_REQUIRED, or PROPOSED. Comments are not treated as proof when configuration contradicts them.

## ADR-005 — Markdown + YAML hybrid project state
Status: ACCEPTED

YAML stores machine-readable state. Markdown stores human-readable plans, decisions, evidence and context. `backlog.yaml` is the task source of truth.

## ADR-006 — Dashboard mô phỏng độc lập theo yêu cầu người dùng
Status: ACCEPTED — 2026-11-08

Người dùng yêu cầu dashboard React/TypeScript và xác nhận thiết kế theo hai PNG trong `designs/templates/`. Triển khai riêng trong `dashboard/`, nhận mẫu mô phỏng mỗi 300 ms; không thay đổi chu kỳ đo 100 ms, cấu hình ngoại vi hay chính sách bảo vệ của firmware. Nhiệt độ chỉ mô phỏng, không bổ sung cảm biến. Bộ chuyển tiếp WebSocket được chuẩn bị theo hợp đồng đề xuất; chưa khẳng định tương thích với giao thức điều khiển STM32 hiện có. Không đóng các P0 phần cứng bằng bằng chứng kiểm thử mô phỏng. Trạng thái nghiệm thu dashboard theo UI-001.

## ADR-007 — Lifecycle folders and versioned PC artifacts
Status: ACCEPTED — 2026-11-15, explicit owner request (ORG-001)

Place the currently used firmware V1, PC/ML V4 and dashboard under `current/`.
Archive PC/ML V0–V3 under `archived/v0/` through `archived/v3/`; keep the two
version sequences distinct. Store raw measurements/reference inputs under
`current/STM32_Project/data/raw/`, and all generated, cleaned or split datasets
under the relevant version's `data/in-progress/`. Synthetic Normal V2/V3 must
not be described as new hardware runs.

Retain backups, old build products, patch scripts and caches under `obsolete/`;
delete no original files. Keep governance documents and local environment at
the project root. Use `current/tools/project_layout.py` to maintain historical
cross-version data references without duplicating or changing datasets/models.
Record old/new paths and size for every moved file and SHA-256 for project
files outside installed npm dependencies. Firmware source, peripheral settings,
safety logic, ML thresholds and learned model bytes remain unchanged.

This administrative work follows an explicit owner request while P0 hardware
items remain open; it does not close or reprioritize those hardware items.

## ADR-008 — Original-row Normal-first PC experiment
Status: ACCEPTED — 2026-11-17, explicit owner request (DATA-001)

Create an isolated research dataset under current/STM32_Project/data/in-progress/normal_first_v5
from the three original Normal serial CSV logs and three historical reference XLSX files.
Preserve measurements, labels, timestamps, seven-column schema and original workbook
presentation. Keep row/file/hash provenance in sidecars. Train only on Normal;
validation/test target at least 98% Normal using predeclared contiguous fault excerpts.
This is a benchmark sampling choice, not measured real-world fault prevalence.

Use chronological blocks with 5 s Normal embargo because independent runs per
operating condition are insufficient; explicitly report that session-level independence
is not established. Fit candidate scaler/model on training only, calibrate using
validation only, and compare AI-only V4/V5 on common new test plus unchanged legacy
test. Save all threshold policies, including regressions; do not deploy or overwrite V4.
File lineage is CONFIRMED; historical experimental provenance remains VERIFY_REQUIRED.
This owner-authorized PC experiment does not close or alter active hardware P0 items.

## ADR-009 — Defer successor dataset and record unperformed misalignment
Status: ACCEPTED — 2026-11-17, owner direction after DATA-001

Retain V5 as a retrospective report experiment with its stated limits; defer
additional measurement/dataset replacement to DATA-002 unless actual report
acceptance requires stronger evidence. Prioritize future independent Normal
medium-load runs, historical provenance checks and independent fault events.
Misalignment (anomaly_misalign) is NOT_PERFORMED and NOT_EVALUATED, tracked as
DATA-003; its collection-menu entry is not measurement or detection evidence.
Both follow-up items are DEFERRED outside the current sprint. Do not claim
three evaluated fault types or generalization to independent runs. Active P0
hardware requirements remain open. Details: DATA-FUTURE-IMPROVEMENTS.md.

## ADR-010 — V5 Augmented là cấu hình PC mặc định

Status: ACCEPTED — 2026-12-10, chủ dự án yêu cầu sử dụng tập mới (DATA-004).

Đăng ký `best_train_data.csv` cùng cặp model/scaler `03_interpolate_target`
và ngưỡng đã chọn trên validation. Cấu hình này được dùng mặc định khi
huấn luyện lại, báo cáo dữ liệu và suy luận realtime trên PC. Tập train có
2.412 dòng nội suy truy vết được. Validation/test sạch giữ theo V5.

Realtime có tùy chọn `--model v4` dùng đúng cặp model/scaler và ngưỡng V4.
Giữ các ngưỡng vật lý và giao thức UART hiện có. Việc đổi mặc định PC
không nghiệm thu phần cứng. R-013 và các hạng mục P0 tiếp tục theo dõi.

## ADR-011 — PB13 chỉ điều khiển suy luận ML trên PC

Status: ACCEPTED — 2026-12-10, P1-004.

PB13 dùng pull-up nội hiện có và debounce 40 ms theo tick. Mỗi lần nhấn
ổn định đổi chế độ ML. Khi reset, ML mặc định OFF. PB12 và bảo vệ tại chỗ
giữ hành vi hiện có. Agent đăng ký `@STATE` qua `Q\n`. Collector thủ
công vẫn dùng `START/STOP` và CSV 5 trường trên đường USB.

Agent mở API loopback cho dashboard, dùng V5 Augmented đã đăng ký, ghi
log giám sát riêng và giữ nút reset trong phạm vi bộ đếm trên PC. Agent
không phát lệnh tác động motor hay cập nhật model. UI-001 vẫn truy cập
được dưới `/?demo=1`.


## ADR-012 — Connect PC ML alarm to existing STM32 protection

Status: ACCEPTED FOR IMPLEMENTATION — 2026-12-11, P0-007, owner approval in session.

Supersedes ADR-011's prohibition on agent motor commands only. The agent now
sends newline-framed A after 2 s of continuous valid ML anomaly, and reasserts
A on each confirmed scored sample. It sends N on the first valid scored Normal
sample (and after reconnect if Normal). No N is sent on OFF, model/sensor error,
missing data, web reset or process exit. A/N use existing CDC commands and the
existing protection state machine, not direct PWM or start commands. No model,
threshold, hardware, pin or firmware edits are included. Web reset stays PC-only.

CONFIRMED_FROM_SOURCE: firmware waits 1.2 s for AI stall after startup grace,
then stops, waits 2 s and retries up to three times. Sending A is not proof of
physical stopping; the protocol has no per-command ACK. VERIFY_REQUIRED: actual
stop and reset on the installed board. Retry telemetry is suppressed for 2 s,
equal to the retry evaluation window, so recovery N may arrive too late. No
change to this safety/retry policy is made without measured bench evidence.


## ADR-013 — Owner-requested stall timing and retry policy

Status: IMPLEMENTED_SOFTWARE_PENDING_BENCH — 2026-12-11, P0-008.

Owner requested the existing |RPM| < 15 AND current >= 1000 mA threshold,
2 s continuous confirmation and three retry windows of 1.5 s. Existing 2 s
stopped waits between attempts and 1.5 s startup grace are retained. Recovery
requires |RPM| >= 15, current < 1000 mA and no AI A for the final 500 ms.
Transient initial recovery resets confirmation. Third failed retry locks;
PB12 reset leaves the motor stopped. Higher-priority faults can stop sooner.

This supersedes ADR-012's 1.2 s firmware confirmation and 2 s retry timings.
PC ML remains an independent trigger: 2 s on PC plus 2 s on firmware if the
physical rule did not trigger earlier. No model or electrical threshold change.
Q mode bypasses startup telemetry filtering ONLY while RETRYING so valid Normal
can clear A; legacy START collectors and ordinary starts retain their 2 s filter.
No sensor/timer/pin/driver replacement or Flash-capacity change is included.
All timing is tick-based with loop latency; physical safety is VERIFY_REQUIRED.
