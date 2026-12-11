# ML V1 — baseline ban đầu

- `scripts/data-prep/`: đọc Excel, gộp, làm sạch, kiểm tra, sắp xếp thời gian và chia dữ liệu.
- `scripts/research/`: phân tích và huấn luyện V1 ban đầu.
- `data/in-progress/processed/`: dataset_combined, dataset_clean, dataset_time_fixed.
- `data/in-progress/splits/`: train.csv, validation.csv, test.csv.
- `models/`: isolation_forest_v1.pkl và scaler.pkl.
- `reports/`: hình phân bố cũ.

Các file đo gốc nằm tại `../../current/STM32_Project/data/raw/`.
`clean_data.py` lọc theo nhãn và điều kiện I/RPM; `fix_time.py` chỉ sắp xếp
timestamp, không resample hay sửa số đo. Không chạy script tạo dữ liệu trong
quá trình kiểm tra cấu trúc thư mục.
