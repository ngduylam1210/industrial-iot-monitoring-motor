# P0-011 — Forward-only, PWM 0/75/100, physical ML button

2026-12-15. Status: **VERIFIED_SOFTWARE_PENDING_BENCH_AND_GIT**, not Done.

Owner requests removal of reverse, web ML controls and selectable PWM levels
other than 0%, 75%, 100%. Reviewed contract/state/backlog/sprint, P0-010 evidence,
actual motor GPIO/timer/control, USB, API and web paths before changes.
Acceptance is recorded in backlog P0-011; decision ADR-023 supersedes the
corresponding earlier control behavior. No pin/timer/encoder/calibration edits.

## Result

- Active web shows exactly three PWM buttons, 0/75/100, with RUN and HALT.
  Direction selection and web ML mode component are removed. The three-button
  grid fills the available width. ML readback and PC counter reset remain;
  ML mode is controlled by PB13 on the board.
- API accepts only integer 0/75/100 PWM values, RUN and HALT. All direction
  and ML requests are rejected before USB, including for Admin. Active Admin
  permission labels for the retired features are removed; legacy permission
  names remain parseable to avoid migrating account data and grant no route.
- New firmware returns negative ACK for retired CW/CCW/ML requests and rejected
  PWM levels. It advertises mlctl=0. The agent always reports web ML control
  unsupported, including when reading older firmware with mlctl=1.
- Motor_Control coasts for an unexpected reverse direction; it cannot issue
  reverse drive. RUN requires forward mode. Agent RUN/nonzero PWM also requires
  forward readback, avoiding activation of an older board left in reverse mode.
- PWM 0 stops. Choosing 75/100 while stopped does not start the motor. HALT,
  USB watchdog, PB12 reset and physical sensor/current/voltage/stall protection
  are retained. Internal warning reduction to 50% remains a protection action,
  not a selectable level; it was not removed by the owner request.
- Existing P0-010 model/threshold, uncalibrated-75% state and logging remain.
  Removing controls does not calibrate ML at 75% or resolve the existing bench
  measurement/wiring blockers. No false Normal or automatic fault clear added.

## Verification evidence

| Check | Result |
|---|---|
| Agent, web command, account suites | **143 PASS** |
| ARM protection/remote suites | **2 modules SKIPPED**, Unicorn absent |
| Chrome monitor/auth suites | **23 PASS**, mocked HTTP, no COM opened |
| Web production build | **PASS**, TypeScript + Vite, 1980 modules |
| Release firmware | **PASS**, 35 sources |
| Release size | text 42440 B, data 848 B, bss 8560 B; Flash text+data 43288 B |

Python coverage exhaustively rejects the 98 other integer PWM values in 0..100,
rejects retired directions/ML, validates ACK for each allowed level, retains
fault and permission interlocks, and blocks old reverse readback. Prepared ARM
cases check rejection and coast behavior but are not counted as passing.
Chrome covers the exact three controls and absence of retired buttons even if
old firmware advertises ML control, PB13 mode display, uncalibrated 75%, login,
STOP priority, CSV and mobile layouts down to 320 px. Browser execution used
approved outside-sandbox Chrome because the sandbox blocks process spawning.

The first Python run overlapped Vite replacing dist and one static-asset test
returned 404 (140 PASS, one failure). Rerunning after the build completed passed
all 143 cases, including the two subsequently added reverse-readback checks.
No production change was made to mask that test/build race.

Existing linker RWX warning and R-017 capacity/linker discrepancy remain. The
generated Release HEX is at
`current/dashboard/.verification/web-control/release/motor.hex` (ignored artifact).
Existing uncommitted work retained; no Git commit created. Prepared message:
`P0-011: restrict motor to forward PWM 0/75/100 and remove web ML controls`.

## Remaining verification

No physical board flashed, production agent restarted, live account changed or
real motor command sent. Use the updated Release image and restart motor_agent
to apply both layers. Confirm on the bench: 0/HALT coast, 75/100 forward duty,
retired direct USB commands fail without changing outputs/ML, PB13 still toggles,
and physical protections/watchdog/reset work. Capture actual PA0/IN2 waveforms,
shaft motion and encoder readings; compiling alone does not close P0-009 or
prove the wiring. Hardware/owner acceptance and Git traceability remain pending.
