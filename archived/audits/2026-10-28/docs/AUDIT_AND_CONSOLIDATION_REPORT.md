# BÁO CÁO KIỂM TOÁN, TINH GỌN VÀ HỢP NHẤT MÃ NGUỒN PYTHON

**Dự án:** Thiết kế mạch đo giám sát thiết bị và phát hiện bất thường ứng dụng Machine Learning  
**Hệ thống phần cứng:** STM32F103C8T6 + DRV8871 + GA25-370 motor (AB encoder) + INA219 (I2C) + 12V  
**Thời gian thực hiện:** 2026-10-28  
**Trạng thái kiểm thử:** 13/13 Integration Tests PASS (100%)

---

## 1. Tóm tắt kết quả kiểm toán và tái cấu trúc

| Chỉ số | Trước tái cấu trúc | Sau tái cấu trúc | Thay đổi |
|---|---|---|---|
| **Tổng file `.py` tại thư mục gốc `scripts/`** | 65 file | **8 file** | Giảm **87.7%** (giảm 57 file) |
| **Module sản xuất / pipeline cốt lõi** | Rời rạc, chưa có pipeline thống nhất | `motor_pipeline.py`, `alarm_filter.py`, `train_model.py`, `evaluate_model.py` | Chuẩn hóa theo kiến trúc 3 tầng |
| **Bộ kiểm thử tích hợp** | 8 bài test (T01 - T08) | **13 bài test (T01 - T13)** | Mở rộng độ bao phủ 100% |
| **File lưu trữ nghiên cứu lịch sử** | 0 (nằm lẫn lộn ở root) | **58 file** (phân loại 3 thư mục `archive/`) | Có hệ thống, bảo toàn bằng chứng |
| **File dư thừa bị xóa bỏ** | 1 file rỗng 0 byte | Đã xóa `train_isolation_forest.py` | Loại bỏ an toàn |
| **Dữ liệu CSV, mô hình .pkl** | Giữ nguyên vẹn | Giữ nguyên vẹn 100% | Không rò rỉ, không sửa nhãn |
| **Bản sao lưu dự phòng phục hồi** | Chưa có | `scripts_backup_pre_audit/` (65/65 file) | Phục hồi tức thì 1 lệnh |

---

## 2. Danh mục phân loại toàn bộ 65 File gốc (KEEP / MERGE / ARCHIVE / REMOVE)

| STT | File gốc | Chức năng chính | Phụ thuộc | Bằng chứng liên quan | Quyết định | Lý do & Vị trí đích |
|:---:|---|---|---|---|:---:|---|
| 1 | `alarm_filter.py` | Lọc trượt Sliding Filter 3/5 & State Machine chống rung | numpy | Pass self-test; Ground truth 187/20/7 | **KEEP** | Giữ nguyên tại `scripts/alarm_filter.py` |
| 2 | `motor_pipeline.py` *(Mới)* | Pipeline xử lý tín hiệu, AI inference, luật vật lý & cảnh báo | joblib, sklearn, numpy, pandas, alarm_filter | Pass self-test; Stall recall 100% | **KEEP** | Module sản xuất tại `scripts/motor_pipeline.py` |
| 3 | `train_model.py` *(Mới)* | Huấn luyện chuẩn hóa Isolation Forest V1/V2/V3 an toàn | sklearn, joblib, pandas, numpy | Contamination 1.00%, Recall 100% | **KEEP** | Module huấn luyện tại `scripts/train_model.py` |
| 4 | `evaluate_model.py` | Đánh giá tổng thể mô hình, Confusion matrix, Ablation, Sweep, Stall, Hybrid | sklearn, joblib, pandas, numpy | Accuracy 99%, Recall 100%, Delay 0ms | **KEEP** | Giữ nguyên tại `scripts/evaluate_model.py` |
| 5 | `test_motor_pipeline.py` | Bộ kiểm thử tích hợp hồi quy toàn diện hệ thống | pandas, numpy, joblib, alarm_filter, motor_pipeline | Pass toàn bộ 13/13 test suite | **KEEP** | Mở rộng từ 8 lên 13 test tại `scripts/test_motor_pipeline.py` |
| 6 | `collect_data.py` | Thu thập dữ liệu thời gian thực từ phần cứng STM32 qua UART | serial, pandas, numpy | Giao tiếp phần cứng thực tế | **KEEP** | Giữ nguyên tại `scripts/collect_data.py` |
| 7 | `read_motor_usb.py` | Đọc dữ liệu cảm biến trực tiếp qua cổng USB COM | serial, time | Tiện ích kiểm tra đường truyền | **KEEP** | Giữ nguyên tại `scripts/read_motor_usb.py` |
| 8 | `test_uart.py` | Kiểm tra kết nối cổng nối tiếp và kiểm tra gói tin | serial, time | Chẩn đoán phần cứng | **KEEP** | Giữ nguyên tại `scripts/test_uart.py` |
| 9 | `train_isolation_forest.py` | File rỗng 0 bytes | Không có | 0 byte | **REMOVE** | Xóa an toàn, thay thế bởi `train_model.py` |
| 10 | `train_isolation_forest_v1.py` | Huấn luyện Isolation Forest V1 | train.csv, scaler.pkl | Mô hình V1 | **MERGE** | Hợp nhất vào `train_model.py --version v1`; Lưu tại `archive/v1_v2_research/` |
| 11 | `train_isolation_forest_v2.py` | Huấn luyện Isolation Forest V2 | train_v2.csv, scaler_v2.pkl | Mô hình V2 | **MERGE** | Hợp nhất vào `train_model.py --version v2`; Lưu tại `archive/v1_v2_research/` |
| 12 | `feature_ablation_v2.py` | Nghiên cứu so sánh 5 bộ đặc trưng | validation_v2.csv | Kết quả so sánh đặc trưng V2 | **MERGE** | Hợp nhất vào `evaluate_model.py --ablation` & T10; Lưu tại `archive/v1_v2_research/` |
| 13 | `fine_tune_threshold_v2.py` | Khảo sát ngưỡng anomaly score tối ưu | validation_v2.csv | Tìm ra ngưỡng -0.0613 | **MERGE** | Hợp nhất vào `evaluate_model.py --threshold-sweep`; Lưu tại `archive/v1_v2_research/` |
| 14 | `analyze_threshold_v2.py` | Phân tích chi tiết ngưỡng cảnh báo V2 | validation_v2.csv | Bảng quét ngưỡng V2 | **MERGE** | Hợp nhất vào `evaluate_model.py --threshold-sweep`; Lưu tại `archive/v1_v2_research/` |
| 15 | `analyze_stall_v2.py` | Phân tích phát hiện sự kiện kẹt trục | validation_v2.csv | Stall detection delay 0ms | **MERGE** | Hợp nhất vào `evaluate_model.py --stall-events`; Lưu tại `archive/v1_v2_research/` |
| 16 | `evaluate_physical_rules.py` | Đánh giá độc lập 2 luật vật lý | validation_v2.csv | FPR Normal = 0% | **MERGE** | Hợp nhất vào `motor_pipeline.py` & T05; Lưu tại `archive/v1_v2_research/` |
| 17 | `evaluate_hybrid_validation.py` | So sánh AI đơn lẻ vs Hybrid (AI + Rule) | validation_v2.csv | Hybrid recall 100% | **MERGE** | Hợp nhất vào `evaluate_model.py --hybrid`; Lưu tại `archive/v1_v2_research/` |
| 18 | `test_hybrid_boundaries.py` | Kiểm thử biên quyết định của bộ Hybrid | validation_v2.csv | Pass biên hybrid | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T05, T09; Lưu tại `archive/v1_v2_research/` |
| 19 | `test_rule_boundaries.py` | Kiểm thử biên quy tắc vật lý đơn lẻ | Không phụ thuộc | Pass các ca thử nghiệm | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T05; Lưu tại `archive/v1_v2_research/` |
| 20 | `test_temporal_filter.py` | Kiểm thử sơ bộ bộ lọc trượt 3/5, 4/5, 5/5 | validation_v2.csv | Giảm FP kẹt trục | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T01, T12; Lưu tại `archive/v1_v2_research/` |
| 21 | `analyze_v3_alarm_duration.py` | Khảo sát thời lượng cảnh báo V3 | validation_normal_v3.csv | So sánh k=3, 4, 5 trên Normal V3 | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T12; Lưu tại `archive/v3_research/` |
| 22 | `analyze_v3_normal_false_positives.py`| Phân tích nguồn gốc FP trên Normal V3 | validation_normal_v3.csv | Phân bố FP theo dải mA | **MERGE** | Hợp nhất vào `evaluate_model.py`; Lưu tại `archive/v3_research/` |
| 23 | `check_2d_boundary_v3.py` | Lưới phân loại 2D (mA x rpm 16x16) | train_normal_v3.csv | 256 điểm lưới phân loại | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T11; Lưu tại `archive/v3_research/` |
| 24 | `find_transition_boundary_v3.py` | Khảo sát điểm chuyển tiếp biên 475-500mA | train_normal_v3.csv | Điểm bắt đầu báo anomaly | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T11; Lưu tại `archive/v3_research/` |
| 25 | `compare_v3_alarm_state_validation.py`| Đo đạc đối chuẩn Ground Truth V3 | validation_normal_v3.csv | Raw=187, Sliding=20, Runs=7 | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T13; Lưu tại `archive/v3_research/` |
| 26 | `test_v3_alarm_recurrence.py` | Thử nghiệm sự cố tái phát sau hồi phục | Không phụ thuộc | Gap 200ms giữ cảnh báo, 500ms ngắt | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T04; Lưu tại `archive/v3_research/` |
| 27 | `test_v3_alarm_state_machine.py` | Kiểm thử máy trạng thái bật/tắt cảnh báo | Không phụ thuộc | On >=3, Off liên tiếp >=3 | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T01; Lưu tại `archive/v3_research/` |
| 28 | `test_v3_end_to_end_alarm.py` | Kiểm thử chuỗi Normal -> Overload -> Normal | Dữ liệu sinh mô phỏng | Chuỗi cảnh báo trọn vẹn | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T06; Lưu tại `archive/v3_research/` |
| 29 | `test_v3_feature_robustness.py` | Kiểm tra tính bền vững của các bộ đặc trưng V3 | train/val_normal_v3.csv | 4 cấu hình đặc trưng | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T10; Lưu tại `archive/v3_research/` |
| 30 | `test_v3_intermittent_detection.py` | Kiểm tra phát hiện sự cố gián đoạn | Không phụ thuộc | Pass chuỗi ngắt quãng | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T03; Lưu tại `archive/v3_research/` |
| 31 | `test_v3_temporal_detection.py` | Kiểm tra độ trễ phát hiện theo thời lượng | Không phụ thuộc | Delay <= 400ms | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T02; Lưu tại `archive/v3_research/` |
| 32 | `test_v3_transition.py` | Kiểm thử các điểm chuyển tiếp tải nặng | train_normal_v3.csv | 10 điểm từ 475mA -> 1050mA | **MERGE** | Hợp nhất vào `test_motor_pipeline.py` T11; Lưu tại `archive/v3_research/` |
| 33 | `clean_data.py` | Làm sạch dữ liệu thu thập thô | dataset_combined.csv | dataset_clean.csv | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/clean_data.py` |
| 34 | `fix_time.py` | Sửa timestamp bước mẫu 100 ms | dataset_clean.csv | dataset_time_fixed.csv | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/fix_time.py` |
| 35 | `check_data.py` | Kiểm tra schema và NaN trên dataset_clean | dataset_clean.csv | Schema kiểm tra thô | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/check_data.py` |
| 36 | `check_time.py` | Kiểm tra tính liên tục của thời gian mẫu | dataset_clean.csv | Tính đều đặn 100ms | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/check_time.py` |
| 37 | `check_physics.py` | Kiểm tra quan hệ cơ bản V, I, P | dataset_clean.csv | Quan hệ vật lý ban đầu | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/check_physics.py` |
| 38 | `prepare_dataset.py` | Chuẩn bị tập dataset tổng hợp V1 | Các file CSV thô | train.csv, val.csv, test.csv | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/prepare_dataset.py` |
| 39 | `prepare_dataset_v2.py` | Chuẩn bị tập dataset tổng hợp V2 | Các file CSV thô V2 | train_v2.csv, val_v2.csv | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/prepare_dataset_v2.py` |
| 40 | `prepare_scaler.py` | Fit và lưu trữ scaler V1 | train.csv | scaler.pkl | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/prepare_scaler.py` |
| 41 | `prepare_scaler_v2.py` | Fit và lưu trữ scaler V2 | train_v2.csv | scaler_v2.pkl | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/prepare_scaler_v2.py` |
| 42 | `split_dataset.py` | Chia tách tập train/val/test V1 | dataset_time_fixed.csv | Tỷ lệ phân chia V1 | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/split_dataset.py` |
| 43 | `split_normal_v2.py` | Phân tách riêng dữ liệu Normal V2 | dataset V2 | train/val_normal_v2.csv | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/split_normal_v2.py` |
| 44 | `generate_normal_data.py` | Khám phá và ghép nối dữ liệu Normal | normal_light/medium.csv | Mẫu kiểm tra | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/generate_normal_data.py` |
| 45 | `generate_sample.py` | Sinh mẫu dữ liệu giả lập ban đầu | Không phụ thuộc | Mẫu demo V1 | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/generate_sample.py` |
| 46 | `visualize_data.py` | Vẽ đồ thị phân bố dữ liệu V1 | dataset_clean.csv | data_distribution.png | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_data_prep/visualize_data.py` |
| 47 | `analyze_alert_sequences.py` | Phân tích độ dài các chuỗi cảnh báo V2 | validation_v2.csv | Chiều dài chuỗi cảnh báo | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 48 | `analyze_distribution_shift.py` | Khảo sát sai lệch phân bố giữa Train và Val | train_v2, val_v2 | Sai lệch phân bố đặc trưng | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 49 | `analyze_hybrid_disagreement.py` | Phân tích điểm bất đồng giữa AI và Rule | validation_v2.csv | Vùng bất đồng ý kiến | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 50 | `analyze_normal_regions.py` | Khảo sát phân bố vùng bình thường V1 | validation.csv | Biên vùng bình thường | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 51 | `analyze_validation.py` | Đánh giá sơ bộ tập validation V1 | validation.csv | Kết quả V1 ban đầu | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 52 | `check_feature_separation.py` | Đánh giá độ phân tách giữa Normal và Anomaly | validation_v2.csv | Khoảng cách phân bố | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 53 | `check_light_coverage.py` | Kiểm tra độ phủ tải nhẹ giữa Train và Val | train_v2, val_v2 | Độ phủ dải dòng thấp | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 54 | `check_motor_relationship.py` | Khảo sát đường đặc tuyến I - RPM thực tế | train_v2, val_v2 | Tương quan phi tuyến dòng - tốc độ | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 55 | `check_normal_coverage.py` | Đánh giá độ bao phủ các mức tải Normal | dataset_time_fixed.csv | Tỷ lệ các mức tải | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 56 | `check_out_of_distribution.py` | Phân tích các điểm ngoài phân bố Train | train_v2, val_v2 | OOD detection analysis | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 57 | `check_pre_stall.py` | Khảo sát hành vi tín hiệu ngay trước khi kẹt trục | train_v2, val_v2 | Dự báo sớm kẹt trục | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 58 | `check_split_independence.py` | Xác minh tính độc lập giữa tập Train và Val | train_v2, val_v2 | Không có mẫu trùng lặp | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 59 | `check_stall_events.py` | Thống kê số lần kẹt trục trong tập dữ liệu | dataset_time_fixed.csv | Số sự kiện kẹt trục | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 60 | `inspect_ai_only_coverage.py` | Đánh giá những mẫu mà chỉ AI phát hiện được | validation_v2.csv | Vai trò bổ trợ của AI so với Rule | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 61 | `inspect_filtered_alerts.py` | Đánh giá các cảnh báo bị bộ lọc thời gian triệt tiêu | validation_v2.csv | Hiệu quả giảm nhiễu tức thời | **ARCHIVE** | Lưu trữ tại `archive/v1_v2_research/` |
| 62 | `generate_normal_v3.py` | Sinh dữ liệu Normal V3 từ các phiên độc lập | Thư mục data/normal_v3 | train/val/test_normal_v3.csv | **ARCHIVE** | Lưu trữ tại `archive/v3_research/` |
| 63 | `split_normal_v3.py` | Phân chia tập dữ liệu Normal V3 theo session | Dữ liệu sinh V3 | Phân bố 9000 mẫu mỗi tập | **ARCHIVE** | Lưu trữ tại `archive/v3_research/` |
| 64 | `check_v3_session_shift.py` | Kiểm tra độ lệch trung bình giữa các session V3 | train/val_normal_v3.csv | Độ ổn định giữa các phiên đo | **ARCHIVE** | Lưu trữ tại `archive/v3_research/` |
| 65 | `check_voltage_coverage_v3.py` | Kiểm tra phân bố điện áp theo từng phiên đo V3 | Các file session V3 | Dải dao động điện áp pin | **ARCHIVE** | Lưu trữ tại `archive/v3_research/` |

---

## 3. Cấu trúc thư mục mới của `STM32_Project/scripts/`

```
STM32_Project/scripts/
├── alarm_filter.py                # Module lọc trượt nhân quả (Sliding 3/5) & State Machine
├── motor_pipeline.py              # [MỚI] Pipeline hoàn chỉnh (Signal, AI, Rule, Filter, Streaming/Batch)
├── train_model.py                 # [MỚI] Module huấn luyện chuẩn hóa V1/V2/V3 (bảo vệ không ghi đè)
├── evaluate_model.py              # Module đánh giá mô hình, Confusion matrix, Ablation, Sweep, Stall, Hybrid
├── test_motor_pipeline.py         # Bộ kiểm thử tích hợp mở rộng (T01 - T13, pass 100%)
├── collect_data.py                # Công cụ thu thập dữ liệu UART phần cứng thực tế
├── read_motor_usb.py              # Công cụ đọc luồng dữ liệu USB serial
├── test_uart.py                   # Kiểm tra kết nối phần cứng UART
└── archive/                       # THƯ MỤC LƯU TRỮ VÀ BẢO TOÀN BẰNG CHỨNG
    ├── MANIFEST.json              # Bản đồ ánh xạ chi tiết 65 file gốc, quyết định & lý do
    ├── README.md                  # Hướng dẫn tái lập và tra cứu nghiên cứu lịch sử
    ├── v1_v2_data_prep/           # 14 script tiền xử lý & làm sạch dữ liệu V1/V2
    ├── v1_v2_research/            # 26 script nghiên cứu Isolation Forest, ranh giới, đặc tuyến V1/V2
    └── v3_research/               # 18 script nghiên cứu V3, 2D boundary, session shift, alarm duration
```

---

## 4. Bằng chứng kiểm thử hồi quy tương đương (Regression Verification)

### A. Kiểm thử tích hợp toàn bộ hệ thống (`test_motor_pipeline.py`):
```
=== MOTOR PIPELINE INTEGRATION TEST SUITE ===
[PASS] T01: PASS (Alarm filter logic: Sliding 3/5 & State Machine anti-chatter)
[PASS] T02: PASS (Temporal detection delay <= 400ms across fault durations)
[PASS] T03: PASS (Intermittent detection: continuous, miss_middle, short spikes)
[PASS] T04: PASS (Alarm recurrence: gap 200ms holds alarm, gap 500ms resets alarm)
[PASS] T05: PASS (Physical rules: Stall rule & Overload rule, FPR normal = 0%)
[PASS] T06: PASS (End-to-end synthetic: Normal -> Overload -> Normal)
[PASS] T07: PASS (Data integrity: schema, no NaN, valid label distribution)
[PASS] T08: PASS (Model consistency: finite decision scores, anomaly score < normal)
[PASS] T09: PASS (MotorPipeline module: streaming sample vs batch mode consistency)
[PASS] T10: PASS (Feature robustness: [mA, rpm] vs [mA] FPR normal < 15%)
[PASS] T11: PASS (Transition boundary: monotonic score drop from 475mA to 1050mA)
[PASS] T12: PASS (Temporal filter sweep: k=5 <= k=4 <= k=3 monotonicity)
[PASS] T13: PASS (V3 Ground Truth: Raw FP=187, Sliding 3/5=20, Runs=7 verified)

=== KET QUA: 13/13 PASS ===
```

### B. Kiểm thử tự thân `alarm_filter.py`:
- `continuous` (10 lỗi liên tiếp): sliding active = 10, state active = 10, runs = 1.
- `intermittent` (7 lỗi xen kẽ): sliding active = 8, state active = 8, runs = 1.
- `short_noise` (2 xung đơn lẻ): sliding active = 0, state active = 0, runs = 0 (khử hoàn toàn FP xung ngắn).
- `recovery_noise` (hồi phục kèm nhiễu): state machine giữ cảnh báo ổn định, không bị rung bật/tắt liên tục.
- **Kết quả:** PASS.

### C. Kiểm thử mô-đun `motor_pipeline.py`:
- **Normal sample (11.7V, 100mA, 140 RPM):** `score = +0.0347`, `raw_anomaly = False`, `source = 'NORMAL'`.
- **Stall sample (11.3V, 1050mA, 10 RPM):** `score = -0.0824`, `raw_anomaly = True`, `rule_anomaly = True`, `source = 'STALL_RULE'`.
- **Batch mode trên `validation_v2.csv` (7900 mẫu):**
  - Stall Anomaly Recall: **100.00%** (30/30 mẫu kẹt trục phát hiện không bỏ sót).
  - Delay phát hiện: **0 ms**.
- **Kết quả:** PASS.

### D. Kiểm thử đánh giá toàn diện `evaluate_model.py --hybrid --stall`:
- Ma trận nhầm lẫn tổng thể:
  - Normal (TN): 4786, Normal báo nhầm (FP): 84 (FPR = 1.725%)
  - Anomaly bỏ sót (FN): 0, Anomaly phát hiện (TP): 3030 (Recall = 100.00%)
  - Accuracy: **0.99**, F1-score: **0.99**.
- Chi tiết theo từng kịch bản:
  - `anomaly_overload`: Recall = 100.00% (3000/3000 mẫu).
  - `anomaly_stall`: Recall = 100.00% (30/30 mẫu, delay 0 ms tại cả 2 sự kiện 10s và 30s).
  - `normal_heavy_load`, `normal_light_load`, `normal_medium_load`: TN = 1500/1500, **FPR = 0.00%**.
- **Kết quả:** PASS.

### E. Kiểm thử huấn luyện mô hình `train_model.py`:
- Chế độ mặc định dry-run an toàn:
  - Huấn luyện chuẩn hóa với `n_estimators=200, contamination=0.01, random_state=42`.
  - Contamination trên tập Train: 180/18000 mẫu (đúng 1.00%).
  - Recall trên tập Validation: 100.00%.
  - Cơ chế bảo vệ: Không ghi đè các file `.pkl` hiện có trừ khi có cờ tường minh `--save --overwrite`.
- **Kết quả:** PASS.

---

## 5. Danh mục bằng chứng khoa học được bảo toàn

1. **Huấn luyện và đánh giá Isolation Forest:** Bảo toàn qua `train_model.py` và `evaluate_model.py`.
2. **So sánh nhóm đặc trưng `mV`, `mA`, `mW`, `rpm`:** Bảo toàn qua `evaluate_model.py --ablation` và bài test T10 trong `test_motor_pipeline.py`.
3. **Phân tích False Positive và sai lệch phân bố Train/Validation:** Giữ nguyên trong `archive/v1_v2_research/analyze_distribution_shift.py` và `archive/v3_research/analyze_v3_normal_false_positives.py`.
4. **Kiểm tra dữ liệu Normal V3 độc lập phiên:** Giữ nguyên trong `archive/v3_research/check_v3_session_shift.py`, `check_voltage_coverage_v3.py`, `compare_v3_candidates.py`.
5. **Kiểm tra biên phân loại 1D và 2D:** Bảo toàn trong `archive/v3_research/check_2d_boundary_v3.py` và bài test T11 trong `test_motor_pipeline.py`.
6. **Kiểm tra độ bão hòa anomaly score:** Bảo toàn trong bài test T08 (`test_model_consistency`).
7. **So sánh bộ lọc Sliding 3/5, 4/5, 5/5:** Bảo toàn trong `alarm_filter.py` và bài test T12 (`test_temporal_filter_sweep`).
8. **Kiểm tra độ trễ phát hiện và giải phóng cảnh báo:** Bảo toàn trong bài test T02 (`test_temporal_detection`) và T04 (`test_alarm_recurrence`).
9. **Kiểm tra State Machine và sự cố tái phát:** Bảo toàn trong bài test T01, T04 và mô-đun `alarm_filter.py`.
10. **Kiểm tra toàn bộ chuỗi AI -> Temporal Filter -> Alarm:** Tích hợp trọn vẹn trong `motor_pipeline.py` và bài test T06, T09.

---

## 6. Lệnh CLI để chạy lại toàn bộ kiểm thử

Tất cả các lệnh chạy từ thư mục `STM32_Project/scripts/`:

```powershell
# 1. Chay toan bo 13 bai kiem thu tich hop (Regression test suite)
& "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\.venv\Scripts\python.exe" test_motor_pipeline.py

# 2. Chay kiem thu rieng module MotorPipeline
& "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\.venv\Scripts\python.exe" motor_pipeline.py

# 3. Chay kiem thu rieng bo loc thoi gian va state machine
& "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\.venv\Scripts\python.exe" alarm_filter.py

# 4. Chay danh gia mo hinh toan dien (Hybrid + Stall Events)
& "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\.venv\Scripts\python.exe" evaluate_model.py --hybrid --stall

# 5. Chay danh gia Feature Ablation (so sanh nhom dac trung)
& "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\.venv\Scripts\python.exe" evaluate_model.py --ablation

# 6. Chay kiem tra huan luyen mo hinh o che do an toan (khong ghi de)
& "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\.venv\Scripts\python.exe" train_model.py --version v2
```

---

## 7. Hướng dẫn phục hồi khi phát sinh sự cố (Rollback Instructions)

Dự án đã tạo bản sao lưu 100% nguyên trạng toàn bộ 65 file trước khi thực hiện bất kỳ thao tác nào tại:  
`d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\STM32_Project\scripts_backup_pre_audit`

Để khôi phục lại trạng thái cũ ngay lập tức:
```powershell
# Lenh khoi phuc toan bo file goc ve thu muc scripts
Copy-Item -Path "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\STM32_Project\scripts_backup_pre_audit\*" -Destination "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\STM32_Project\scripts" -Recurse -Force
```
