# Active Sprint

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
