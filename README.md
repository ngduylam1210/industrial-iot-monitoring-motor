# Giám sát động cơ INA219 và phát hiện bất thường

Industrial Equipment Monitoring and Machine Learning-Based Anomaly Detection System.

## Cấu trúc làm việc

```text
current/                         # Các nhánh mới nhất đang sử dụng
  STM32_Project/
    motor/                       # Firmware STM32 V1 / CubeIDE
    scripts/                     # Thu thập dữ liệu và ML V4
    data/
      raw/                       # CSV/XLSX đầu vào gốc và log realtime
      in-progress/datamain/      # Bộ train/test V4 đang dùng
    models/                      # Model và scaler V4
    reports/                     # Kết quả và registry hiện tại
    docs/
  dashboard/
  designs/                       # Ảnh tham chiếu dashboard
  docs/                          # Hướng dẫn kỹ thuật
  tools/                         # Công cụ đường dẫn và kiểm tra bố cục
archived/
  v0/, v1/, v2/, v3/             # Mỗi phiên bản ML có scripts/data/models riêng
  audits/, research-index/       # Báo cáo và danh mục nghiên cứu cũ
  design-records/, project-history/
obsolete/                        # Backup, build cũ, cache, script vá và công cụ cũ
engineering/, roadmap/           # Hồ sơ kỹ thuật và kế hoạch dùng chung
```

- `current` là nhánh đang làm, không khẳng định đã nghiệm thu phần cứng.
- `raw` giữ nguyên đầu vào; mọi bản làm sạch và tập chia thuộc `in-progress`.
- Khi chuyển sang phiên bản tiếp theo, lưu snapshot có tên phiên bản trong `archived`.
- `obsolete` là nơi xem xét dọn sau; chưa có file nào bị xóa khi sắp xếp.
- Firmware đang là V1, Python/ML đang là V4; đây là hai hệ phiên bản khác nhau.

Xem [hướng dẫn nhánh hiện tại](current/STM32_Project/README.md),
[các phiên bản cũ](archived/README.md) và [quy tắc obsolete](obsolete/README.md).

## File đang dùng để training

`current/STM32_Project/scripts/train_v4.py` đọc:

- `current/STM32_Project/data/in-progress/datamain/train_data.csv`: 18.000 Normal.
- `current/STM32_Project/data/in-progress/datamain/test_data.csv`: 7.700 Normal/Anomaly.

`dataset_main.csv` phục vụ biểu đồ phân bố, hiện trùng `test_data.csv`.
Hai tập train/test kế thừa bộ V2.

## Thí nghiệm dữ liệu Normal-first V5 — DATA-001

Bộ dẫn xuất mới ở [`current/STM32_Project/data/in-progress/normal_first_v5/`](current/STM32_Project/data/in-progress/normal_first_v5/README.md).
Train 20.722 mẫu Normal; validation/test lần lượt 98,08%/98,30% Normal.
CSV và XLSX giữ bảy cột và cách trình bày workbook gốc, truy xuất từng dòng
qua `row_provenance.csv`. Không sinh hoặc sửa số đo, nhãn và timestamp.
Đây là thí nghiệm PC được chủ dự án yêu cầu ngày 2026-11-17; các P0 vẫn mở.
V4 đang dùng giữ nguyên; model V5 và bảng so sánh nằm riêng cùng bộ dữ liệu.
Các đoạn chia theo thời gian vẫn thuộc cùng phiên nguồn, chưa phải test phiên độc lập.

Theo ghi chú ngày 2026-11-17, việc đổi dataset tiếp theo được để dành cho giai
đoạn cải tiến; ưu tiên tương lai là đo Normal tải vừa theo phiên độc lập và
xác minh nguồn cũ. **Lệch trục chưa thực hiện/chưa đánh giá**, được ghi riêng
trong [kế hoạch đo bổ sung](engineering/DATA-FUTURE-IMPROVEMENTS.md).

```powershell
python -B current/STM32_Project/scripts/build_normal_first_v5.py
python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_normal_first_v5.py
```

## Lệnh thường dùng từ gốc dự án

```powershell
python -B current/STM32_Project/scripts/realtime/realtime_inference.py --self-test
python -B current/STM32_Project/scripts/collect_data.py COM8
python -B current/tools/verify_layout.py
```

Dashboard: chuyển vào `current/dashboard`, chạy `npm test` hoặc `npm run dev`.
CubeIDE: import project từ `current/STM32_Project/motor`; Debug/Release cũ được
giữ trong `obsolete/build-artifacts/motor`, cần build lại ở vị trí mới.

## Hồ sơ chuẩn

- `backlog.yaml`: nguồn trạng thái công việc.
- `project_state.yaml`: trạng thái hệ thống và đường dẫn hiện tại.
- `roadmap/SPRINT.md`, `roadmap/ROADMAP.md`: Sprint và mốc phát triển.
- `engineering/DECISIONS.md`, `engineering/RISKS.md`, `engineering/TEST_LOG.md`.
- `archived/project-history/DONE.md`: lịch sử hoàn thành, không xóa.
- `AGENTS.md`: hợp đồng làm việc của AI.
- `engineering/ORG-001-moves.json`: đường dẫn cũ/mới, kích thước và hash trước di chuyển.
- `engineering/ORG-001-VERIFICATION.md`: phạm vi và bằng chứng kiểm tra sau di chuyển.

Giữ quy trình Embedded Scrum: audit → triển khai nhỏ → kiểm thử phù hợp → ghi
bằng chứng → cập nhật trạng thái. Các P0 phần cứng vẫn cần kiểm chứng trên bàn thử.
