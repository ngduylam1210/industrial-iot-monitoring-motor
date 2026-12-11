# Roadmap — Embedded Scrum

## Product Goal

Build a stable measurement-and-protection V1 on STM32F103C8T6 for a DC geared motor, with trustworthy RPM + voltage + current + power data suitable for later PC-side anomaly detection.

## Milestones

| Milestone | Outcome | Entry/Exit condition | Status |
|---|---|---|---|
| M0 Baseline audit | Toàn bộ ánh xạ chân, timer, ngoại vi STM32 được xác thực | Full peripheral/pin/timer/UART audit completed | **COMPLETED** |
| M1 Safe actuator | Điều khiển động cơ DRV8871 an toàn, PWM 20 kHz | 20 kHz verified, stop/start safe | **IN PROGRESS** |
| M2 Trustworthy measurement | Đo lường RPM, Áp, Dòng, Công suất INA219 tin cậy | calibration + reference measurements pass | **IN PROGRESS** |
| M3 Protection | Tự động bảo vệ 2 cấp (Warning 50% PWM, Critical ngắt) | warning/critical/fault tested | **IN PROGRESS** |
| M4 Data pipeline | Đường truyền UART 10 Hz định dạng CSV timestamp,rpm,I,V,P,pwm | timestamp/sequence/missing-data checks pass | **NEXT (KẾ TIẾP)** |
| M5 RTOS | Tối ưu hóa FreeRTOS đa nhiệm không giảm độ chính xác | timing and functional regression pass | LATER |
| M6 ML baseline | Pipeline thu thập dữ liệu & Model Isolation Forest trên PC | dataset + evaluation completed | LATER |

## Rule

A milestone is not complete because code exists. It is complete when its exit evidence is recorded in `engineering/TEST_LOG.md`.
