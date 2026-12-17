# Verification Evidence Log

DOC-001, 2026-12-15: biên soạn ba DOCX IoT 7/37/7 trang, bản chính đúng năm chương;
Word chạy ẩn cập nhật mục lục và kết xuất PDF. Hai bìa trùng pixel với nguồn; SHA-256
báo cáo gốc không đổi. Kiểm tra gói, caption, nguồn dẫn, bounds và field PASS; không
đổi firmware/mạng, mở USB hoặc chạy motor. Chưa commit; xem DOC-001-VERIFICATION.md.

WEB-004: dark solid không gradient/blur/glow, nút nổi toàn bộ và Account
Menu responsive. TypeScript/Vite PASS, 34 kiểm thử Python PASS, toàn bộ
29 kiểm thử Chrome PASS; sau bỏ bóng hover cũ, kiểm tra lại 5 menu/hover
PASS. Giữ API/ACK/USB giả, policy mật khẩu tạm một lần và quyền tự đổi về
sau. Không mở COM/đổi firmware. Chi tiết WEB-004-VERIFICATION.md.

WEB-001/003 tài liệu vận hành theo yêu cầu chủ dự án: bổ sung
`HUONG_DAN_WEB_VA_DU_LIEU.md`, liên kết từ README và các hướng dẫn Internet/
Auth. Đối chiếu đường dẫn, schema CSV, giới hạn bộ đệm và chính sách quyền
với mã nguồn hiện hành. Các lệnh sao lưu/khôi phục chỉ là ví dụ cho chủ dự
án thực hiện; không dừng web, không copy/xóa dữ liệu hoặc đổi firmware.
Kiểm tra 4 liên kết nội bộ trong bộ hướng dẫn: PASS, không có liên kết
hỏng; state/backlog phân tích bằng PyYAML và diff-check: PASS.

WEB-001 Internet, 2026-12-14: HTTPS Quick Tunnel thực đã khởi động; GET `/`
200, auth/session và motor/live chưa đăng nhập 401. Chrome tải Login qua
URL Internet PASS. Cloudflared 2026.12.0 kết nối sin24 HTTP/2; 5 kiểm thử
gate Admin PASS, harness launcher và dừng PID PASS. Agent hiện chạy nền,
không có STM32 CDC, không gửi lệnh chạy motor. Chi tiết WEB-001-VERIFICATION.md.

WEB-003 quyền tự đổi mật khẩu: mặc định chỉ Admin; user cần Admin cấp
`change_password`, chặn cả API và UI. Build PASS, 29 kiểm thử Python PASS,
5 kiểm thử auth Chrome PASS. Kiểm tra cấp/thu hồi quyền, cờ tạm DB cũ,
HTTP trực tiếp và đóng form khi thu hồi. Không mở COM hoặc đổi firmware.

WEB-002 rút gọn theo yêu cầu chủ dự án: bỏ banner giới thiệu, thanh chọn
nguồn, mô phỏng và Dashboard trước; giữ trạng thái kết nối gọn. Build PASS;
22/22 kiểm thử Chrome hiện hành PASS, 29,9 giây. Bỏ kịch bản demo/chuyển
nguồn tương ứng tính năng đã gỡ khỏi web. Không đổi firmware hoặc mở COM.

WEB-003 sửa launcher PowerShell: người dùng gặp lỗi mã hóa sau build. Đã
thêm BOM cho `start_web.ps1` và thực thi harness trên Windows PowerShell
5.1.26100.10248: PASS thông báo tiếng Việt, luồng build/agent giả, tham số
và khôi phục cwd. Không mở COM. Xem WEB-003-VERIFICATION.md.

WEB-003, 2026-12-14: 28 kiểm thử Python agent/web/auth PASS; 34 kiểm thử
Chrome PASS; 15 kiểm thử lõi mô phỏng PASS; TypeScript/Vite build PASS.
Sau sửa race phản hồi phiên cũ, 4 kịch bản auth Chrome PASS. PowerShell
phân tích script khởi động PASS. Không mở COM hoặc nạp firmware trong phiên.
Xem [WEB-003-VERIFICATION.md](WEB-003-VERIFICATION.md).

WEB-002 bổ sung nút 3D/mobile, 2026-12-14: build cuối PASS; toàn bộ 30
kiểm thử Chrome PASS (48,0 giây), 15 kiểm thử lõi PASS. Kiểm tra nhấn giữ,
readback ON/OFF, vùng chạm ≥ 44 px và nav đáy không che footer ở cảm ứng
320×740, 390×844, 844×390. Lần đầu phát hiện CSS 41 px, đã sửa và kiểm tra
lại đạt. Bằng chứng chi tiết: [WEB-002-VERIFICATION.md](WEB-002-VERIFICATION.md).
Chưa nạp bo/mở COM hay kiểm tra Safari trên điện thoại thật.

WEB-002, 2026-12-14: build production/TypeScript PASS; 23 kiểm thử Python
agent/web PASS, 15 kiểm thử lõi dashboard PASS; toàn bộ 25 kiểm thử Chrome
PASS. Sau tinh chỉnh CSS, 13 kiểm thử màn hình mới/chuyển nguồn PASS.
Đã xem ảnh desktop 1440 và điện thoại 390 px. API trong kiểm thử trình duyệt
là giả lập; không mở COM, không nạp firmware, không nghiệm thu bo thật.
Chi tiết và các bước bàn thử: [WEB-002-VERIFICATION.md](WEB-002-VERIFICATION.md).

WEB-002 kiểm tra cuối: 11 kiểm thử `monitor.spec.ts` PASS sau hoàn thiện
CSV/nhật ký (gồm tải tệp, số RPM âm, một BOM); build production cuối PASS.
PyYAML phân tích state/backlog PASS; diff-check phạm vi thay đổi PASS.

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

## DATA-001 — Chạy lại V5 và đối chiếu V4, 2026-12-10

Theo yêu cầu của chủ dự án, huấn luyện lại V5 trên PC rồi so với V4 đã lưu
trên cùng test Normal-first và test V4 cũ. Đánh giá F1, precision, recall, FPR,
average precision, ROC-AUC, khả năng phát hiện sự kiện và báo nhầm theo mức
tải. V4 dùng ngưỡng `-0.0613`. V5 chọn ngưỡng trên validation, đạt
`-0.013441079876872708`, FPR validation 0,9916% và recall 100% với từng loại
overload/stall.

| Tập test | Model | F1 Anomaly | Precision | Recall | FPR | FP | FN | Sự kiện |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Normal-first, 6.771 mẫu | V4 | 9,76% | 5,13% | 100% | 31,94% | 2.126 | 0 | 2/2 |
| Normal-first, 6.771 mẫu | V5 | 65,53% | 48,73% | 100% | 1,82% | 121 | 0 | 2/2 |
| V4 cũ, 7.700 mẫu | V4 | 99,75% | 99,50% | 100% | 0,3202% | 15 | 0 | 2/2 |
| V4 cũ, 7.700 mẫu | V5 | 99,98% | 99,97% | 100% | 0,0213% | 1 | 0 | 2/2 |

**Giữ V4 cho realtime.** Dù V5 cải thiện các chỉ số tổng hợp, trên 1.657 mẫu
Normal tải vừa của test Normal-first, số báo nhầm tăng từ 29 (1,75%) lên
120 (7,24%). Quyết định dùng cả FPR theo tải vì đây là một chế độ vận hành
thực tế của motor. Trong test V4 cũ, hai bản đều có 0 báo nhầm trên 1.500 mẫu
tải vừa. V5 tiếp tục là bản thử nghiệm PC. Hai phép thử dùng dữ liệu hồi cứu.
Các đoạn V5 cùng phiên nguồn và chưa có đánh giá realtime/phiên đo độc lập mới.

- Builder chạy thành công với `--output current/STM32_Project/data/in-progress/normal_first_v5_trial_20261210`. Train/validation/test có 20.722/6.786/6.771 mẫu. Kiểm tra CSV/XLSX, truy vết và phân tách tập đạt.
- Pytest DATA-001 chạy với bộ tệp đầu ra của lượt thử: **10 passed, 1 warning (pytz), 32,77 s**.
- Nạp lại hai cặp model/scaler và tính lại các chỉ số ở ngưỡng sử dụng. Cả 12 dòng trong bảng so sánh trùng kết quả đã lưu. SHA-256 ba CSV chia tập khớp bộ V5 gốc. SHA-256 của 50 file được bảo vệ, gồm dữ liệu gốc, V4, registry, script realtime và bộ V5 gốc, khớp trước/sau.
- [Bảng kết quả](../current/STM32_Project/data/in-progress/normal_first_v5_trial_20261210/comparison_metrics.csv) · [Chi tiết theo tải và sự kiện](../current/STM32_Project/data/in-progress/normal_first_v5_trial_20261210/evaluation.json) · [Kiểm tra dữ liệu](../current/STM32_Project/data/in-progress/normal_first_v5_trial_20261210/verification.json).
- Git traceability vẫn chờ vì thư mục gốc chưa là Git repository. Commit message chuẩn bị: `DATA-001: rerun V5 benchmark and retain V4 for realtime`.

## DATA-004 — Chuyển mặc định PC sang V5 Augmented, 2026-12-10

- Chạy `train_active.py` trên 23.134 mẫu Normal. SHA-256 model/scaler khớp
  cặp đã đăng ký. Ngưỡng tái lập `-0.013960601199091038`. Trên tập test sạch,
  AI thuần có F1 92,37%, FP=19, FN=0.
- Self-test realtime V5 Augmented 11/11, trung bình 6,487 ms/mẫu. Self-test
  `--model v4` 11/11, trung bình 6,265 ms/mẫu.
- Serial mô phỏng kiểm tra cả hai cấu hình, đúng chuỗi `START`, `N`, `A`,
  `N`. Bốn dòng đo và một dòng lỗi cảm biến vào đúng file log. Log ghi đúng
  phiên bản và ngưỡng. Khi tính cảnh báo kết hợp luật vật lý trên từng mẫu
  của test sạch, cả hai cấu hình có FP=1, FN=0. Kết quả này tính theo mẫu,
  trước điều kiện duy trì cảnh báo 2 giây.
- Xuất biểu đồ test cho V5 Augmented. SHA-256 của 90 file dữ liệu gốc, các bộ
  chia, model đã lưu và mã firmware đã kiểm khớp trước/sau. Bằng chứng ở
  [`verification.json`](../current/STM32_Project/reports/active_ml/verification.json).
  Thử nghiệm bench STM32, phiên đo độc lập và truy vết Git còn chờ.

## P1-004 — PB13 và dashboard USB CDC, 2026-12-10

- Firmware Cortex-M3 biên dịch và liên kết 35 nguồn bằng GNU Arm trong
  STM32CubeIDE. Kích thước ELF: text 55.160 B, data 472 B, bss 8.488 B.
  Linker báo segment RWX. Chưa nạp và thử trên bo thật.
- Pytest motor agent 6/6: khung trạng thái chia gói, PB13 ON/OFF, nạp
  model thật, `ERR` và khoảng trống, reset bộ đếm, reconnect qua cổng COM
  mô phỏng. HTTP loopback trả mẫu từ fixture telemetry và reset PC.
- Script `collect_data.py` nguyên bản chạy với COM mô phỏng, phát
  `START\n`/`STOP\n` và ghi CSV bảy cột. SHA-256 của 48 file lịch sử
  được bảo vệ và 5 artifact V5 Augmented khớp bản đã công bố.
- Dashboard TypeScript/Vite build đạt. 15/15 kiểm thử demo đạt khi chạy
  Node test runner trong cùng tiến trình. Playwright bị chặn khi tạo
  worker (`spawn EPERM`). Thử Chrome trực tiếp cũng bị Windows từ chối
  IPC (`Access is denied`). Kiểm thử trình duyệt và bench STM32 còn chờ.
- Git root chưa có, chưa ghi commit. Commit dự kiến
  `P1-004: toggle PC inference with PB13 and stream live telemetry`.

## Rules

- Record numbers, units, test conditions and instrument/method.
- For timing: record nominal and measured values.
- For motor tests: record supply voltage, duty, load condition and duration.
- For sensor validation: record reference instrument and comparison error.
- Never overwrite a failed result; add a new row with the corrective run.


## P0-007 — PC ML A/N protection bridge, 2026-12-11

- Owner approved connecting the confirmed dashboard ML alarm to firmware
  protection. Acceptance is recorded in backlog.yaml. Static audit covered
  motor_agent.py, realtime/realtime_inference.py, main.c Check_Protection,
  Motor_Stop, Send_Data and CDC A/N parsing; firmware was not edited.
- CONFIRMED_FROM_SOURCE: current stall conditions are RPM < 15 and current
  >= 1000 mA, or AI A; grace 1500 ms, confirmation 1200 ms, wait 2000 ms,
  retry evaluation 2000 ms, maximum 3 retries. Older backlog text with
  950 mA / 20 RPM is historical and does not describe current source.
- Agent sends A after continuous scored anomaly >= 2 s and reasserts on
  confirmed samples; N only on valid scored Normal. ML OFF, errors, gaps,
  reconnect subscription, web reset and shutdown never synthesize N.
- Software verification command:
  `python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_motor_agent.py`.
  Result: 10/10 PASS (including actual registered model loading, simulated
  serial Q/A/A/N, 2 s boundary, repeated A, Normal recovery, PC reset,
  model/sensor errors, gaps, OFF, reconnect and short writes).
  One unrelated pytz utcfromtimestamp deprecation warning.
- No firmware build claimed because firmware is unchanged. No real COM
  opened, no motor run and no physical safety acceptance claimed.
- Bench REQUIRED: restart updated agent; confirm installed CDC v1 firmware;
  record PB13, samples, sent A, fault state and physical PWM stop timestamps.
  Confirm no A before 2 s, firmware grace/confirmation, 2 s wait/3 retries,
  Normal recovery N, persistent-fault locking and PB12 reset. Verify OFF,
  unplug and web reset do not release a set AI flag. Observe cleared-load
  retries: the 2 s telemetry blackout may prevent timely N (R-016).
- Status VERIFIED_SOFTWARE_PENDING_BENCH_AND_GIT, not Done. Suggested commit:
  `P0-007: forward confirmed PC ML alarms to STM32 protection`.


## P0-008 — 2 s stall confirmation, three 1.5 s retries, 2026-12-11

- Owner-requested policy implemented in main.c: |RPM| < 15 AND current >=
  1000 mA for 2000 ms after existing 1500 ms startup grace. Transient recovery
  resets the confirmation timer. Stop and wait 2000 ms; at most three retries
  of 1500 ms each; third failure locks. Recovery needs RPM >= 15, current <
  1000 mA and no AI A stable for the final 500 ms. LCD shows RETRY n/3 1.5s.
- Sensor loss, >=1.3 A for 500 ms and undervoltage for 800 ms retain priority
  over all retry transitions. No timing is a measured thermal safety limit.
- Q monitor receives retry CSV immediately; START collectors still suppress
  the first 2 s. Ordinary startup filtering and five-field CSV are preserved.
- PASS: 19 tests execute extracted production Check_Protection, Safety_Reset
  and Send_Data as ARM instructions with Unicorn 2.1.4 and HAL/CDC stubs.
  Coverage: threshold boundaries/sign, transient recovery, grace, tick wrap,
  exact wait/retry boundaries, all three failures, locked reset, 499/500 ms
  final stability, AI Normal recovery, priority faults during normal/retry,
  Q-only telemetry and stopped/critical telemetry guards. Motor_Stop is stubbed;
  tests prove requests/state transitions, not DRV8871 output behavior.
- Agent regression tests 10/10 PASS, including real registered model load.
  Combined 29/29 PASS; one unrelated pytz deprecation warning.
  Reproduce with test-only Unicorn available on PYTHONPATH:
  `python -B -m pytest -q -p no:cacheprovider -p no:faulthandler current/STM32_Project/scripts/tests/test_stall_protection.py current/STM32_Project/scripts/tests/test_motor_agent.py`.
- Full GNU Arm 14.3.1 builds use the 35 generated Debug source-list entries,
  STM32F103xB/USE_HAL_DRIVER, Cortex-M3 Thumb soft-float, nano/nosys specs,
  function/data sections, gc-sections, printf float and existing linker script.
  Debug -O0: text 67724, data 848, bss 8496 B. Release -Os (existing Release
  optimization): text 41260, data 848, bss 8488 B. Startup/vector symbols
  checked. Both retain the pre-existing RWX LOAD-segment linker warning.
- IMPORTANT P0 FINDING R-017: linker declares 128K while project identifies
  C8. Debug text+data exceeds 64K; Release text+data is 42108 B and its HEX
  addresses were checked within 0x08000000..0x0800FFFF. No assumption that
  the board has 128K, and no linker capacity change made. Use Release artifact
  for subsequent reviewed bench setup, not the oversized Debug image.
- Initial test-harness linker/enum and build startup-enumeration failures were
  fixed in verification tooling; see P0-008-VERIFICATION.json for hashes,
  artifacts and limits. No source logic altered to satisfy a failing test.
- BENCH REQUIRED: verify installed image and actual MCU Flash capacity;
  record sensor/current/RPM and PWM timestamps for stall <2 s recovery,
  continuous stall, each 2 s wait/1.5 s retry, recovery on retries 1/2/3,
  persistent third failure, PB12 reset, Q Normal/N and higher-priority faults.
  No flashing, COM access, real motor operation or hardware acceptance claimed.
- Status VERIFIED_SOFTWARE_PENDING_BENCH_AND_GIT, not Done. Suggested commit:
  `P0-008: confirm stall for 2s and evaluate three 1.5s retries`.
# WEB-001 — 2026-12-12

Owner-requested web hosting and PWM/direction controls implemented across
dashboard, PC agent and USB firmware. 22 Python tests and 15 frontend core
tests PASS; TypeScript PASS; full 35-source Release firmware build PASS.
Frontend production build blocked by sandbox `spawn EPERM`; browser tests
not run. Two ARM behavioral suites skipped because `unicorn` is unavailable.
No firmware flashing, public URL or bench acceptance. Details and remaining
gates: [WEB-001-VERIFICATION.md](WEB-001-VERIFICATION.md).
# WEB-005 — 2026-12-14

IoT Monitoring `/iot-monitoring/`, Named Tunnel, Supabase tùy chọn và audit.
51 Python PASS, 2 ARM SKIP thiếu Unicorn; 15 core PASS; production build PASS;
31 Chrome E2E PASS và 3 ca Login/mất mạng cuối PASS. PS 5.1 parser/BOM và harness
launcher/cleanup PASS, không mở COM. Chi tiết engineering/WEB-005-VERIFICATION.md.
Chưa chạy Named/Supabase thật, chưa bàn thử, không đóng P0 và chưa có commit Git.
# WEB-006 — 2026-12-14

Bỏ nhãn phụ header, thêm ThemeProvider và nút sáng/tối lưu qua reload.
Production build PASS; 34 Chrome PASS; 4 ca theme cuối PASS (Login/Admin,
320/390/1440 px, dialog và điều khiển offline). Không thay backend/firmware.
Chi tiết WEB-006-VERIFICATION.md; chưa commit, không đóng P0.
# WEB-007 — 2026-12-14

Minh họa rotor quay lớn theo trạng thái STM32, có reverse và dấu nhận biết chiều.
Build PASS; 22 Chrome liên quan PASS (34,6 giây), xem ảnh mobile sáng đạt.
Không thay backend/firmware hoặc mở COM; các P0 vẫn mở. Xem WEB-007-VERIFICATION.md.
# WEB-001 / WEB-005 — Chẩn đoán 502 gián đoạn ngày 2026-12-15

- Chủ dự án báo URL Quick Tunnel trả 502 lúc 01:36:44 UTC (08:36:44 ICT).
- Log `current/.local/web/tunnel-20261215-081050-138.log`: mất edge lúc 01:36:39 UTC, `connection with edge closed`; đăng ký lại thành công lúc 01:37:00 UTC. Trước đó có DNS timeout lúc 01:21:00 và TCP tới Cloudflare cổng 7844 timeout; kết nối lại lúc 01:23:53.
- Kiểm tra sau sự cố: launcher PID 2832, cloudflared PID 9416 và Python PID 20388 còn chạy. GET local `/iot-monitoring/` HTTP 200; GET local `/api/auth/session` không có cookie HTTP 401 đúng xác thực; GET URL HTTPS do chủ dự án cung cấp HTTP 200.
- Kết luận: có bằng chứng gián đoạn kết nối connector–Cloudflare trùng thời điểm 502; dịch vụ đã phục hồi tại thời điểm kiểm tra. Chưa xác định nguyên nhân gốc thuộc Wi-Fi/router/ISP/VPN hay Cloudflare; không có bằng chứng agent đã chết. HTTP 200 sau sự cố không chứng minh origin khỏe suốt lúc xảy ra lỗi.
- Không restart tiến trình, thay cấu hình mạng, sửa firmware hoặc gửi lệnh motor. Không coi Named Tunnel là bảo đảm sửa lỗi đường truyền. Chưa xác minh độ ổn định dài hạn hoặc đóng gate phần cứng/Git.

## P0-009 ? 2026-12-15, owner-reported motor fault

Release build PASS (35 sources, Flash text+data 43264 B); 2 ARM test modules
SKIPPED (Unicorn absent). Corrected duty scaling to ARR+1; no board flashed.
No-motion/reverse/PB13 diagnosis BLOCKED pending actual IN2 wiring, installed
image, stationary encoder evidence and owner clarification. Not Done.
See [P0-009-PWM-AUDIT.md](P0-009-PWM-AUDIT.md).
# P0-010 — Web ML and PWM false-alarm software verification, 2026-12-15

43 Python PASS; 2 ARM modules SKIPPED (Unicorn absent). 24 Chrome monitor/auth
tests PASS with mocked HTTP, including new ML ACK/readback/capability/permission
and reduced-PWM abstention cases. Web/Release builds PASS; Flash text+data
43416 B. Registered model/scaler/training hashes match. Reproduced owner sample
score -0.0395618 < -0.0139606. No real bench measurement or flash performed.
Retry recovery within the 1.5 s window has a dedicated PC regression check.
See [P0-010-WEB-ML.md](P0-010-WEB-ML.md). Not Done; deployment/bench/Git pending.


## P0-011 - Forward-only PWM 0/75/100, 2026-12-15

143 Python PASS; 2 ARM modules SKIPPED (Unicorn absent); 23 Chrome monitor/auth
PASS. Web build and Release firmware PASS (Flash text+data 43288 B). Retired
ML/direction and 98 other integer PWM values are rejected before USB. No COM
opened, firmware flash, production restart or bench acceptance. Existing
physical protection and 75% ML abstention retained. Initial static-serving
failure from concurrent dist rebuild cleared on sequential rerun; no production
change to mask it. Evidence: engineering/P0-011-FORWARD-ONLY.md. Not Done.


## P0-012 - Original ML display and red anomaly text, 2026-12-15

143 Python agent/web/auth PASS; 17 Chrome monitor PASS; TypeScript/Vite build
PASS. Immediate original scoring at 75% and PWM transitions verified; original
confirmation/A-N, invalid-data handling and forward-only controls retained.
Computed red text verified on anomaly table cells and current conclusion in
both themes; Normal/OFF default colors retained. No firmware edits, real COM
or production agent restart. Known 75% false-positive risk remains. Evidence:
engineering/P0-012-ORIGINAL-ML.md. Live/bench and Git acceptance pending.
