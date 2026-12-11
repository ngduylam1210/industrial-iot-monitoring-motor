# Architecture Decision Records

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
