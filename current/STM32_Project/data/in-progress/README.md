# Dữ liệu dẫn xuất / đang xử lý

Tập train mặc định là [`codex_ablation/best_train_data.csv`](codex_ablation/best_train_data.csv),
gồm 20.722 dòng Normal V5 gốc và 2.412 dòng nội suy tải vừa có truy vết.
`normal_first_v5/validation_data.csv` và `normal_first_v5/test_data.csv`
là validation và test sạch. [Cấu hình PC](../../reports/model_registry.json)
ghi các đường dẫn và hash tương ứng.

`datamain/` chứa bộ dữ liệu V4 để đối chiếu:

| File | Mẫu | Vai trò |
|---|---:|---|
| `train_data.csv` | 18.000 | Training, toàn bộ label=0 |
| `test_data.csv` | 7.700 | Đánh giá, gồm Normal và Anomaly |
| `dataset_main.csv` | 7.700 | Biểu đồ phân bố, trùng test_data.csv |

Các tên file và toàn bộ nội dung được giữ nguyên. Hai file train/test hiện
trùng từng byte với bộ V2 trong `archived/v2/data/in-progress/splits/`.
Đây là kế thừa bộ dữ liệu V2, không phải bằng chứng một đợt đo mới.

Schema: `ms,mV,mA,mW,rpm,label,scenario`.
Model học `mV,mA,mW,rpm`; không dùng dự đoán của model để thay nhãn gốc.

File làm sạch, dữ liệu sinh mô phỏng và các tập chia mới đều thuộc
`in-progress/`; tên này phân biệt chúng với dữ liệu đầu vào bất biến trong `raw/`.

## DATA-001 — Normal-first V5

[`normal_first_v5/README.md`](normal_first_v5/README.md) là bộ thử nghiệm riêng:

| File (CSV và XLSX) | Mẫu | Normal | Anomaly |
|---|---:|---:|---:|
| `train_data` | 20.722 | 20.722 | 0 |
| `validation_data` | 6.786 | 6.656 | 130 |
| `test_data` | 6.771 | 6.656 | 115 |

Sáu đầu vào từ raw; không lấy Normal mô phỏng V2/V3. Từng dòng giữ nguyên
timestamp/số đo/nhãn, có provenance riêng. XLSX theo template gốc. Không gọi
các đoạn train/validation/test cùng nguồn là phiên đo độc lập. Kết quả AI thuần,
hiệu chỉnh ngưỡng từ validation và kiểm tra toàn vẹn được lưu cùng thư mục.
