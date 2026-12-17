# P0-010 — Web ML button and reduced-PWM false alarm

> Owner scope update P0-011: web ML and direction controls are now removed.
> ML is PB13-only; selected PWM is 0/75/100. Abstention/logging below remain.
> The web ML implementation/evidence below is historical, not the active API.

2026-12-15. **Software verified; hardware/owner acceptance and Git pending.**

Owner clarified that the requested ML ON button belongs on the web, not PB13.
Reported PWM 75% samples: 12152 mV, 53 mA, 646–648 mW, 92 RPM, classified
ANOMALY. Existing low-duty no-motion/reverse hardware blockers remain P0-009.

Read operating contract, task-execution skill, state/backlog/sprint, engineering
decisions/risks and relevant web/USB/ML records before changing the path.
Acceptance is in backlog P0-010. See ADR-022 for the policy and its limits.

## Diagnosis from registered artifacts

V5 Augmented reproduces score **-0.03956180373638274** for both supplied feature
vectors, below threshold **-0.013960601199091038**. Training has 23134 Normal
rows, minimum current **62 mA**, power **754 mW**, and maximum voltage **12124 mV**;
the owner sample is outside those marginal ranges. No Normal rows have current
<=60 mA with RPM 80..105. Training features contain no PWM context. This confirms
a model/input coverage mismatch, not independent evidence of a physical fault
or proof the sample is safe. Three rows cannot establish per-PWM calibration.

[Analysis JSON](P0-010-ANALYSIS.json) records inputs, scores, extrema and actual
model/scaler/training hashes. All match the existing registry. Model artifacts,
datasets, threshold, RPM scaling and physical protection limits are unchanged.

## Implemented behavior

- Authenticated web ML ON/OFF sets the MCU mode explicitly via `M<id> ML 1/0`,
  requires dedicated `ml` permission, matching ACK and fresh `mlctl=1` capability.
  UI mode is based on STM32 STATE, not optimistic browser state. Old firmware
  disables the button; no success is inferred from an existing `ml=1` alone.
- PB13 toggles the same variable. Defaults remain OFF. ML commands neither
  start the motor nor clear `ai_alarm_flag`, retries or latched faults.
- STATE is sent promptly when PWM/output/direction/retry changes, not only on
  the existing heartbeat, allowing the agent to identify changed context.
- Retain existing scoring at legacy commanded/output 100% forward while the
  motor runs and STATE is fresh. **This is not proof that 100% is calibrated.**
  Reduced PWM, reverse, missing context and stale STATE explicitly abstain as
  `ML_UNCALIBRATED`. Stopped motor is `ML_IDLE`. Neither state is Normal/Anomaly.
- After setpoint changes, clear PC continuity and wait a proposed 2 seconds
  before resuming eligible scoring (`ML_SETTLING`). Identical heartbeats do not
  prolong this interval. Retry/stop transitions alone do not trigger settling,
  preserving valid Normal/N recovery inside the existing 1.5-second retry.
- No automatic A or N during abstention, settling, OFF, invalid data or errors.
  Previously sent A is preserved; web ML OFF is not a reset. Physical STM32
  sensor/current/voltage/stall protection remains active. **ML fault detection
  is unavailable at unsupported setpoints**, so this is an explicit usage
  restriction, not completed ML support at PWM 75%.
- PC CSV adds PWM, actual output duty, direction and reason beside raw samples;
  device CSV stays five fields. API/auth/dashboard usage documents updated.

## Verification

- Python agent, web commands and auth suites: **43 PASS**; **2 ARM modules
  SKIPPED**, test-only Unicorn unavailable. Tests cover reported-data replay,
  abstention/no A or false N, return settling, retry recovery, fresh capability,
  explicit Boolean command validation, matching ACK and permission denial.
- Web production build: **PASS**, TypeScript and Vite, 1981 modules.
- Chrome monitor/auth suites: **24 PASS** including three new ML scenarios,
  desktop/mobile 320–1440px, ACK vs STATE, denied permissions, stale/old firmware,
  disconnect, data display and existing STOP priority. Mock HTTP only, no real COM.
  Sandbox spawn EPERM required approved execution outside the sandbox.
- Release firmware build: **PASS**, 35 sources; text 42568 B, data 848 B,
  bss 8568 B, Flash text+data **43416 B**. Existing linker RWX warning and
  separate R-017 linker/capacity risk remain. ARM behavioral modules skipped
  are not counted as passing firmware tests.
- Generated Release HEX:
  `current/dashboard/.verification/web-control/release/motor.hex`.

No board flashed, production agent restarted, live account permissions changed,
or real motor commands sent. Existing uncommitted work retained. Commit not
created; proposed message: `P0-010: add acknowledged web ML mode and abstain at uncalibrated PWM`.

## Deployment and acceptance still required

1. Use the Release HEX above after normal board checks; restart the PC agent
   with the updated code and built web assets. An old agent process does not
   load edits automatically. Admin has `ml`; grant it explicitly to operators.
2. Confirm ON/OFF via web ACK and STATE/LCD, and alternate with PB13. Test
   disconnect/timeout and verify mode changes do not RUN or clear faults.
3. At PWM 75%, confirm raw measurements still log, display is uncalibrated and
   no new AI A/N is issued. Existing faults require normal local recovery/PB12.
4. At 100% forward, verify settling, original anomaly confirmation and retry
   Normal/N recovery; verify all physical cutoffs remain independent.
5. To enable actual ML classification at 75%, collect independently confirmed
   Normal and fault runs across PWM, load and direction, record those conditions,
   then train/validate with held-out runs and compare false positives/recall.
   Do not auto-label operator samples as Normal or tune on these three rows.

Not Done until appropriate bench evidence, owner acceptance and Git traceability.
