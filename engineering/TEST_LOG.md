# Verification Evidence Log

| Date | Task ID | Test | Expected | Actual | Instrument/Method | Result | Evidence |
|---|---|---|---|---|---|---|---|
| 2026-10-13 | T-ENC-01 | Encoder TIM3 RPM readout | RPM > 0, delta pulse ~ 495 @ 150 RPM | Counter active, RPM verified on LCD | LCD + TIM3 CNT live inspect | PASS | Counter active, loose wire on PA6/PA7 resolved |
| 2026-10-21 | T-INA-01 | INA219 Config & Calib Register Readback | Config=0x3FFF (16383), Calib=0x1000 (4096) | Config=16383, Calib=4096 | STM32 Debugger live inspect | PASS | Registers verified against datasheet formula (Current_LSB=100µA, Rshunt=0.1Ω) |
| 2026-10-21 | T-MSR-01 | Steady-state no-load measurement (100% PWM, 12V supply) | V≈12V, I=50-150mA, RPM≈130-160, P=V*I | V=12.1V, I=68mA, R=146 RPM, P=832mW | LCD 16x2 + INA219 + TIM3 Encoder | PASS | P=832mW consistent with V*I (12.1V*0.068A=0.823W); line drop = 0.1V vs 12.2V adapter |

## Dashboard mô phỏng — UI-001, 2026-11-08

- T-WEB-01/02: `node --test tests/core.test.ts` tại `dashboard/`: 15 kiểm thử đạt, 0 thất bại. Bao gồm ưu tiên dừng khẩn, khóa khởi động, ACK mô phỏng, ngắt kết nối, đổi chiều, PWM và lỗi cảm biến.
- T-WEB-03: Babel parser kiểm tra 24 tệp TypeScript/TSX: không lỗi cú pháp.
- T-WEB-04: Công cụ TypeScript có sẵn chuyển đổi 22 tệp nguồn: không chẩn đoán cú pháp. Chưa phải kiểm tra kiểu đầy đủ.
- Build, Playwright, responsive và sáng/tối: chưa xác nhận do cài npm bị chặn mạng, chi tiết trong `dashboard/docs/VERIFICATION.md`.
- Không dùng các kết quả này làm bằng chứng nghiệm thu phần cứng.

## ORG-001 — 2026-11-15

- Scope: explicit owner-requested relocation into current/archived/obsolete;
  separate raw inputs from in-progress derivatives. No firmware behavior,
  measurement content, learned model or ML threshold changes.
- Integrity: 14,064 original files present at mapped locations; 902 hashes
  checked outside node_modules; 74 Python files parsed; 19 representative
  versioned data references resolved; no unexpected changes.
- V1 archived check_data.py: read 15,600 rows, no missing values, original labels retained.
- V2: initial direct run 11/13 because sandbox blocks Windows pipe creation
  in joblib ThreadPool (WinError 5); 13/13 with runtime sequential backend.
  Original test models/hyperparameters unchanged; test-only fits stay in memory.
- V2 evaluation: test confusion matrix [[4670,15],[0,3015]], same as saved report.
- V4 self-test: first run 10/11 (latency 10.205 ms vs <10 ms criterion),
  subsequent run 11/11 (7.175 ms average); no criterion or model changes.
- Dashboard after move: core 15/15 and TypeScript PASS. Vite build remains
  blocked by spawn EPERM; no browser or publication evidence claimed.
- Git: no repository at root, so no commit; ORG-001 VERIFIED_PENDING_GIT.
- Full results: `engineering/ORG-001-VERIFICATION.md`,
  `engineering/ORG-001-test-results.json`, `engineering/ORG-001-integrity.json`.

## DATA-001 — Normal-first V5, 2026-11-17

- Explicit owner request: derive Normal-heavy data from original files/templates
  and self-test improvements. Isolated PC experiment, no hardware acceptance.
- Sources: three Normal serial logs + three original reference XLSX. CSV/XLSX
  share the seven original columns; 20,722 train (100% Normal), 6,786 validation
  (98.08% Normal), 6,771 test (98.30% Normal). No generated measurements/labels.
- Build first failed its style comparison: openpyxl StyleProxy equality across
  workbooks returned false. Copied fonts/fills/borders and raw style arrays
  confirmed exported headers were already identical. Corrected verifier equality;
  subsequent build PASS. No source or workbook presentation was adjusted to pass.
- Preliminary calibration used linear quantiles; changed to lower order statistic
  so strict score<threshold respects the finite-sample validation FPR budget <=1%.
  Data selection and measurements unchanged; all final policies rerun and retained.
- Final builder: PASS, CSV/XLSX value roundtrip and original header style PASS;
  row provenance/disjointness/Normal embargo PASS; ten protected raw/V4 files
  unchanged by SHA-256. CSV hashes stable across successful builds.
- `python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_normal_first_v5.py`:
  10/10 PASS, final run 9.96 s; one external pytz deprecation warning.
- Same new test: saved V4 at -0.0613 FP=2126/FN=0; candidate V5 at validation
  threshold -0.013441079876872708 FP=121/FN=0, precision=48.73%, recall=100%,
  FPR=1.8179%. Only 2 positive episodes; no independent-session claim.
- Unchanged legacy V4 test: saved V4 FP=15/FN=0; candidate FP=1/FN=0.
- Candidate with inherited -0.0613 has FN=106/115 on new test. This regression
  and infeasible low-FPR V4 calibration remain in evaluation.json; not hidden.
- 120 of the candidate's 121 new-test false positives are in medium-load Normal;
  this remains an open coverage/label/shift investigation, not proof of new faults.
- Full evidence: `engineering/DATA-001-VERIFICATION.md` and experiment artifacts.
- Git root remains absent: VERIFIED_PENDING_GIT; prepared commit message
  `DATA-001: derive Normal-first dataset and compare isolated V5 baseline`.

## Ghi chú dữ liệu tương lai — 2026-11-17

- Owner requests recording future improvements and confirms misalignment has
  not been performed. Canonical note: `engineering/DATA-FUTURE-IMPROVEMENTS.md`.
- DATA-002 (additional measurements/successor dataset) and DATA-003
  (misalignment feasibility/data) are DEFERRED, outside current Sprint.
- Retain V5 for retrospective reporting with limitations; dataset replacement
  is future work unless actual report acceptance requires it. P0 remains open.
- Documentation-only update: existing CSV/XLSX/model bundle protected by hash;
  YAML, links, Python syntax and absence of misalignment rows checked separately.
  No new training, data collection, firmware build, bench or ML test result claimed.
- Verification: `engineering/DATA-FUTURE-protected-inputs.json`.

## Rules

- Record numbers, units, test conditions and instrument/method.
- For timing: record nominal and measured values.
- For motor tests: record supply voltage, duty, load condition and duration.
- For sensor validation: record reference instrument and comparison error.
- Never overwrite a failed result; add a new row with the corrective run.
