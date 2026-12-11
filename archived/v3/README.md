# ML V3 — nghiên cứu các session Normal

- `scripts/research/`: sinh/chia dữ liệu và nghiên cứu cảnh báo V3.
- `data/in-progress/generated-normal/`: chín file session sinh bằng mã.
- `data/in-progress/splits/`: train_normal_v3.csv, validation_normal_v3.csv, test_normal_v3.csv.

Toàn bộ chín session khớp mã `generate_normal_v3.py`; đây là dữ liệu mô phỏng,
không được gọi là chín phiên đo phần cứng. Mỗi tập chia có 9.000 mẫu Normal.
Không có model V3 đã lưu trong bộ file hiện có; không tự tạo model khi sắp xếp.
