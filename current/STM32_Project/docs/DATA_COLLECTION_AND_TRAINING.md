# Quy trình thu thập dữ liệu và huấn luyện Isolation Forest

Firmware STM32 V1 đo điện áp, dòng điện và công suất bằng INA219, tính tốc độ từ encoder và truyền dữ liệu lên PC qua USB CDC. Python chạy trên PC để thu dữ liệu, huấn luyện và suy luận. Cấu hình mặc định từ DATA-004 là V5 Augmented, dùng [`best_train_data.csv`](../data/in-progress/codex_ablation/best_train_data.csv) với 23.134 mẫu Normal và dùng validation/test sạch của V5. Phần dưới ghi quy trình tạo các tập nguồn V4/V5. [Cấu hình và lệnh hiện tại](../README.md) · [Hồ sơ kiểm chứng DATA-001](../../../engineering/DATA-001-VERIFICATION.md)

## 1. Thu thập và lưu dữ liệu gốc

| File | Vai trò |
|---|---|
| [`motor/Core/Src/main.c`](../motor/Core/Src/main.c) | Firmware lấy mẫu theo cấu hình 100 ms. Hàm `Send_Data()` phát `ms,mV,mA,mW,rpm` qua USB CDC khi đã bật logging, động cơ đang chạy và qua 2 giây đầu. Thông báo lỗi và giá trị `ERR` cần được nhận diện khi rà soát dữ liệu. |
| [`scripts/collect_data.py`](../scripts/collect_data.py) | Gửi `START` qua cổng COM, nhận dòng telemetry, thêm `label` và `scenario` theo kịch bản người thu chọn, rồi ghi `data/raw/measurements/dataset_<scenario>_<YYYYMMDD_HHMMSS>.csv`. Gửi `STOP` khi kết thúc. Script nhận dạng dòng theo số trường, nên cần kiểm tra thêm kiểu dữ liệu và giá trị lỗi trước khi đưa mẫu vào tập học. |
| [`scripts/read_motor_usb.py`](../scripts/read_motor_usb.py) | Công cụ đọc USB CDC để quan sát và chẩn đoán nhanh. |
| [`scripts/realtime/realtime_inference.py`](../scripts/realtime/realtime_inference.py) | Nạp model/scaler và ngưỡng trong registry rồi ghi log riêng theo phiên, kèm phiên bản. Ví dụ [`realtime_v4_20261209_173524.csv`](../data/raw/realtime_logs/realtime_v4_20261209_173524.csv) là log V4 ngày 2026-12-09. |

Schema tập dữ liệu là `ms,mV,mA,mW,rpm,label,scenario`. `ms` là timestamp theo mili giây, `mV`, `mA`, `mW` và `rpm` là bốn đặc trưng đầu vào. `label=0` là Normal, `label=1` là Anomaly. `scenario` lưu kịch bản để truy vết và phân tích kết quả. Giữ nguyên file gốc trong `data/raw/` và lưu bản dẫn xuất trong `data/in-progress/`. [Quy ước dữ liệu gốc](../data/raw/README.md)

Sáu file nguồn được builder V5 dùng:

| File nguồn | Nội dung | Vai trò trong V5 |
|---|---|---|
| [`dataset_normal_no_load_20261021_103017.csv`](../data/raw/measurements/dataset_normal_no_load_20261021_103017.csv) | Log serial Normal không tải, 8.284 dòng | Train, validation, test |
| [`dataset_normal_light_load_20261021_200209.csv`](../data/raw/measurements/dataset_normal_light_load_20261021_200209.csv) | Log serial Normal tải nhẹ, 8.284 dòng | Train, validation, test |
| [`dataset_normal_medium_load_20261021_203956.csv`](../data/raw/measurements/dataset_normal_medium_load_20261021_203956.csv) | Log serial Normal tải vừa, 8.284 dòng | Train, validation, test |
| [`normal_heavy_load_10Hz_9000samples_plain.xlsx`](../data/raw/reference-xlsx/normal_heavy_load_10Hz_9000samples_plain.xlsx) | Workbook Normal tải nặng, 9.000 dòng | Train, validation, test và mẫu định dạng Excel |
| [`anomaly_overload_10Hz_6000samples_plain.xlsx`](../data/raw/reference-xlsx/anomaly_overload_10Hz_6000samples_plain.xlsx) | Workbook kịch bản quá tải, 6.000 dòng | Hai đoạn 100 mẫu, mỗi tập validation/test một đoạn |
| [`anomaly_stall_10Hz_600samples_plain.xlsx`](../data/raw/reference-xlsx/anomaly_stall_10Hz_600samples_plain.xlsx) | Workbook kịch bản kẹt trục, 600 dòng gồm cả ngữ cảnh Normal | Toàn bộ 600 dòng được chia cho validation và test |

Ba log serial có tốc độ hiệu dụng khoảng 9,2 Hz. Các workbook có bước thời gian danh định 100 ms. V5 giữ timestamp, số đo và nhãn gốc. Đường dẫn, dòng nguồn và SHA-256 có thể truy vết. Nguồn gốc phép đo và nhãn lịch sử vẫn cần xác minh trên bàn thử. [Bản kê dữ liệu V5](../data/in-progress/normal_first_v5/dataset_manifest.json)

## 2. Chuẩn bị các tập dữ liệu

### V4 kế thừa tập chia V2

1. Các script V1 trong [`archived/v1/scripts/data-prep/`](../../../archived/v1/scripts/data-prep) xử lý ba workbook lịch sử. `prepare_dataset.py` tạo `dataset_combined.csv`, `clean_data.py` lọc thành `dataset_clean.csv`, `fix_time.py` sắp xếp thời gian thành `dataset_time_fixed.csv`, rồi `split_dataset.py` tạo `train.csv`, `validation.csv` và `test.csv`. [Hồ sơ V1](../../../archived/v1/README.md)
2. Trong [`archived/v2/scripts/data-prep/`](../../../archived/v2/scripts/data-prep), `generate_normal_data.py` sinh hai file `normal_light_load.csv` và `normal_medium_load.csv`. `split_normal_v2.py` chia Normal theo thời gian, gồm tải nhẹ/vừa mô phỏng và tải nặng từ workbook. `prepare_dataset_v2.py` tạo `train_v2.csv` từ tập Normal, rồi ghép các dòng ngoài kịch bản Normal tải nặng từ validation/test V1 vào `validation_v2.csv` và `test_v2.csv`. V3 có chín session Normal sinh bằng mã để nghiên cứu và chưa có model V3 đã lưu trong bộ file hiện có. [Hồ sơ V2](../../../archived/v2/README.md) · [Hồ sơ V3](../../../archived/v3/README.md)
3. V4 đọc các file dưới `data/in-progress/datamain/`. SHA-256 của train và test trùng với tập chia V2 tương ứng. CSV mới từ `collect_data.py` cần được rà soát và chuẩn bị riêng trước khi có thể dùng cho lần huấn luyện tiếp theo.

| File V4 | Số mẫu | Vai trò |
|---|---:|---|
| [`datamain/train_data.csv`](../data/in-progress/datamain/train_data.csv) | 18.000 Normal | Đầu vào huấn luyện, cùng nội dung với `train_v2.csv` |
| [`datamain/test_data.csv`](../data/in-progress/datamain/test_data.csv) | 7.700 gồm 4.685 Normal và 3.015 Anomaly | Đánh giá, cùng nội dung với `test_v2.csv` |
| [`datamain/dataset_main.csv`](../data/in-progress/datamain/dataset_main.csv) | 7.700 | Đầu vào biểu đồ phân bố, cùng nội dung với `test_data.csv` |

### Normal-first V5 từ dữ liệu gốc

[`scripts/build_normal_first_v5.py`](../scripts/build_normal_first_v5.py) đọc sáu file cố định ở phần 1. Script kiểm tra schema, giá trị thiếu, kiểu số, nhãn và thứ tự thời gian. Ba log Normal được chia theo các mốc 60% và 80% số dòng, với khoảng cách 5 giây trước mỗi ranh giới. Workbook tải nặng cũng được chia thành ba khối thời gian với khoảng cách 5 giây. Các đoạn quá tải và kẹt trục vào validation/test. V5 không sử dụng các tập Normal mô phỏng V2/V3. [Quy tắc chia chi tiết](../data/in-progress/normal_first_v5/README.md)

| File V5 trong `data/in-progress/normal_first_v5/` | Normal | Anomaly | Vai trò |
|---|---:|---:|---|
| [`train_data.csv`](../data/in-progress/normal_first_v5/train_data.csv) · [`train_data.xlsx`](../data/in-progress/normal_first_v5/train_data.xlsx) | 20.722 | 0 | Tập huấn luyện mới nhất có bằng chứng đã dùng. Builder fit trực tiếp trên bảng dữ liệu trong bộ nhớ và xuất chính bảng đó ra CSV/XLSX. |
| [`validation_data.csv`](../data/in-progress/normal_first_v5/validation_data.csv) · [`validation_data.xlsx`](../data/in-progress/normal_first_v5/validation_data.xlsx) | 6.656 | 130 | Chọn ngưỡng phát hiện bất thường |
| [`test_data.csv`](../data/in-progress/normal_first_v5/test_data.csv) · [`test_data.xlsx`](../data/in-progress/normal_first_v5/test_data.xlsx) | 6.656 | 115 | Đánh giá sau khi chọn ngưỡng |
| [`row_provenance.csv`](../data/in-progress/normal_first_v5/row_provenance.csv) · [`dataset_manifest.json`](../data/in-progress/normal_first_v5/dataset_manifest.json) | | | Truy từng mẫu về file/dòng nguồn. Bản kê ghi số mẫu, quy tắc chọn và SHA-256. |
| [`verification.json`](../data/in-progress/normal_first_v5/verification.json) · [`artifact_hashes.json`](../data/in-progress/normal_first_v5/artifact_hashes.json) | | | Kết quả kiểm tra tính toàn vẹn, phân tách dòng nguồn, CSV/XLSX và hash các tệp đầu ra |

## 3. Huấn luyện và đọc kết quả

Cả V4 và V5 fit `StandardScaler` trên tập train Normal rồi fit `IsolationForest` với 200 cây, `contamination=0.01` và `random_state=42`. Khi đánh giá, mỗi model dùng scaler đã fit cùng nó. Một mẫu được gắn cờ Anomaly khi `decision_function` nhỏ hơn ngưỡng.

| Phiên bản | Script và đầu ra | Ngưỡng |
|---|---|---|
| V4 đối chiếu | [`train_v4.py`](../scripts/train_v4.py) đọc `datamain/train_data.csv`, đánh giá bằng `datamain/test_data.csv` và lưu [`isolation_forest_v4.pkl`](../models/isolation_forest_v4.pkl) cùng [`scaler_v4.pkl`](../models/scaler_v4.pkl). | `-0.0613`, kế thừa V2. Script cũng báo kết quả với ngưỡng mặc định 0. |
| Normal-first V5 | [`build_normal_first_v5.py`](../scripts/build_normal_first_v5.py) dựng tập chia, huấn luyện và lưu [`isolation_forest_v5.pkl`](../data/in-progress/normal_first_v5/isolation_forest_v5.pkl) cùng [`scaler_v5.pkl`](../data/in-progress/normal_first_v5/scaler_v5.pkl). [`model_metadata.json`](../data/in-progress/normal_first_v5/model_metadata.json) ghi ngưỡng, chính sách chọn và hash tập train/validation. | `-0.013441079876872708` theo `few_fault_validation`. Chọn trên validation với FPR Normal tối đa 1% và recall tối thiểu 95% cho từng loại lỗi validation. |

Chọn **F1 của lớp Anomaly** làm tiêu chí so sánh trên cùng tập test. Trong bảng đối chiếu AI thuần V4/V5, **`isolation_forest_v5.pkl` đạt F1 cao nhất trên cả hai tập** với ngưỡng validation. Dòng `normal_only_1pct` của V5 đồng hạng vì cho cùng ngưỡng.

| Tập test dùng chung | Model và ngưỡng | F1 Anomaly | Precision | Recall | Báo nhầm (FP) | Bỏ sót (FN) |
|---|---|---:|---:|---:|---:|---:|
| Test Normal-first V5, 6.771 mẫu | V5, ngưỡng validation | **65,53%** | 48,73% | 100% | 121 | 0 |
| Test Normal-first V5, 6.771 mẫu | V4, ngưỡng đang dùng | 9,76% | 5,13% | 100% | 2.126 | 0 |
| Test V4 cũ, 7.700 mẫu | V5, ngưỡng validation | **99,98%** | 99,97% | 100% | 1 | 0 |
| Test V4 cũ, 7.700 mẫu | V4, ngưỡng đang dùng | 99,75% | 99,50% | 100% | 15 | 0 |

[`comparison_metrics.csv`](../data/in-progress/normal_first_v5/comparison_metrics.csv) là bảng so sánh. [`evaluation.json`](../data/in-progress/normal_first_v5/evaluation.json) có chi tiết theo kịch bản và sự kiện. [`ml_metrics_v4.csv`](../reports/figures/ml_metrics_v4.csv) là bảng kết quả riêng của V4 trên test cũ.

Hai tập test có tỷ lệ Anomaly khác nhau. Test cũ đã được dùng trong nghiên cứu trước. Validation và test V5 gồm các đoạn thời gian từ cùng phiên nguồn, trong đó hai đoạn quá tải thuộc cùng một sự kiện gốc. Test V5 chỉ có hai sự kiện lỗi và còn 120/1.657 mẫu tải vừa Normal bị báo nhầm. Kết quả dùng để đối chiếu hồi cứu trên PC. Nghiệm thu phần cứng cần bằng chứng riêng. Kịch bản lệch trục vẫn chưa được đo và đánh giá. [Giới hạn kiểm chứng DATA-001](../../../engineering/DATA-001-VERIFICATION.md)

## 4. Lệnh tái lập từ gốc dự án

Khi thu trên bàn thử, thay `COM8` bằng cổng thực tế. Lệnh mặc định huấn luyện lại V5 Augmented vào một thư mục mới. Lệnh cuối tái lập V5 gốc trong thư mục riêng.

```powershell
python -B current/STM32_Project/scripts/collect_data.py COM8
python -B current/STM32_Project/scripts/train_active.py
python -B current/STM32_Project/scripts/build_normal_first_v5.py --output current/STM32_Project/data/in-progress/normal_first_v5_rebuild
```
