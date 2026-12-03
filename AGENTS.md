# AI AGENT OPERATING CONTRACT

## Project identity

Title: Thiết kế mạch đo giám sát thiết bị và phát hiện bất thường ứng dụng Machine Learning
English: Industrial Equipment Monitoring and Machine Learning-Based Anomaly Detection System

## Current V1 scope

STM32F103C8T6 + DRV8871 + GA25-370 motor with AB encoder + INA219 + LCD I2C + 12 V power system.

Current phase: stabilize the STM32 hardware path first. Do NOT add ESP32, MQTT, backend, ML-on-MCU, FPGA, or a new sensor to the current firmware phase.

Target V1 constraints:
- Measurement sample period: 100 ms / 10 Hz.
- PWM target: 20 kHz, but verify timer clock and actual peripheral configuration before editing.
- Encoder PPR, gear ratio, counting mode, and pulses-per-revolution remain VERIFY REQUIRED until confirmed from project configuration/datasheet/measurement.
- INA219 calibration must be derived from Rshunt and Current_LSB; never invent a calibration constant.
- Sensor failure is a fault state, not a zero measurement.

## Mandatory agent behavior

1. Read this file, `project_state.yaml`, `backlog.yaml`, active `roadmap/SPRINT.md`, and relevant engineering records before changing code.
2. Audit before modifying architecture, pins, timers, I2C, encoder configuration, or motor control.
3. Never replace hardware components or add a new peripheral without an explicit backlog item and decision record.
4. Never change a number merely to make a plot/RPM/result look correct.
5. Distinguish CONFIRMED, VERIFY_REQUIRED, and PROPOSED values.
6. For every implementation task, identify acceptance criteria and verification evidence before marking Done.
7. Hardware-related work is not Done when code compiles only; it needs the appropriate bench/integration evidence.
8. Keep functions single-purpose. Prefer small, testable changes over rewrites.
9. Update task state and evidence after each completed unit of work.
10. If blocked by missing hardware/specification, record BLOCKED rather than inventing a value.

## Priority rule

P0 = hardware/safety/measurement correctness.
P1 = core function/integration.
P2 = performance/architecture improvement.
P3 = cleanup/documentation/cosmetic.

Never start P2/P3 work while an actionable P0 is open.

## Definition of Done

A task is Done only if:
- acceptance criteria are satisfied;
- build/test evidence is recorded;
- affected documentation/state files are updated;
- no known P0 issue is hidden;
- the change can be identified in Git history.

## Human authority

The human owner decides project scope, hardware changes, safety limits, and final acceptance. The agent may analyze, implement within scope, test, and recommend.
