# P0-009 ? PWM, reverse and PB13 audit, 2026-12-15

Status: **BLOCKED ? hardware diagnosis/owner clarification pending; not Done.**

Owner observes no visible motion at 25% (0 RPM), 50% (11 RPM), no reverse;
forward works at 75/100%. The last phrase mentions PB13 ML ON without a
specific failure description. These are owner observations, not independently
measured bench results. No COM port opened and no board flashed in this task.

## Audit and acceptance

Read AGENTS.md, task-execution skill, project_state.yaml, backlog.yaml,
roadmap/SPRINT.md, hardware debug guide, decisions, risks, measurement analysis,
TEST_LOG, WEB-001 verification, relevant project READMEs and the existing
web/USB command path. Acceptance is recorded in backlog P0-009. Existing
uncommitted work retained. Report/ML historical Markdown is not evidence for
current wiring.

CONFIRMED FROM SOURCE:
- RCC HSE PLL x9, APB1 /2, TIM2 timer clock declared 72 MHz in .ioc;
  PSC=0, ARR=3599 -> configured 20 kHz. Physical clock/waveform still unmeasured.
- IN1 PA0 TIM2_CH1; IN2 macro PB0 GPIO. PA1 is TIM2_CH2 AF push-pull,
  configured but not started. Historical PA1 DIR prose conflicts with source.
- Existing reverse code already complements PA0 PWM with IN2 HIGH.
  Do not claim reverse was repaired merely by retaining this logic.
- Reverse commands need HALT, 2 seconds stopped and |RPM| < 1; an encoder
  noise reading can deny the command. Selecting reverse does not RUN.
- Warning limits output to 50%; check fault/retry/out readback during diagnosis.
- PB13 active LOW, internal pull-up, 40 ms debounce, ML defaults OFF.
  It toggles inference enable; the PC agent must be running. It does not RUN.
- RPM uses measured elapsed milliseconds and 1980 CPR. That configured CPR
  is retained; current physical counts/revolution and stationary edges must
  be measured before drawing conclusions about 11 RPM with a stationary shaft.

## Small correction implemented

Percent conversion now uses 3600 ticks per period (ARR+1), including output
readback and warning/retry paths. Motor_Control accepts 0..3600, clamps larger
values, and preserves zero coast. This removes a one-tick scaling error;
it is **not an established cause or cure of no-motion at 25/50%**.

| Requested duty | Forward PA0 CCR, PB0 LOW | Reverse PA0 CCR, PB0 HIGH |
|---|---:|---:|
| 25% | 900 | 2700 |
| 50% | 1800 | 1800 |
| 75% | 2700 | 900 |
| 100% | 3600 (constant HIGH) | 0 (constant LOW) |

At 0% both inputs LOW. The reverse waveform alternates drive and brake;
forward alternates drive and coast. Equal duty need not give equal shaft RPM.
Source: [TI DRV8871 datasheet, Table 1 and PWM control](https://www.ti.com/lit/ds/symlink/drv8871.pdf).
No duty floor, kick duration, current limit, timer frequency, pins, encoder
filter/CPR or RPM clipping introduced without supporting measurements.

## Software evidence

- `python -B current/tools/build_firmware.py`: PASS, 35 sources; text 42416 B,
  data 848 B, bss 8560 B; Flash text+data 43264 B. Existing linker RWX warning
  remains, as does separate R-017 Flash capacity/linker mismatch risk.
- Production ARM remote/protection suites: 2 modules SKIPPED because optional
  Unicorn is unavailable. Extended preset/overrange cases prepared, not PASS.
- Release artifact: `current/dashboard/.verification/web-control/release/motor.hex`.
  Generated files ignored by Git; build success is not hardware acceptance.

## Required bench evidence / blockers

1. Identify the actual firmware image and actual IN2 connection PB0/PA1.
   Do not drive/remap both pins speculatively. If PA1 is physically connected,
   agree the pin mapping correction and update .ioc/MSP together.
2. With controlled unloaded setup, record supply at driver, INA219 current,
   selected/output duty, fault/retry, ACK, and scope traces on IN1/IN2 for each
   preset. Stop promptly if commanded motion fails; do not repeatedly hold
   the stalled motor or bypass current protection.
3. HALT, observe stopped shaft and RPM, wait >=2 s, select CCW and confirm ACK
   and readback dir=0, then explicitly RUN. Verify PB0 rises at actual IN2.
4. With shaft stationary, log raw TIM3 counter/delta and inspect encoder A/B.
   Nonzero edges need signal/wiring diagnosis; do not hide them with RPM=0.
5. Measure minimum starting and sustainable duty in both directions. Choose
   changed presets or a startup policy only from those results and owner limits.
6. Clarify PB13 symptom; verify one press ON, next press OFF on LCD/@STATE/PC.
   No default-ON behavior has been authorized by the incomplete report.

Prepared commit message: `P0-009: correct PWM cycle scaling and record motor fault blockers`.
No commit created; repository has extensive pre-existing uncommitted changes.
