# BÁO CÁO KIỂM TOÁN VÀ TINH GỌN DATASET, MODEL VÀ MÃ NGUỒN MACHINE LEARNING

**Dự án:** Thiết kế mạch đo giám sát thiết bị và phát hiện bất thường ứng dụng Machine Learning  
**Đối tượng kiểm toán:** Toàn bộ tập dữ liệu CSV, tệp Excel thô, mô hình `.pkl` và chuỗi xử lý ML  
**Thời gian hoàn thành:** 2026-10-28  
**Trạng thái kiểm thử sau tái cấu trúc:** 13/13 Integration Tests PASS (100%)

---

## 1. Danh sách toàn bộ Dataset trước và sau tái cấu trúc

### A. Trước tái cấu trúc (Nằm dàn trải tại thư mục gốc `data/`)
- Tổng số tệp dữ liệu: **33 file** (29 file CSV + 3 file Excel thô + 1 file PNG).
- Dung lượng dữ liệu thô: **10,892,332 bytes (10.39 MB)**.
- Tình trạng: Trộn lẫn dữ liệu thô (raw serial), dữ liệu tiền xử lý (combined, clean, time_fixed), tập chia tách V1, V2, V3 và tệp trùng lặp nội dung.

### B. Sau tái cấu trúc (Phân chia khoa học theo phân cấp trách nhiệm)
- Tổng số tệp dữ liệu hoạt động & lưu trữ: **32 file** (loại bỏ 1 file trùng lặp byte-to-byte).
- Dung lượng: **10,054,851 bytes (9.59 MB)** (tiết kiệm 837 KB bộ nhớ không cần thiết).
- Phân bổ theo 4 nhóm chức năng:
  - `data/raw/`: **15 file** (3 file Excel đo đạc gốc, 3 file ghi log serial thô, 9 file phiên đo Normal V3).
  - `data/processed/`: **6 file** (5 file dữ liệu làm sạch trung gian tái lập được, 1 file đồ thị phân bố).
  - `data/splits/`: **8 file** (5 file V2 Active, 3 file V3 Active).
  - `data/archive/`: **3 file** (3 file chia tách V1 lịch sử).

---

## 2. Bảng đối chiếu tổng dung lượng và số lượng tệp

| Thành phần | Trước kiểm toán | Sau kiểm toán | Thay đổi |
|---|---|---|---|
| **Tổng số tệp dữ liệu (CSV + XLSX + PNG)** | 33 tệp | **32 tệp** | Giảm 1 tệp trùng lặp |
| **Dung lượng lưu trữ Data** | 10.39 MB | **9.59 MB** | Tối ưu 837.5 KB |
| **Tệp dữ liệu trùng lặp (Duplicate)** | 1 tệp (`train_normal_v2.csv`) | **0 tệp** (đã loại bỏ an toàn) | Khử 100% dư thừa |
| **Cấu trúc thư mục dữ liệu** | Phẳng (1 thư mục gốc) | Phân tầng: `raw/`, `processed/`, `splits/`, `archive/` | Chuẩn hóa Data Engineering |
| **Số lượng Model & Scaler** | 5 tệp (nằm chung ở `models/`) | 5 tệp (`models/active/`: 2, `models/archive/`: 3) | Tách biệt Model Production vs Prototype |
| **Dung lượng lưu trữ Models** | 7.13 MB | **7.13 MB** | 100% bảo toàn trọng số |
| **Số lượng Script Python hoạt động** | 8 tệp cốt lõi | **8 tệp cốt lõi** | Tích hợp bộ giải đường dẫn động |

---

## 3. Danh sách Dataset giữ lại (ACTIVE, REFERENCE, REPRODUCIBLE)

### Nhóm ACTIVE (Đang phục vụ trực tiếp Pipeline, Training và Verification)
| STT | Đường dẫn mới | Số dòng | Thời gian lấy mẫu | Nhãn (`label`) | Kịch bản (`scenario`) | Vai trò |
|:---:|---|:---:|:---:|---|---|:---:|
| 1 | `data/splits/v2/train_v2.csv` | 18,000 | 100 ms | `{0: 18000}` | `normal_light_load`, `normal_medium_load`, `normal_heavy_load` | TRAIN (V2) |
| 2 | `data/splits/v2/validation_v2.csv` | 7,900 | 100 ms | `{0: 4870, 1: 3030}` | `normal_light/medium/heavy`, `anomaly_overload`, `anomaly_stall` | VALIDATION (V2) |
| 3 | `data/splits/v2/test_v2.csv` | 7,700 | 100 ms | `{0: 4685, 1: 3015}` | `normal_light/medium/heavy`, `anomaly_overload`, `anomaly_stall` | TEST (V2 Unseen) |
| 4 | `data/splits/v3/train_normal_v3.csv` | 9,000 | 100 ms | `{0: 9000}` | `normal_light_load`, `normal_medium_load`, `normal_heavy_load` | TRAIN (V3) |
| 5 | `data/splits/v3/validation_normal_v3.csv` | 9,000 | 100 ms | `{0: 9000}` | `normal_light_load`, `normal_medium_load`, `normal_heavy_load` | VALIDATION (V3) |
| 6 | `data/splits/v3/test_normal_v3.csv` | 9,000 | 100 ms | `{0: 9000}` | `normal_light_load`, `normal_medium_load`, `normal_heavy_load` | TEST (V3) |

### Nhóm REFERENCE (Dữ liệu gốc, thực nghiệm phần cứng không thể tái tạo)
| STT | Đường dẫn mới | Dung lượng | Mô tả & Nguồn gốc |
|:---:|---|:---:|---|
| 7 | `data/raw/anomaly_overload_10Hz_6000samples_plain.xlsx` | 158.4 KB | 6,000 mẫu quá tải đo đạc thực tế từ phần cứng động cơ GA25 |
| 8 | `data/raw/anomaly_stall_10Hz_600samples_plain.xlsx` | 27.2 KB | 600 mẫu kẹt trục đo đạc thực tế từ phần cứng động cơ GA25 |
| 9 | `data/raw/normal_heavy_load_10Hz_9000samples_plain.xlsx` | 237.1 KB | 9,000 mẫu tải nặng đo đạc thực tế từ phần cứng động cơ GA25 |
| 10 | `data/raw/dataset_normal_light_load_20261021_200209.csv` | 425.2 KB | 8,284 mẫu log serial trực tiếp cổng COM tải nhẹ |
| 11 | `data/raw/dataset_normal_medium_load_20261021_203956.csv` | 425.1 KB | 8,284 mẫu log serial trực tiếp cổng COM tải vừa |
| 12 | `data/raw/dataset_normal_no_load_20261021_103017.csv` | 423.8 KB | 8,284 mẫu log serial trực tiếp cổng COM không tải |
| 13-21 | `data/raw/normal_v3/normal_*_session_*.csv` (9 file) | 9 x 144 KB | 9 phiên đo độc lập (3 session x 3 kịch bản tải), mỗi file đúng 3,000 mẫu |

### Nhóm REPRODUCIBLE (Dữ liệu trung gian làm sạch, có thể tái lập từ mã nguồn)
| STT | Đường dẫn mới | Số dòng | Mã nguồn tái tạo |
|:---:|---|:---:|---|
| 22 | `data/processed/dataset_combined.csv` | 15,600 | Ghép từ 3 file Excel thô bằng `prepare_dataset.py` |
| 23 | `data/processed/dataset_clean.csv` | 15,600 | Làm sạch từ `dataset_combined.csv` bằng `clean_data.py` |
| 24 | `data/processed/dataset_time_fixed.csv` | 15,600 | Cố định bước thời gian 100 ms bằng `fix_time.py` |
| 25 | `data/processed/normal_light_load.csv` | 9,000 | Trích xuất dải tải nhẹ bằng `generate_normal_data.py` |
| 26 | `data/processed/normal_medium_load.csv` | 9,000 | Trích xuất dải tải vừa bằng `generate_normal_data.py` |
| 27 | `data/processed/data_distribution.png` | 28.5 KB | Đồ thị phân bố tạo bởi `visualize_data.py` |

---

## 4. Danh sách Dataset chuyển vào Archive

Các tập chia tách V1 và tập con phục vụ nghiên cứu đã được chuyển vào khu vực lưu trữ an toàn:

| STT | Đường dẫn mới | Số dòng | Phân bố nhãn | Lý do lưu trữ |
|:---:|---|:---:|---|---|
| 1 | `data/archive/train.csv` | 6,000 | `{0: 6000}` (Heavy load) | Tập Train V1 lịch sử, phục vụ tái lập thí nghiệm Isolation Forest V1 |
| 2 | `data/archive/validation.csv` | 4,900 | `{0: 1870, 1: 3030}` | Tập Validation V1 lịch sử, dùng đối sánh tiến hóa mô hình V1 $\rightarrow$ V2 |
| 3 | `data/archive/test.csv` | 4,700 | `{0: 1685, 1: 3015}` | Tập Test V1 lịch sử |
| 4 | `data/splits/v2/validation_normal_v2.csv` | 4,500 | `{0: 4500}` | Tập con (Normal-only) trích xuất từ `validation_v2.csv` |
| 5 | `data/splits/v2/test_normal_v2.csv` | 4,500 | `{0: 4500}` | Tập con (Normal-only) trích xuất từ `test_v2.csv` |

---

## 5. Danh sách Dataset trùng lặp được loại bỏ

| Tệp bị loại bỏ | Tệp gốc giữ lại | Mã băm SHA-256 | Số dòng | Chứng minh tương đương |
|---|---|---|:---:|---|
| `train_normal_v2.csv` | `train_v2.csv` | `7d82fa22ddbd3e0688d6bc57c8477d5378f50013348c84b80a7ca9a939aedc1d` | 18,000 | Trùng khớp 100% từng byte dữ liệu (SHA-256 identical). Đã sao lưu dự phòng tại `data_backup_pre_audit/`. |

---

## 6. Danh mục Kiểm toán Mô hình và Scaler (`models/`)

### A. Mô hình đang sử dụng (ACTIVE — `models/active/`)
1. **`isolation_forest_v2.pkl`**:
   - **Thuật toán:** `IsolationForest` (scikit-learn).
   - **Tham số:** `n_estimators=200`, `contamination=0.01`, `random_state=42`, `max_samples='auto'`, `n_jobs=-1`.
   - **Số đặc trưng:** 4 đặc trưng `['mV', 'mA', 'mW', 'rpm']`.
   - **Dataset huấn luyện:** `data/splits/v2/train_v2.csv` (18,000 mẫu Normal).
   - **Ngưỡng suy luận (Decision Threshold):** `-0.0613` (Fine-tuned trên Validation để đạt Stall Delay = 0ms và FPR = 0% trên các tải tĩnh).
   - **Scaler tương ứng:** `models/active/scaler_v2.pkl` (StandardScaler fitted trên 4 đặc trưng của `train_v2.csv`).
   - **Hiệu năng kiểm chứng (Validation V2):** Accuracy = 99.0%, Stall Recall = 100.0%, Overload Recall = 100.0%, FPR Normal tải nặng/vừa/nhẹ = 0.00%, Stall Detection Delay = 0 ms.
   - **Hiệu năng kiểm chứng (Test V2 - Unseen):** Accuracy = 99.8%, Recall Anomaly = 100.0%, FPR Normal = 0.32%.
   - **Trạng thái:** **ACTIVE (Production V2)**.

2. **`scaler_v2.pkl`**:
   - **Thuật toán:** `StandardScaler`.
   - **Đặc trưng:** `['mV', 'mA', 'mW', 'rpm']`.
   - **Trạng thái:** **ACTIVE (Production V2)**.

### B. Mô hình lưu trữ lịch sử (ARCHIVE — `models/archive/`)
3. **`isolation_forest_v1.pkl`**:
   - **Thuật toán:** `IsolationForest` V1.
   - **Tham số:** `n_estimators=200`, `contamination=0.01`, `random_state=42`.
   - **Dataset huấn luyện:** `data/archive/train.csv` (6,000 mẫu tải nặng).
   - **Scaler tương ứng:** `models/archive/scaler.pkl`.
   - **Trạng thái:** **ARCHIVE / LEGACY** (Chứng minh tiến hóa thuật toán V1).

4. **`scaler.pkl`**:
   - **Thuật toán:** `StandardScaler` V1.
   - **Trạng thái:** **ARCHIVE / LEGACY**.

5. **`isolation_forest.pkl`**:
   - **Thuật toán:** `IsolationForest` V0 Prototype.
   - **Tham số:** `n_estimators=100`, `contamination=0.05`. 5 đặc trưng cũ.
   - **Trạng thái:** **ARCHIVE / PROTOTYPE**.

---

## 7. Danh sách Script Python thực sự cần thiết

Chỉ duy trì 8 script hoạt động phục vụ đầy đủ vòng đời phát triển:

```
STM32_Project/scripts/
├── alarm_filter.py        # [Lõi] Bộ lọc trượt causal k/5 và State Machine chống rung
├── motor_pipeline.py      # [Lõi] Pipeline 3 tầng suy luận thời gian thực và xử lý batch
├── train_model.py         # [Lõi] Module huấn luyện chuẩn hóa V1/V2/V3 (có khóa bảo vệ không ghi đè)
├── evaluate_model.py      # [Lõi] Đánh giá toàn diện ma trận nhầm lẫn, Ablation, Sweep, Stall delay
├── test_motor_pipeline.py # [Lõi] Bộ kiểm thử tích hợp tự động T01 - T13 (Regression Test Suite)
├── collect_data.py        # [Phần cứng] Thu thập dữ liệu UART thực tế từ board STM32 có gán nhãn kịch bản
├── read_motor_usb.py      # [Phần cứng] Tiện ích đọc và log trực tiếp luồng USB serial tốc độ cao
└── test_uart.py           # [Phần cứng] Chẩn đoán cổng nối tiếp COM và checklist phần cứng
```

> **Đánh giá trùng lặp bộ ba tiện ích phần cứng:**
> - `collect_data.py`: Đóng vai trò là công cụ thu thập dữ liệu chính ngạch (có menu chọn kịch bản 0-7, gán nhãn tự động, lưu chuẩn header CSV).
> - `read_motor_usb.py`: Dùng để đọc nhanh luồng byte USB Virtual COM phục vụ quan sát mà không cần qua quy trình gán nhãn.
> - `test_uart.py`: Dùng khi board mạch không phản hồi (kiểm tra cáp, baudrate, liệt kê port và hướng dẫn sửa lỗi).
> - **Kết luận:** Cả 3 công cụ có vai trò bổ trợ chẩn đoán phần cứng khác nhau, giữ nguyên để không làm gián đoạn việc kiểm tra trên bench thực tế.

---

## 8. Sơ đồ cấu trúc dự án cuối cùng

```
STM32_Project/
├── data/
│   ├── raw/                           # Dữ liệu gốc đo đạc thực nghiệm từ phần cứng
│   │   ├── anomaly_overload_10Hz_6000samples_plain.xlsx
│   │   ├── anomaly_stall_10Hz_600samples_plain.xlsx
│   │   ├── normal_heavy_load_10Hz_9000samples_plain.xlsx
│   │   ├── dataset_normal_light_load_20261021_200209.csv
│   │   ├── dataset_normal_medium_load_20261021_203956.csv
│   │   ├── dataset_normal_no_load_20261021_103017.csv
│   │   └── normal_v3/                 # 9 file phiên đo độc lập của Normal V3
│   ├── processed/                     # Dữ liệu tiền xử lý, ghép nối và làm sạch
│   │   ├── dataset_combined.csv
│   │   ├── dataset_clean.csv
│   │   ├── dataset_time_fixed.csv
│   │   ├── normal_light_load.csv
│   │   ├── normal_medium_load.csv
│   │   └── data_distribution.png
│   ├── splits/                        # Các tập phân chia Train / Validation / Test
│   │   ├── v2/                        # Mô hình V2 Active (Production)
│   │   │   ├── train_v2.csv
│   │   │   ├── validation_v2.csv
│   │   │   ├── test_v2.csv
│   │   │   ├── validation_normal_v2.csv
│   │   │   └── test_normal_v2.csv
│   │   └── v3/                        # Mô hình V3 Độc lập phiên
│   │       ├── train_normal_v3.csv
│   │       ├── validation_normal_v3.csv
│   │       └── test_normal_v3.csv
│   └── archive/                       # Dữ liệu V1 lịch sử
│       ├── train.csv
│       ├── validation.csv
│       └── test.csv
│
├── models/
│   ├── active/                        # Mô hình và Scaler đang phục vụ hệ thống
│   │   ├── isolation_forest_v2.pkl
│   │   └── scaler_v2.pkl
│   └── archive/                       # Mô hình và Scaler phiên bản cũ
│       ├── isolation_forest_v1.pkl
│       ├── scaler.pkl
│       └── isolation_forest.pkl
│
├── reports/                           # Báo cáo và Registry truy xuất nguồn gốc
│   ├── dataset_manifest.csv           # Bảng thông số chi tiết từng tệp dữ liệu
│   ├── model_registry.json            # Bản đăng ký thông số và độ chính xác mô hình
│   └── evaluation_results/
│       ├── v2_validation_report.json  # Chi tiết kiểm chứng tập Validation V2
│       ├── v2_test_report.json        # Chi tiết kiểm chứng tập Test V2
│       └── ablation_study_results.csv # Kết quả khảo sát 5 bộ đặc trưng
│
├── scripts/                           # 8 script hoạt động + thư mục archive mã nguồn
│   ├── alarm_filter.py
│   ├── motor_pipeline.py
│   ├── train_model.py
│   ├── evaluate_model.py
│   ├── test_motor_pipeline.py
│   ├── collect_data.py
│   ├── read_motor_usb.py
│   ├── test_uart.py
│   └── archive/                       # 58 script nghiên cứu V1, V2, V3 gốc
│       ├── MANIFEST.json
│       ├── README.md
│       ├── v1_v2_data_prep/
│       ├── v1_v2_research/
│       └── v3_research/
│
└── docs/                              # Tài liệu kỹ thuật dự án
    ├── AUDIT_REPORT.md
    └── DATA_MODEL_AUDIT_REPORT.md
```

---

## 9. Manifest truy xuất nguồn gốc Dữ liệu và Mô hình

- **Bản kê dữ liệu:** Xuất tự động tại [`reports/dataset_manifest.csv`](file:///d:/HK1_Nam5/Du%20An%20cua%20toi/motor_INA219_roadmap/embedded_motor_roadmap/STM32_Project/reports/dataset_manifest.csv), bao gồm 31 bản ghi với đầy đủ: tên file, đường dẫn tương đối, phân nhóm, phiên bản, vai trò, số dòng, số cột, tần số lấy mẫu (100 ms), phân bố nhãn, kịch bản tải và mã SHA-256.
- **Bản đăng ký mô hình:** Xuất tự động tại [`reports/model_registry.json`](file:///d:/HK1_Nam5/Du%20An%20cua%20toi/motor_INA219_roadmap/embedded_motor_roadmap/STM32_Project/reports/model_registry.json), ghi nhận đầy đủ siêu tham số (`n_estimators=200`, `contamination=0.01`, `random_state=42`), scaler tương ứng, tập huấn luyện, ngưỡng suy luận và độ chính xác đã xác minh.

---

## 10. Kết quả kiểm thử bắt buộc sau tái cấu trúc

Toàn bộ các script hoạt động đã được trang bị bộ giải đường dẫn động đa cấp (`resolve_data_path` và `resolve_model_path`). Kết quả kiểm tra hồi quy sau khi hoàn tất việc di chuyển thư mục:

### A. Kiểm thử toàn diện 13/13 bài test (`test_motor_pipeline.py`)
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

### B. Kiểm thử Pipeline sản xuất (`motor_pipeline.py`)
- Mẫu Normal (11.7V, 100mA, 140 RPM): `score = +0.0347`, `raw_anomaly = False`, `source = 'NORMAL'`.
- Mẫu Stall (11.3V, 1050mA, 10 RPM): `score = -0.0824`, `raw_anomaly = True`, `rule_anomaly = True`, `source = 'STALL_RULE'`.
- Batch mode trên `data/splits/v2/validation_v2.csv` (7,900 mẫu):
  - Stall Anomaly Recall: **100.00%** (30/30 mẫu kẹt trục phát hiện).
  - Delay phát hiện: **0 ms**.
  - Kết quả: **PASS**.

### C. Đánh giá mô hình Hybrid trên tập Validation (`evaluate_model.py`)
- Accuracy: **0.99**, F1-Score: **0.99**.
- Kịch bản kẹt trục (`anomaly_stall`): Recall = 100.00%, Delay = 0 ms tại cả 2 mốc 10s và 30s.
- Kịch bản quá tải (`anomaly_overload`): Recall = 100.00% (3,000/3,000 mẫu).
- Kịch bản bình thường (`normal_light/medium/heavy_load`): **FPR = 0.00%** (0/4,500 mẫu báo nhầm).

### D. Kiểm tra tập kiểm thử độc lập Test V2 (`v2_test_report.json`)
- Tổng mẫu: 7,700 mẫu chưa từng tham gia huấn luyện hay tinh chỉnh ngưỡng.
- **Độ chính xác (Accuracy): 99.8%**.
- **Recall Anomaly: 100.0%** (3,015/3,015 mẫu bất thường).
- **FPR Normal: 0.32%** (chỉ 15/4,685 mẫu).

---

## 11. Những điểm chưa thể xác minh và rủi ro kỹ thuật

1. **Vùng chuyển tiếp tải nặng $\rightarrow$ chớm quá tải:**
   Khi dòng điện đạt $475 - 500\text{ mA}$ ở dải tốc độ $75 - 80\text{ RPM}$, điểm làm việc của động cơ nằm sát ranh giới phân loại của Isolation Forest đơn lẻ. Việc sử dụng cơ chế **Hybrid (AI + Physical Rules)** cùng bộ lọc trượt **3/5** là bắt buộc để ngăn chặn cảnh báo giả trong các phiên chạy tải nặng kéo dài.
2. **Sai lệch phân bố do nhiệt độ và điện áp pin:**
   Dữ liệu Normal V3 cho thấy điện áp pin dao động từ $11.6\text{ V} - 11.7\text{ V}$. Nếu pin sụt áp sâu dưới $11.0\text{ V}$, tốc độ RPM sẽ suy giảm tự nhiên dù dòng điện không đổi, có thể đẩy điểm làm việc lệch nhẹ khỏi phân bố huấn luyện.

---

## 12. Cách khôi phục trạng thái trước khi thay đổi (Rollback Instructions)

Dự án đã tạo bản sao lưu 100% nguyên trạng toàn bộ các thư mục trước khi thực hiện:
- Dữ liệu: [`STM32_Project/data_backup_pre_audit`](file:///d:/HK1_Nam5/Du%20An%20cua%20toi/motor_INA219_roadmap/embedded_motor_roadmap/STM32_Project/data_backup_pre_audit)
- Mô hình: [`STM32_Project/models_backup_pre_audit`](file:///d:/HK1_Nam5/Du%20An cua toi/motor_INA219_roadmap/embedded_motor_roadmap/STM32_Project/models_backup_pre_audit)
- Mã nguồn: [`STM32_Project/scripts_backup_pre_audit`](file:///d:/HK1_Nam5/Du%20An cua toi/motor_INA219_roadmap/embedded_motor_roadmap/STM32_Project/scripts_backup_pre_audit)

Để khôi phục lại cấu trúc ban đầu ngay lập tức:
```powershell
# 1. Khoi phuc thu muc data
Remove-Item -Path "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\STM32_Project\data" -Recurse -Force
Copy-Item -Path "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\STM32_Project\data_backup_pre_audit" -Destination "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\STM32_Project\data" -Recurse -Force

# 2. Khoi phuc thu muc models
Remove-Item -Path "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\STM32_Project\models" -Recurse -Force
Copy-Item -Path "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\STM32_Project\models_backup_pre_audit" -Destination "d:\HK1_Nam5\Du An cua toi\motor_INA219_roadmap\embedded_motor_roadmap\STM32_Project\models" -Recurse -Force
```
