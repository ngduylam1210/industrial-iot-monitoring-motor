# Active Sprint

P0-012: owner restores original ML scoring/display, removes UNCALIBRATED and
SETTLING, requests red anomaly data. PWM-independent scoring and original
confirmation/A-N bridge restored; model unchanged. 143 Python / 17 Chrome
PASS, production web build PASS. No firmware changes or production restart.
See engineering/P0-012-ORIGINAL-ML.md. Prior PWM abstention policy is historical.

P0-011, owner scope change 2026-12-15: only forward, selected PWM 0/75/100,
RUN/HALT. Remove web ML mode and direction controls; API/firmware reject the
retired commands. PB13 and physical protection retained. 143 Python PASS,
2 ARM modules SKIP, 23 Chrome PASS; web/Release builds PASS. No flash/bench/Git.
See engineering/P0-011-FORWARD-ONLY.md. Earlier P0-010 web ML control is retired.

P0-010, owner clarification 2026-12-15: add ML ON/OFF on web using dedicated
permission, capability, ACK and MCU mode readback. Reproduce 75% false anomaly;
explicitly abstain at uncalibrated PWM rather than relabeling Normal or tuning
the model. 43 Python PASS/2 ARM SKIP, 24 Chrome PASS; web/Release builds PASS.
No flash/restart/physical acceptance. See engineering/P0-010-WEB-ML.md.

DOC-001 bản sửa 2: theo phản hồi chủ dự án, bản chính được viết lại theo bố cục và
văn phong đồ án gốc, đổi tên môn/đề tài trên bìa; 35 trang, 5 chương, giữ nguyên
các bảng kết quả chính và hình gốc được chọn. Xem DOC-001-REVISION-2.md.

DOC-001 theo yêu cầu chủ dự án ngày 2026-12-15: xây dựng ba tài liệu báo cáo IoT,
giữ hai trang bìa nguồn và đúng năm chương trong báo cáo chính. Đối chiếu firmware,
USB, API, gateway, Web và bằng chứng mạng; không thay kiến trúc hoặc đóng P0.
Nguồn và kiểm tra kết xuất tại current/baocao-moi; xem DOC-001-VERIFICATION.md.

WEB-007: thay minh họa cũ bằng rotor lớn quay theo trạng thái STM32, có chiều
thuận/nghịch, dừng khi mất đồng bộ; không thay phần cứng/API. Xem WEB-007-VERIFICATION.md.

WEB-006: theo yêu cầu mới, gọn header còn IoT Monitoring và thêm lại sáng/tối,
lưu lựa chọn khi tải lại; không thay phần cứng/quyền. Kiểm chứng ở WEB-006-VERIFICATION.md.

WEB-005 theo yêu cầu chủ dự án: IoT Monitoring tại `/iot-monitoring/`, Named Tunnel,
cloud Supabase tùy chọn bất đồng bộ, audit SQLite và phục hồi phiên khi mạng lỗi.
Phần mềm kiểm chứng riêng; Named/Supabase thực và USB cần cấu hình/chạy bàn thử.
Không đóng P0 phần cứng hoặc gate Git. Xem engineering/WEB-005-VERIFICATION.md.

WEB-004 theo yêu cầu chủ dự án: dark solid, nút nổi trên toàn bộ UI và
Account Menu gọn. Build, 34 Python, 29 Chrome và kiểm tra cuối 5 menu/hover
PASS. Policy cấp/reset buộc đổi tạm một lần; user thường muốn tự đổi thêm
cần quyền Admin cấp. Không đóng P0 phần cứng; xem WEB-004-VERIFICATION.md.

WEB-001 triển khai Internet theo yêu cầu chủ dự án: HTTPS Quick Tunnel đã
khởi động và kiểm tra Login/API thực ngày 2026-12-14. URL và loại URL tạm
ghi trong project_state.yaml; hướng dẫn `current/dashboard/docs/INTERNET.md`.
Không phát hiện STM32 CDC; các gate nạp bo/đo thực/P0 và Git vẫn mở.

WEB-003, yêu cầu chủ dự án 2026-12-14: bổ sung tài khoản Admin cấp và
phân quyền trên từng API/lệnh USB, bao phủ màn hình mới/legacy/demo. Không
đổi firmware hoặc ngưỡng; các P0 và nghiệm thu trên bo vẫn mở. Hướng dẫn:
`current/dashboard/docs/AUTHENTICATION.md`.

Yêu cầu chủ dự án 2026-12-14: WEB-002 triển khai giao diện giám sát mới theo
`ui-ux.jpg`, sử dụng agent và điều khiển có ACK của WEB-001. Phần mềm đã
kiểm chứng riêng; nạp bo, đo thực và các P0 hiện có vẫn chờ. Bằng chứng:
`engineering/WEB-002-VERIFICATION.md`. Không đánh dấu Done phần cứng.

Yêu cầu bổ sung WEB-002: nút 3D có phản hồi nhấn, vùng chạm ≥ 44 px và
điều hướng cố định đáy trên điện thoại, kể cả cảm ứng xoay ngang. Không đổi
firmware hoặc chính sách điều khiển; bằng chứng ghi cùng biên bản WEB-002.

Owner request 2026-12-12: WEB-001 adds authenticated web hosting and acknowledged
USB PWM/direction controls. Software implementation is recorded separately in
engineering/WEB-001-VERIFICATION.md; deployment and bench gates remain open.
The existing P0 backlog is not closed by this owner-requested integration work.

Sprint: S01
Length: 7 days
Sprint Goal: "Establish a verified baseline of the existing STM32 hardware configuration without changing architecture."

## Cập nhật vị trí file — ORG-001, 2026-11-15

Theo yêu cầu trực tiếp của chủ dự án, firmware hiện ở
`current/STM32_Project/motor/`; hướng dẫn debug ở `current/docs/DEBUG_GUIDE.md`;
lịch sử Done ở `archived/project-history/DONE.md`. Các đường dẫn ngắn trong
nhật ký Day 1 dưới đây được giữ như lịch sử. Việc sắp xếp và kiểm tra phần mềm
không hoàn thành các P0 phần cứng trong Sprint này. ORG-001 đã triển khai và
kiểm tra, còn chờ truy vết Git vì thư mục gốc chưa là Git repository.

## Sprint Backlog

Ghi chú ngày 2026-11-17: kế hoạch dữ liệu DATA-002 và lệch trục DATA-003 được
ghi ở `engineering/DATA-FUTURE-IMPROVEMENTS.md`, trạng thái DEFERRED, ngoài
sprint hiện tại. Giữ V5 cho báo cáo hồi cứu với giới hạn công bố; lệch trục
chưa thực hiện/chưa đánh giá. Không thay trạng thái nghiệm thu các P0.

| ID | Task | Priority | State | Estimate |
|---|---|---|---|---:|
| P0-001 | Audit STM32 timer/GPIO/I2C/encoder mapping | P0 | DONE | 3 |
| P0-004 | Encoder specification/mode verification (1980 CPR) | P0 | DONE | 5 |
| P0-002 | PWM audit and correction plan (20 kHz, ARR 3599) | P0 | IN_PROGRESS | 3 |
| P0-003 | DRV8871 safe-stop audit | P0 | IN_PROGRESS | 3 |
| P0-005 | INA219 calibration/config audit | P0 | IN_PROGRESS | 5 |
| P1-002 | Kích hoạt USART1 và phát chuỗi Telemetry 10 Hz CSV | P1 | NEXT | 5 |

## Daily log

### Day 1
- Planned: Audit phần cứng và cấu hình Timer, Encoder, I2C.
- Done: Hoàn thành audit P0-001; xác thực CPR encoder P0-004 (11 PPR * 45 * 4 = 1980); hoàn thiện file hướng dẫn debug DEBUG_GUIDE.md.
- Blocked: Chưa kích hoạt khối USART1 truyền dữ liệu telemetry lên PC.
- Evidence: TEST_LOG.md (T-ENC-01), DEBUG_GUIDE.md, archive/DONE.md.

### Day 2
- Planned:
- Done:
- Blocked:
- Evidence:

### Day 3
- Planned:
- Done:
- Blocked:
- Evidence:

### Day 4
- Planned:
- Done:
- Blocked:
- Evidence:

### Day 5
- Planned:
- Done:
- Blocked:
- Evidence:

### Day 6
- Planned:
- Done:
- Blocked:
- Evidence:

### Day 7
- Planned:
- Done:
- Blocked:
- Evidence:


### Owner-requested protection update — 2026-12-11

P0-008: 2 s stall confirmation and three 1.5 s retries implemented; 2 s
stopped waits retained. 29 tests PASS and full Debug/Release builds recorded
in engineering/P0-008-VERIFICATION.json. Bench and Git traceability pending;
not Done. Flash linker mismatch is OPEN (R-017); Release HEX fits first 64K,
Debug image exceeds 64K. No hardware acceptance or automatic flashing.

### Owner-reported motor fault ? 2026-12-15

P0-009: audit low-duty no-motion, reverse failure and PB13 ML report.
Corrected ARR+1 duty arithmetic; do not treat this small correction as a fix
for the reported no-motion symptom. Actual IN2 wiring, installed firmware,
stationary encoder edges and minimum starting duty require bench evidence.
Status BLOCKED; see engineering/P0-009-PWM-AUDIT.md. No board flashed.
