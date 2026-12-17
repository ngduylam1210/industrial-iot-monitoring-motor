# Giám sát động cơ INA219 và phát hiện bất thường

Industrial Equipment Monitoring and Machine Learning-Based Anomaly Detection System.

**Hướng dẫn vận hành:** [Đưa dashboard lên web và quản lý dữ liệu](HUONG_DAN_WEB_VA_DU_LIEU.md)
— chạy/dừng HTTPS, quản lý tài khoản/quyền, tìm CSV, sao lưu và khôi phục.

## Hình ảnh hệ thống

### Phần cứng

![Phần cứng hệ thống giám sát động cơ](hardware/hardware.png)

### Màn hình đăng nhập

![Màn hình đăng nhập dashboard](hardware/login.png)

### Giao diện giám sát

![Giao diện dashboard giám sát động cơ](hardware/interface.png)

### Sơ đồ mạch và PCB

Hai bản vẽ PDF có thể mở qua các liên kết sau:

- [Sơ đồ nguyên lý — SCH_Anomaly.pdf](hardware/SCH_Anomaly.pdf)
- [Bản vẽ PCB — PCB_Anomaly.pdf](hardware/PCB_Anomaly.pdf)

## Cấu trúc làm việc

```text
current/                         # Các nhánh mới nhất đang sử dụng
  STM32_Project/
    motor/                       # Firmware STM32 V1 / CubeIDE
    scripts/                     # Thu thập dữ liệu, huấn luyện và suy luận PC
    data/
      raw/                       # CSV/XLSX đầu vào gốc và log realtime
      in-progress/codex_ablation/ # Tập train và model V5 Augmented
      in-progress/datamain/      # Bộ train/test V4 để đối chiếu
    models/                      # Model/scaler V4 và các lần huấn luyện lại
    reports/                     # Kết quả và registry hiện tại
    docs/
  dashboard/                     # Dashboard phần cứng, tài khoản/quyền và truy cập HTTPS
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
- `raw` giữ nguyên đầu vào; mọi bản làm sạch, dữ liệu sinh và tập chia thuộc `in-progress`.
- Khi chuyển sang phiên bản tiếp theo, lưu snapshot có tên phiên bản trong `archived`.
- `obsolete` là nơi xem xét dọn sau; chưa có file nào bị xóa khi sắp xếp.
- Firmware là V1. Cấu hình Python/ML mặc định là V5 Augmented.

Xem [hướng dẫn nhánh hiện tại](current/STM32_Project/README.md),
[các phiên bản cũ](archived/README.md) và [quy tắc obsolete](obsolete/README.md).

## File đang dùng để training

[`train_active.py`](current/STM32_Project/scripts/train_active.py) và suy luận
realtime dùng cấu hình V5 Augmented trong [model registry](current/STM32_Project/reports/model_registry.json).
Tập train là [`best_train_data.csv`](current/STM32_Project/data/in-progress/codex_ablation/best_train_data.csv),
gồm 20.722 mẫu V5 gốc và 2.412 mẫu Normal tải vừa nội suy. Validation và test
dùng các tập sạch của Normal-first V5. Model và scaler V4 có thể được chọn
lại khi chạy realtime bằng `--model v4`.

## Thí nghiệm dữ liệu Normal-first V5 — DATA-001

Bộ dẫn xuất mới ở [`current/STM32_Project/data/in-progress/normal_first_v5/`](current/STM32_Project/data/in-progress/normal_first_v5/README.md).
Train 20.722 mẫu Normal; validation/test lần lượt 98,08%/98,30% Normal.
CSV và XLSX giữ bảy cột và cách trình bày workbook gốc, truy xuất từng dòng
qua `row_provenance.csv`. Không sinh hoặc sửa số đo, nhãn và timestamp.
Đây là bộ dữ liệu nguồn để tạo V5 Augmented. Thí nghiệm gốc và kết quả V4
được giữ để đối chiếu.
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
python -B current/STM32_Project/scripts/train_active.py
python -B current/STM32_Project/scripts/realtime/realtime_inference.py --self-test
python -B current/STM32_Project/scripts/collect_data.py COM8
python -B current/tools/verify_layout.py
```

Kết quả chọn tập train và giới hạn đánh giá được ghi trong
[báo cáo ablation](current/STM32_Project/reports/codex_ablation/SUMMARY.md).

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
