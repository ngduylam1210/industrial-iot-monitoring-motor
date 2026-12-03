# Firmware V1 và Python/ML V4 hiện tại

| Thư mục | Nội dung |
|---|---|
| `motor/` | Dự án STM32CubeIDE đang dùng; mã firmware và cấu hình phần cứng |
| `scripts/` | Thu thập USB, huấn luyện V4, suy luận realtime và vẽ báo cáo |
| `data/raw/` | File đo gốc CSV/XLSX và log realtime; giữ nguyên nội dung |
| `data/in-progress/` | Dữ liệu dẫn xuất để làm sạch, chia tập và training |
| `models/` | `isolation_forest_v4.pkl` và `scaler_v4.pkl` |
| `reports/` | Hình, bảng số liệu và registry đang dùng |
| `docs/` | Tài liệu luồng hệ thống; đọc ghi chú cập nhật đường dẫn |

Chạy từ thư mục này:

```powershell
python -B scripts/collect_data.py COM8
python -B scripts/realtime/realtime_inference.py --self-test
python -B scripts/realtime/realtime_inference.py --port COM8
```

Huấn luyện lại khi đã chuẩn bị và kiểm tra dữ liệu:

```powershell
python -B scripts/train_v4.py
```

`train_v4.py` ghi lại hai file model/scaler V4 hiện tại khi chạy. Việc sắp xếp
thư mục không chạy training và không thay đổi model, dữ liệu hoặc ngưỡng.

Dữ liệu đầu vào nằm tại `data/in-progress/datamain/`: `train_data.csv`,
`test_data.csv`, `dataset_main.csv`. File cuối phục vụ biểu đồ phân bố, hiện
trùng nội dung với `test_data.csv`; vẫn được giữ nguyên.

Các script làm sạch/chia dữ liệu lịch sử nằm tại
`../../archived/v1/scripts/data-prep/` và `../../archived/v2/scripts/data-prep/`.
Chưa có bước tự động chuyển CSV mới thu sang bộ training V4.

## Bộ dữ liệu thử nghiệm Normal-first V5

[`data/in-progress/normal_first_v5/README.md`](data/in-progress/normal_first_v5/README.md)
ghi quy tắc chia, kết quả so sánh V4/V5 và giới hạn kiểm chứng. Có ba tập
`train_data`, `validation_data`, `test_data` ở cả CSV và XLSX; schema và số đo
giữ theo nguồn. Metadata nguồn nằm riêng, không thêm cột vào dữ liệu training.

```powershell
python -B scripts/build_normal_first_v5.py
python -B -m pytest -q -p no:cacheprovider scripts/tests/test_normal_first_v5.py
```

Script dựng từ sáu đầu vào lịch sử đã chỉ định, chưa phải pipeline nhận mọi
CSV mới thu. Model/scaler V5 chỉ phục vụ nghiên cứu và nằm cùng bộ thử nghiệm;
`train_v4.py` và realtime V4 tiếp tục dùng đường dẫn cũ.

## Ghi chú đo bổ sung và hướng cải tiến

[Kế hoạch dữ liệu tương lai](../../engineering/DATA-FUTURE-IMPROVEMENTS.md)
ghi các loại dữ liệu cần xác minh/đo lại, ưu tiên Normal tải vừa và phiên chạy
độc lập. Đổi dataset được để dành cho giai đoạn cải tiến nếu chưa cần cho tiêu
chí nghiệm thu báo cáo hiện tại. V5 được báo cáo đúng phạm vi hồi cứu.
**Anomaly lệch trục chưa thực hiện, chưa có kết quả đánh giá**; mục
`anomaly_misalign` trong menu thu thập chỉ là tên kịch bản. DATA-002/DATA-003
đang DEFERRED; các P0 phần cứng vẫn theo backlog hiện tại.
