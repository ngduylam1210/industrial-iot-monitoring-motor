# DATA-001 — Bộ dữ liệu Normal-first V5

Ngày: 2026-11-17. Trạng thái: thí nghiệm PC, chưa thay thế V4 đang dùng.

Theo ghi chú của chủ dự án ngày 2026-11-17, đo bổ sung và đổi dataset tiếp theo được để dành cho giai đoạn cải tiến nếu chưa cần cho tiêu chí nghiệm thu báo cáo. **Lệch trục (anomaly_misalign) chưa thực hiện và chưa được đánh giá.** Xem [ghi chú cải thiện và loại dữ liệu cần đo](../../../../../engineering/DATA-FUTURE-IMPROVEMENTS.md) (DATA-002/DATA-003: DEFERRED). Các P0 phần cứng vẫn mở.

## Dữ liệu và cách trình bày

CSV và XLSX cùng bảy cột `ms,mV,mA,mW,rpm,label,scenario`, cùng thứ tự và đơn vị gốc. XLSX dùng Sheet1, header/style/độ rộng cột của workbook gốc. Không sinh số đo, không sửa timestamp, công suất hoặc nhãn. Metadata nằm riêng trong row_provenance.csv và dataset_manifest.json.

Mở Excel: [train_data.xlsx](train_data.xlsx), [validation_data.xlsx](validation_data.xlsx), [test_data.xlsx](test_data.xlsx). CSV: [train](train_data.csv), [validation](validation_data.csv), [test](test_data.csv).

| Tập | Tổng mẫu | Normal | Anomaly | Normal (%) |
|---|---:|---:|---:|---:|
| train | 20722 | 20722 | 0 | 100.00 |
| validation | 6786 | 6656 | 130 | 98.08 |
| test | 6771 | 6656 | 115 | 98.30 |

## Quy tắc chia tập cố định

Ba log Normal: chia thời gian theo mốc dòng 60%/80%, bỏ 5 giây trước mỗi ranh giới. Heavy XLSX: train <595000 ms, validation [600000,745000), test >=750000. Overload: validation [0,10000), test [300000,310000), mỗi đoạn 100 mẫu. Stall giữ đủ 600 mẫu và mọi sự kiện: validation <40000, test >=40000, gồm ngữ cảnh Normal. Phần overload còn lại ở nguyên file gốc và được kiểm tra thêm qua legacy test; giảm tỷ lệ anomaly là thay đổi lấy mẫu benchmark, không phải tạo thêm giờ vận hành thực tế.

Mỗi dòng có source_file/source_row/SHA-256. Không có dòng nguồn dùng chung giữa các tập; khoảng cách thời gian giảm liên hệ ngắn hạn nhưng không biến các đoạn thành phiên đo độc lập. Mỗi mức tải chỉ có ít nguồn; chưa thể đồng thời chia theo phiên và giữ đủ mọi miền tải.

## So sánh trên cùng dữ liệu

Cùng bốn đặc trưng, 200 cây, seed 42, contamination=0.01. V5 fit scaler/model chỉ trên train Normal. Baseline là model/scaler V4 đã lưu, không huấn luyện lại. n_jobs=1 để tránh lỗi tạo pipe trong sandbox.

Ba chính sách ngưỡng: inherited=-0.0613; normal_only_1pct lấy phân vị 1% trên Normal validation; few_fault_validation thử alpha=0.1/0.25/0.5/1%, chọn FPR validation thấp nhất có recall >=95% trên từng loại lỗi validation. Nếu không có ngưỡng đạt, giữ alpha=1% và ghi constraint=false. Không chọn ngưỡng bằng test. Bộ ít anomaly không đồng nghĩa cần anomaly để fit model.

| Dữ liệu | Model/ngưỡng | FP | FN | Precision (%) | Recall (%) | FPR (%) | F1 (%) | Sự kiện phát hiện |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| normal_first_test | V4/inherited | 2126 | 0 | 5.13 | 100.00 | 31.94 | 9.76 | 2/2 |
| normal_first_test | V4/normal_only_1pct | 31 | 115 | 0.00 | 0.00 | 0.47 | 0.00 | 0/2 |
| normal_first_test | V4/few_fault_validation | 31 | 115 | 0.00 | 0.00 | 0.47 | 0.00 | 0/2 |
| legacy_v4_test | V4/inherited | 15 | 0 | 99.50 | 100.00 | 0.32 | 99.75 | 2/2 |
| legacy_v4_test | V4/normal_only_1pct | 0 | 3015 | 0.00 | 0.00 | 0.00 | 0.00 | 0/2 |
| legacy_v4_test | V4/few_fault_validation | 0 | 3015 | 0.00 | 0.00 | 0.00 | 0.00 | 0/2 |
| normal_first_test | V5/inherited | 4 | 106 | 69.23 | 7.83 | 0.06 | 14.06 | 1/2 |
| normal_first_test | V5/normal_only_1pct | 121 | 0 | 48.73 | 100.00 | 1.82 | 65.53 | 2/2 |
| normal_first_test | V5/few_fault_validation | 121 | 0 | 48.73 | 100.00 | 1.82 | 65.53 | 2/2 |
| legacy_v4_test | V5/inherited | 0 | 3006 | 100.00 | 0.30 | 0.00 | 0.60 | 1/2 |
| legacy_v4_test | V5/normal_only_1pct | 1 | 0 | 99.97 | 100.00 | 0.02 | 99.98 | 2/2 |
| legacy_v4_test | V5/few_fault_validation | 1 | 0 | 99.97 | 100.00 | 0.02 | 99.98 | 2/2 |

## Diễn giải kết quả

Trên cùng test mới, V4/ngưỡng gốc có 2126 FP, V5/ngưỡng validation có 121 FP (giảm 94.31%); recall V5 = 100.00%. Precision tăng từ 5.13% lên 48.73%. Average precision tăng từ 0.3877 lên 0.5196; chỉ số xếp hạng này không phụ thuộc ngưỡng đã chọn.

Trên legacy test giữ nguyên, FP giảm 15 xuống 1, recall V5 = 100.00%. Đây là đối chiếu nghiên cứu hồi cứu; bộ legacy đã được xem và dùng trong các nghiên cứu trước.

Kết quả vận hành so sánh cả thay dữ liệu lẫn hiệu chỉnh ngưỡng. Giữ -0.0613 cho V5 làm mất nhiều recall, vì thang điểm thay đổi sau fit. V4 không đạt đồng thời ràng buộc recall từng loại và FPR validation <=1% trong lưới đã thử; dòng few_fault_validation của V4 là fallback, không phải ngưỡng đạt yêu cầu. Phân vị dùng order statistic lower và so sánh '<' để không vượt ngân sách FPR validation do làm tròn mẫu.

V5 vẫn có 120/1657 mẫu tải vừa báo nhầm (7,24%), cùng một mẫu Normal trong ngữ cảnh stall. Cần kiểm tra nguồn/nhãn và bổ sung phiên tải vừa độc lập, nhất là miền điện áp thấp; không chỉnh ngưỡng tiếp bằng test này. Hai sự kiện test ít, không suy rộng recall 100% thành bảo đảm an toàn hoặc khả năng phát hiện mọi loại lỗi.

Chi tiết từng tải, PR-AUC (average precision), ROC-AUC, ngưỡng, độ trễ theo sự kiện và số chuỗi cờ giả theo thời gian thực nằm trong evaluation.json. Chuỗi cờ giả tức thời chưa qua lọc; không gọi đó là số cảnh báo vận hành/giờ.

## Giới hạn và kiểm chứng

- Retrospective same-session chronological blocks, not independent hardware runs.
- Source measurement provenance/labels are inherited, not newly bench-verified.
- Sparse test contains one overload excerpt and one stall event; no population recall claim.
- Validation/test overload excerpts come from the same continuous original positive episode.
- Legacy test and source data were already examined during prior research.
- Original data is unresampled: serial logs ~9.2 Hz; XLSX nominal 10 Hz.
- No normal-domain override, physical rule or temporal filter in these AI-only comparisons.
- New model is research only; current V4 inference/model registry is not replaced.
- Tỷ lệ Normal >=98% là tiêu chí benchmark PROPOSED, không phải tỷ lệ lỗi đã đo ngoài thực tế.
- Quy tắc vật lý hoặc lọc thời gian không được dùng để che lỗi của AI trong báo cáo này.
- P0 phần cứng R-009/R-010 vẫn mở. Git traceability chờ vì root chưa là Git repository.

Kiểm chứng round-trip CSV/XLSX, khớp từng dòng nguồn, nhãn, phân tách và hash được ghi trong verification.json. Bộ test pytest riêng kiểm tra thêm các sự kiện và hiệu chỉnh ngưỡng.

## Tái lập

Từ gốc dự án:

```powershell
python -B current/STM32_Project/scripts/build_normal_first_v5.py
python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_normal_first_v5.py
```

Lệnh build chỉ tạo lại artifact bên trong normal_first_v5; không đổi các model/data V4 hoặc firmware. requirements.txt đã khai báo openpyxl để xuất XLSX.
