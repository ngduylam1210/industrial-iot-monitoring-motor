# DATA-001 — Dữ liệu Normal-first và đối chiếu V4/V5

Ngày: 2026-11-17. Trạng thái: **VERIFIED_PENDING_GIT**.
Yêu cầu trực tiếp của chủ dự án: tạo bộ dữ liệu thiên về Normal, theo dữ liệu
và template gốc, tự kiểm thử cải thiện. Áp dụng skill task-execution.
Thí nghiệm PC riêng, không thay phần cứng/firmware hoặc model V4 đang dùng.

## Artifact

- Builder: `current/STM32_Project/scripts/build_normal_first_v5.py`.
- Bundle: `current/STM32_Project/data/in-progress/normal_first_v5/`.
- Train: 20.722 Normal; validation: 6.656 Normal + 130 anomaly;
  test: 6.656 Normal + 115 anomaly.
- Mỗi tập có CSV và XLSX. Cùng schema bảy cột, số đo/nhãn/timestamp giữ nguyên.
- XLSX dùng Sheet1/header/font/fill/border/number format/column widths từ
  workbook `normal_heavy_load_10Hz_9000samples_plain.xlsx` gốc.
- Sidecars: `row_provenance.csv`, `dataset_manifest.json`, `verification.json`.
- Candidate model/scaler và `model_metadata.json` ở cùng bundle, RESEARCH_ONLY.
- `evaluation.json`, `comparison_metrics.csv`, README ghi mọi cấu hình ngưỡng,
  per-scenario recall/FPR, average precision, ROC-AUC, sự kiện và độ trễ quan sát.

## Thiết kế phép thử

Sáu đầu vào gốc: ba log Normal không tải/nhẹ/vừa và ba XLSX heavy/overload/stall.
Không dùng Normal sinh V2/V3. Trace từng dòng bằng đường dẫn + số dòng + SHA-256.
Chia theo thời gian, embargo 5 giây cho Normal; có đối chiếu không trùng dòng
giữa tập mới và train V4. Quy tắc chọn đoạn overload cố định theo thời gian,
không theo score, không bỏ lỗi khó bằng điều kiện dòng/RPM. Giữ đủ cả 600 dòng
ngữ cảnh stall, trong đó 45 mẫu positive thuộc ba sự kiện gốc.

V4 frozen và V5 cùng bốn đặc trưng, 200 cây, seed 42, contamination=0.01.
V5 fit scaler/model chỉ trên train Normal. Lưu ngưỡng gốc, ngưỡng Normal-only
1% và lựa chọn few-fault bằng validation. Lưới alpha cố định
0.1/0.25/0.5/1%, yêu cầu recall >=95% trên mỗi loại lỗi validation; không dùng
test để chọn ngưỡng. Nếu không đạt, ghi fallback và constraint=false.
Preliminary probe trong RAM đã đọc common test để kiểm tra tính khả thi;
đây là thí nghiệm hồi cứu, không tuyên bố test hoàn toàn chưa từng được xem.

## Kết quả cuối

| Cùng test mới | V4/ngưỡng gốc | V5/ngưỡng validation |
|---|---:|---:|
| FP | 2.126 | 121 |
| FN | 0 | 0 |
| Precision | 5,13% | 48,73% |
| Recall | 100% | 100% |
| FPR | 31,94% | 1,82% |
| Average precision | 0,3877 | 0,5196 |
| Sự kiện phát hiện | 2/2 | 2/2 |

FP giảm 94,31% trên cùng benchmark mới. Đây là kết quả kết hợp thay dữ liệu
training và hiệu chỉnh ngưỡng, không quy mọi cải thiện cho tỷ lệ Normal.
Trên test V4 cũ giữ nguyên 7.700 mẫu, FP giảm 15 xuống 1, FN vẫn 0/3.015.
Model V5 dùng ngưỡng cũ -0.0613 bỏ sót 106/115 mẫu lỗi trên test mới;
V4 hiệu chỉnh chỉ theo Normal validation bỏ sót mọi positive test. Các kết quả
bất lợi đều có trong report, không chọn bỏ để tăng chỉ số.

Ngưỡng V5 được chọn: **-0.013441079876872708**. FPR validation 0,9916%; recall
overload/stall validation đều 100%. Test mới còn 120/1.657 mẫu tải vừa Normal
báo nhầm (7,24%) và một mẫu Normal trong ngữ cảnh stall.

## Kiểm thử và lần thất bại

1. Build lần đầu dừng ở so sánh style header. Điều tra thấy các StyleProxy của
   openpyxl không so sánh trực tiếp như nội dung style giữa hai workbook.
   Kiểm tra bản copy font/fill/border và style array đều bằng nhau; sửa verifier
   dùng bản copy để so sánh, không đổi layout hay dữ liệu để làm pass.
2. Probe/phiên bản đầu dùng quantile nội suy có FPR validation 67/6656, hơi vượt
   1% vì số mẫu hữu hạn. Chuyển sang order statistic `lower` và strict `<` để
   bảo đảm ngân sách. Đã chạy lại builder và test với chính sách cuối.
3. Builder cuối PASS. CSV/XLSX roundtrip và template gốc PASS; disjoint source
   rows, exact rows và embargo PASS. Hash sáu đầu vào + model/scaler/train/test
   V4 không đổi. Các CSV output giữ nguyên hash qua các lần build.
4. Pytest lần cuối: **10 passed, 1 warning, 9.96 s**. Warning từ pytz dùng
   utcfromtimestamp, không phải lỗi dữ liệu. Test kiểm tra roundtrip/style,
   lineage, chặn leakage, tỷ lệ nhãn, giữ sự kiện, thời gian không resample,
   ngưỡng từng loại lỗi và trường hợp bất khả thi, raw/V4 hash và tái nạp model.

```powershell
python -B current/STM32_Project/scripts/build_normal_first_v5.py
python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_normal_first_v5.py
```

## Giới hạn và bước sau

- Cùng phiên nguồn chia theo thời gian; embargo không tạo ra tính độc lập phiên.
- Nguồn gốc file/dòng là CONFIRMED, provenance đo phần cứng/nhãn lịch sử còn
  VERIFY_REQUIRED. Không tự gán nhãn lại bằng dự đoán.
- Tỷ lệ 98% Normal là thiết kế benchmark PROPOSED, không phải tỷ lệ lỗi đã đo.
  Chọn đoạn overload ngắn có thể làm thay đổi độ khó; legacy test đầy đủ được
  giữ để đối chiếu, song vẫn là nghiên cứu hồi cứu trên dữ liệu đã biết.
- Hai đoạn overload validation/test thuộc cùng một episode positive liên tục
  trong nguồn gốc, không phải hai lần tạo lỗi độc lập.
- Common test chỉ có một đoạn overload và một sự kiện stall. Delay quan sát
  0 ms tính từ mẫu positive đầu tiên, không phải latency end-to-end phần cứng.
- Log CSV thực khoảng 9,2 Hz; XLSX nominal 10 Hz. Không sửa timestamp thành 100 ms.
- AI-only, chưa temporal filter/domain override; raw flag runs/hour không phải
  cảnh báo/giờ của hệ đã triển khai.
- Cần phiên Normal tải vừa độc lập và kiểm tra miền điện áp thấp; giữ test hiện
  tại làm benchmark hồi cứu, không dùng để chỉnh tiếp ngưỡng rồi tuyên bố độc lập.
- R-009/R-010 và các P0 khác vẫn mở. Không có build/bench mới của firmware.
- Root chưa có `.git`; chưa commit, chưa đánh dấu Done theo DoD.

Commit message chuẩn bị:
`DATA-001: derive Normal-first dataset and compare isolated V5 baseline`.

## Ghi chú sau đánh giá báo cáo — 2026-11-17

Theo hướng dẫn của chủ dự án, [kế hoạch đo bổ sung](DATA-FUTURE-IMPROVEMENTS.md)
được ghi để cải tiến về sau, không tự dựng bộ thay thế V5 trong đợt này.
DATA-002/DATA-003 ở trạng thái DEFERRED. Ưu tiên đo tương lai: Normal tải vừa,
phiên độc lập, xác minh nguồn XLSX và các sự kiện overload/stall riêng biệt.
Anomaly lệch trục chưa thực hiện/chưa đánh giá; kết quả DATA-001 không bao gồm
khả năng phát hiện loại lỗi này. Việc ghi chú không bổ sung bằng chứng bench.
