# Firmware V1 và Python/ML V5 Augmented

| Thư mục | Nội dung |
|---|---|
| `motor/` | Dự án STM32CubeIDE đang dùng; mã firmware và cấu hình phần cứng |
| `scripts/` | Thu thập USB, huấn luyện cấu hình đang dùng, suy luận realtime và vẽ báo cáo |
| `data/raw/` | File đo gốc CSV/XLSX và log realtime; giữ nguyên nội dung |
| `data/in-progress/` | Dữ liệu dẫn xuất để làm sạch, chia tập và training |
| `models/` | Cặp model/scaler V4 để đối chiếu và các lần huấn luyện lại |
| `reports/` | Hình, bảng số liệu và registry đang dùng |
| `docs/` | Tài liệu luồng hệ thống; đọc ghi chú cập nhật đường dẫn |

Chạy từ thư mục này:

```powershell
python -B scripts/collect_data.py COM8
python -B scripts/realtime/realtime_inference.py --self-test
python -B scripts/realtime/realtime_inference.py --port COM8
python -B scripts/realtime/realtime_inference.py --port COM8 --model v4
```

## PB13 và màn hình USB CDC

Sau khi nạp firmware cập nhật, chạy `python -B scripts/motor_agent.py` từ
thư mục này. Agent tự dò CDC, kết nối lại khi cắm USB và ghi log giám sát
vào `reports/live_monitor/`. Có thể chỉ định `--port COM8` hoặc
`--usb-serial <serial>` khi có nhiều bo. Xem [cách mở dashboard](../dashboard/README.md).

- PB12 vẫn dùng để bật/tắt motor và xử lý reset lỗi theo firmware hiện có.
  PB13 bật/tắt ML, mặc định OFF sau reset. Nhấn PB13 khi motor đang chạy
  để chuyển giữa ML ON và OFF.
- `Q\n` đăng ký telemetry và `@STATE v=1 seq=... ml=... motor=... fault=...`.
  Agent gửi `A\n` khi `ANOMALY` liên tục đủ 2 giây và `N\n` khi một mẫu
  hợp lệ được ML đánh giá Normal. Đây là yêu cầu bảo vệ, chưa có ACK lệnh.
  Firmware xác nhận kẹt liên tục 2 giây sau grace khởi động 1,5 giây;
  dừng nghỉ 2 giây rồi thử lại tối đa 3 lần, mỗi lần 1,5 giây. Nút Reset web chỉ xóa bộ đếm PC; tắt ML,
  mất dữ liệu hoặc lỗi model không gửi N để xóa cờ AI. Dùng PB12 để reset
  khóa lỗi theo firmware. Agent vẫn phải chạy trên PC; PB13 không khởi chạy Python.
  Chế độ Q gửi telemetry ngay trong retry để agent có thể gửi N kịp thời;
  collector START vẫn bỏ qua 2 giây đầu. Hồi phục cần |RPM| >= 15, dòng < 1000 mA,
  không còn cờ AI và ổn định trong 500 ms cuối lần thử. Bảo vệ độc lập
  không cần PC: kẹt khi |RPM| < 15 và dòng >= 1000 mA liên tục 2 giây.
  Nếu chỉ phát hiện bằng ML, agent chờ 2 giây rồi firmware xác nhận thêm
  2 giây; không gộp hai bộ đếm thành một. Quá dòng >= 1,3 A trong 500 ms,
  thấp áp và mất cảm biến vẫn có quyền dừng sớm hơn.
  Chưa nghiệm thu chu trình dừng/retry/reset trên bo thật.
- Dừng agent bằng Ctrl+C trước khi chạy script thu thủ công. Script cũ
  vẫn dùng `START/STOP` và CSV năm trường. Agent không chạy thu dữ liệu
  huấn luyện hoặc huấn luyện lại mô hình.

Huấn luyện lại khi đã chuẩn bị và kiểm tra dữ liệu:

```powershell
python -B scripts/train_active.py
python -B scripts/diagram/plot_distribution.py
```

[`model_registry.json`](reports/model_registry.json) ghép model, scaler,
ngưỡng và đường dẫn dữ liệu. Hồ sơ mặc định `v5_augmented` dùng
[`best_train_data.csv`](data/in-progress/codex_ablation/best_train_data.csv) có
23.134 mẫu Normal, trong đó 2.412 mẫu là nội suy. Validation và test là các
file CSV sạch trong `data/in-progress/normal_first_v5/`. Cặp model/scaler
đang nạp xuất phát từ `03_interpolate_target` với ngưỡng
`-0.013960601199091038`. Log realtime mới ghi phiên bản và ngưỡng của hồ sơ
đã chọn. Mỗi lần chạy `train_active.py` tạo một bundle mới trong
`models/training_runs/` để đối chiếu với bộ đã đăng ký. Kết quả bổ sung xem
trong [hồ sơ kiểm chứng PC](reports/active_ml/verification.json).

`train_v4.py` là script huấn luyện V4 theo tập `datamain/`. Lệnh đó ghi lại
cặp model/scaler V4. Lệnh realtime `--model v4` nạp snapshot V4 đã đăng ký.

Các script làm sạch/chia dữ liệu lịch sử nằm tại
`../../archived/v1/scripts/data-prep/` và `../../archived/v2/scripts/data-prep/`.
CSV mới thu cần được rà soát và chia tập trước khi đưa vào huấn luyện.

## Bộ dữ liệu thử nghiệm Normal-first V5

[`data/in-progress/normal_first_v5/README.md`](data/in-progress/normal_first_v5/README.md)
ghi quy tắc chia, kết quả so sánh V4/V5 và giới hạn kiểm chứng. Có ba tập
`train_data`, `validation_data`, `test_data` ở cả CSV và XLSX; schema và số đo
giữ theo nguồn. Metadata nguồn nằm riêng, không thêm cột vào dữ liệu training.

```powershell
python -B scripts/build_normal_first_v5.py
python -B -m pytest -q -p no:cacheprovider scripts/tests/test_normal_first_v5.py
```

Script dựng bộ Normal-first V5 từ sáu đầu vào lịch sử. Bộ V5 gốc là baseline
của V5 Augmented và cung cấp validation/test sạch.

## Ghi chú đo bổ sung và hướng cải tiến

[Kế hoạch dữ liệu tương lai](../../engineering/DATA-FUTURE-IMPROVEMENTS.md)
ghi các loại dữ liệu cần xác minh/đo lại, ưu tiên Normal tải vừa và phiên chạy
độc lập. V5 Augmented đã là mặc định trong code PC. Bằng chứng hiện có dựa
trên dữ liệu hồi cứu và serial mô phỏng. Firmware V1 và thử nghiệm bench
tiếp tục được theo dõi riêng.
**Anomaly lệch trục chưa thực hiện, chưa có kết quả đánh giá**; mục
`anomaly_misalign` trong menu thu thập chỉ là tên kịch bản. DATA-002/DATA-003
đang DEFERRED; các P0 phần cứng vẫn theo backlog hiện tại.
