# DATA-001 — Ablation Isolation Forest trên PC

**Tập được chọn: [`best_train_data.csv`](../../data/in-progress/codex_ablation/best_train_data.csv).** File gồm 20.722 dòng V5 gốc và 2.412 dòng Normal tải vừa nội suy, tổng cộng 23.134 dòng. Mô hình được chọn nằm trong thư mục [`03_interpolate_target`](../../data/in-progress/codex_ablation/03_interpolate_target). Ngưỡng theo validation là `-0.013960601199091038`. Tập và model này trở thành mặc định trên PC theo DATA-004 sau lần ablation. [Hồ sơ kiểm chứng chuyển đổi](../active_ml/verification.json)

## Kết quả

V5 huấn luyện lại từ tập gốc là baseline cho mọi phép ablation. V4 đã lưu
được chấm trên cùng test để đối chiếu. FP tải vừa tính trên 1.657 mẫu Normal.
Hai phép stress dùng V5 gốc. Phép drift biến đổi đặc trưng test và giữ nhãn.

| Lần chạy | Precision | Recall | F1 Anomaly | FP | FN | FP tải vừa |
|---|---:|---:|---:|---:|---:|---:|
| V4 realtime | 5,13% | 100% | 9,76% | 2.126 | 0 | 29 |
| V5 gốc | 48,73% | 100% | 65,53% | 121 | 0 | 120 |
| Lặp một lần vùng tải vừa mục tiêu | 81,56% | 100% | 89,84% | 26 | 0 | 25 |
| Lặp ba lần vùng tải vừa mục tiêu | 83,33% | 100% | 90,91% | 23 | 0 | 22 |
| **Nội suy cục bộ vùng tải vừa mục tiêu** | **85,82%** | **100%** | **92,37%** | **19** | **0** | **17** |
| Lặp một lần toàn bộ tải vừa | 76,16% | 100% | 86,47% | 36 | 0 | 35 |
| Ép ngưỡng từ phân vị 0,5% trên validation | 57,31% | 85,22% | 68,53% | 73 | 17 | 73 |
| Drift giả lập −3% điện áp/công suất, +4% RPM | 11,49% | 100% | 20,61% | 886 | 0 | 513 |

- **FP tăng mạnh nhất khi drift đồng thời ba đặc trưng.** FP tăng từ 121 lên
  886 (7,32 lần), gồm 513 FP tải vừa và 366 FP tải nặng. Đây là tác động chung
  của ba biến đổi giả lập. Dữ liệu chạy này chưa tách được tác động riêng của
  điện áp, công suất và RPM. Vòng lặp dừng sau biến thể 6 vì vượt cả ngưỡng
  FP gấp đôi và ngưỡng F1 giảm tương đối 15%.
- **FN xuất hiện khi dùng ngưỡng chặt hơn và bỏ điều kiện recall tối thiểu
  từng loại lỗi.** Cấu hình này bỏ sót 17/100 mẫu quá tải. Recall toàn lớp
  bất thường còn 85,22%, dù F1 tăng nhẹ do FP giảm.
- **Tăng độ phủ đúng vùng có hiệu quả hơn lặp toàn bộ tải vừa trong lần chạy
  này.** Nội suy giảm báo nhầm tải vừa từ 120 xuống 17 trên test chung, với
  10 và 7 FP ở hai nửa theo thời gian. V4 có 21 và 8 FP, V5 gốc có 32 và 88 FP.
  Ứng viên có thêm một FP tải nặng so với V5 gốc, trong khi tổng FP giảm từ
  121 xuống 19. Mỗi mô hình phát hiện đủ cả hai sự kiện trên test sạch.

## Cách chọn và kiểm chứng

- Bốn biến thể train dùng các dòng Normal sẵn có. Vùng mục tiêu dùng phân vị
  **của train tải vừa**: `mV ≤ 11404` và (`mA ≥ 333` hoặc `rpm ≤ 109`).
  Có 804 dòng đáp ứng. Phương án được chọn nội suy đồng thời bốn đặc trưng
  giữa những điểm gần trong vùng. Mỗi dòng sinh mang hai chỉ số dòng cha và
  hệ số nội suy trong [`added_row_provenance.csv`](../../data/in-progress/codex_ablation/03_interpolate_target/added_row_provenance.csv).
  Cột `ms` để trống ở các dòng nội suy vì chúng không có timestamp đo.
- Giữ `StandardScaler`, `IsolationForest` 200 cây, contamination 0,01 và
  seed 42. Chọn ngưỡng và ứng viên bằng validation. Ưu tiên đạt điều kiện
  recall từng loại lỗi từ V5, rồi giảm FPR ở nửa tải vừa có FPR cao nhất,
  giảm FP tải vừa và cuối cùng giảm tổng FP. Ứng viên chọn được có 1 và 0 FP
  trên hai nửa validation tải vừa, mỗi nửa 806 mẫu. Recall validation ở cả
  overload và stall là 100%. Tổng FPR validation là 0,0901%.
- Huấn luyện lại từ CSV đã chọn tái lập chính xác điểm số và ngưỡng. Trên
  **test V4 cũ**, ứng viên có F1 99,97%, FP=2 và FN=0. V4 có F1 99,75%,
  FP=15 và FN=0. V5 gốc có F1 99,98%, FP=1 và FN=0.
- SHA-256 của 50 file được bảo vệ khớp trước/sau, gồm dữ liệu raw, hai bộ
  chia chuẩn và model/scaler V4. Dữ liệu sinh và test drift nằm trong
  `data/in-progress/codex_ablation/`. Các biến thể stress không tham gia chọn
  tập huấn luyện.
- Đây là đối chiếu hồi cứu với các đoạn theo thời gian từ phiên nguồn đã
  có. Cần test phiên đo độc lập để biết mức ổn định khi triển khai. Truy
  vết commit chờ vì thư mục gốc chưa là Git repository.

Kết quả đầy đủ: [CSV từng lần chạy](ablation_results.csv) · [Tiêu chí và kết quả chọn](selection.json) · [Kiểm chứng ứng viên](winner_verification.json) · [SHA-256](protected_sha256.json).

Lệnh chạy từ gốc dự án, khi hai thư mục đầu ra ablation chưa tồn tại:

```powershell
python -B current/STM32_Project/scripts/run_codex_ablation.py
```
