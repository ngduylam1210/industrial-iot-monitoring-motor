# P0-012 — Original ML results and red anomaly data

2026-12-15. Software verified; live inference/bench and Git traceability pending.

Owner explicitly removes UNCALIBRATED/SETTLING and requests original results
with anomaly data shown in red. Reviewed operating contract, task-execution
protocol, state/backlog/sprint and recent inference/protection/control records.
ADR-024 supersedes ADR-022's PWM abstention and settling policies. Acceptance
criteria are recorded in backlog P0-012.

## Changes

- Restored original model scoring for valid samples when ML is ON and USB
  is connected, independent of selected/output PWM metadata. Removed PWM
  eligibility checks, settling timer and PWM-change continuity resets.
- New samples use the original NORMAL/ANOMALY/ML_OFF results. No special
  uncalibrated/settling/idle inference labels are generated. Existing invalid
  sensor frames, model errors, sample gaps, OFF and disconnect handling remain.
- Original model/scaler/threshold and two-second continuous anomaly confirmation
  are retained, including A/N behavior. Removing the settling timer does not
  remove the original confirmation interval or clear any latched MCU fault.
- ANOMALY data rows (all table cells) and the current anomaly conclusion use
  the existing red danger color for each theme. Labels remain visible; NORMAL
  and ML_OFF retain their usual colors. No measurement or historical log edited.
- Forward-only PWM 0/75/100 and PB13-only ML mode remain. PC CSV retains PWM
  context and the old empty ml_reason column for compatibility. No firmware
  file, hardware configuration, model artifact or training dataset changed.

## Verification

- Agent/web/auth suites: **143 PASS**. Checks include immediate 75% scoring,
  no settling on PWM changes, original two-second anomaly confirmation, legacy
  state without PWM metadata, retry Normal/N recovery and retired-control denial.
- Registered-model replay of 12152mV/53mA/648mW/92RPM at PWM 75% now produces
  the original ANOMALY score again, without substitution or threshold tuning.
- Chrome monitoring suite: **17 PASS**, including exact red computed colors on
  all anomaly cells and current conclusion in both dark and light themes,
  default NORMAL/ML_OFF colors, absence of removed labels, original controls,
  fault/offline behavior and mobile layouts. HTTP fixtures only; no real COM.
- TypeScript/Vite production build: **PASS**, 1980 modules. Tests against built
  static assets ran after Vite finished replacing dist.
- No firmware build required because no firmware changed in this task. Earlier
  unexecuted ARM suites and physical verification are not claimed as PASS here.

## Limits and rollout

The known per-PWM model-coverage issue is not repaired by restoring original
scoring. The previously reported 75% sample again scores ANOMALY and can trigger
the existing AI protection request after the original confirmation interval.
No accuracy improvement, calibrated 75% support or physical acceptance claimed.

The running production agent was not restarted; no live motor command sent.
Restart the updated PC agent and reload the built web app to apply this change;
no additional firmware flash is needed for P0-012. Old CSV records are retained.
Verify results/color and original protection behavior against live data before
hardware acceptance. Git commit not created; prepared message:
`P0-012: restore original ML scoring and render anomaly data in red`.
