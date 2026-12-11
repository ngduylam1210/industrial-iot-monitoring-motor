# ML V2 — pipeline hybrid và kiểm thử hồi quy

- `scripts/motor_pipeline.py`: AI V2, luật vật lý và quản lý cảnh báo.
- `scripts/alarm_filter.py`: sliding filter và state machine cảnh báo.
- `scripts/train_model.py`: công cụ huấn luyện V1/V2/V3 theo lựa chọn.
- `scripts/evaluate_model.py`: đánh giá V2 theo mặc định.
- `scripts/test_motor_pipeline.py`: bộ kiểm thử tích hợp T01–T13.
- `scripts/data-prep/`: chuẩn bị Normal V2, scaler và ghép các tập dữ liệu.
- `scripts/research/`: thí nghiệm V2 ban đầu.
- `data/in-progress/splits/`: train_v2.csv, validation_v2.csv, test_v2.csv và tập con Normal.
- `data/in-progress/generated-normal/`: Normal tải nhẹ/vừa được sinh mô phỏng.
- `models/`: isolation_forest_v2.pkl và scaler_v2.pkl.
- `reports/`: kết quả đánh giá V2 và nghiên cứu đặc trưng.

Chạy từ gốc dự án:

```powershell
python -B archived/v2/scripts/test_motor_pipeline.py
python -B archived/v2/scripts/evaluate_model.py --split test
```

T13 dùng thêm các tập Normal V3 trong `../v3/`; các script ghép dữ liệu có
phụ thuộc vào tập bất thường V1. Bộ tra đường dẫn dùng chung giữ các liên kết này.
