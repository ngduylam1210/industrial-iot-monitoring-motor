# ARCHIVE MÃ NGUỒN NGHIÊN CỨU & THÍ NGHIỆM LỊCH SỬ

Thư mục này lưu trữ các kịch bản thực nghiệm, khám phá dữ liệu và kiểm chứng giai đoạn V1, V2, V3 nhằm bảo toàn 100% bằng chứng khoa học, phục vụ viết báo cáo kỹ thuật và tái lập thí nghiệm.

Tất cả các chức năng cốt lõi đã được chuẩn hóa và hợp nhất vào 5 module chính tại `STM32_Project/scripts/`:
1. `motor_pipeline.py`: Pipeline tích hợp (xử lý tín hiệu, suy luận AI Isolation Forest, quy tắc vật lý Stall/Overload, lọc thời gian và State Machine).
2. `alarm_filter.py`: Bộ lọc trượt nhân quả (Sliding Causal Filter k/5) và Máy trạng thái (Alarm State Machine anti-chatter).
3. `train_model.py`: Huấn luyện chuẩn hóa Isolation Forest cho các phiên bản V1, V2, V3 (có cơ chế chống ghi đè an toàn).
4. `evaluate_model.py`: Đánh giá mô hình, ma trận nhầm lẫn, phân tích theo kịch bản, Feature Ablation, Threshold Sweep, Stall Detection Delay và so sánh Hybrid.
5. `test_motor_pipeline.py`: Bộ kiểm thử tích hợp tự động gồm 13 bài test (T01 - T13).
6. Các tiện ích giao tiếp phần cứng: `collect_data.py`, `read_motor_usb.py`, `test_uart.py`.

---

## Cấu trúc thư mục Archive

### 1. `v1_v2_data_prep/` (14 file)
Chứa các script tiền xử lý, làm sạch và chia tách dữ liệu ban đầu:
- `clean_data.py`, `fix_time.py`: Sửa lỗi bước thời gian (100 ms) và khử nhiễu.
- `check_data.py`, `check_time.py`, `check_physics.py`: Kiểm tra định dạng dữ liệu và định luật vật lý cơ bản.
- `prepare_dataset.py`, `prepare_dataset_v2.py`: Ghép nối các file thô thành tập dữ liệu tổng hợp.
- `prepare_scaler.py`, `prepare_scaler_v2.py`: Khởi tạo và lưu `scaler.pkl`, `scaler_v2.pkl`.
- `split_dataset.py`, `split_normal_v2.py`: Chia tách Train/Validation/Test cho V1 và V2.
- `generate_normal_data.py`, `generate_sample.py`, `visualize_data.py`: Khám phá phân bố dữ liệu và sinh mẫu.

### 2. `v1_v2_research/` (26 file)
Chứa các kịch bản nghiên cứu chuyên sâu về Isolation Forest V1, V2, ranh giới vật lý và bộ lọc:
- `train_isolation_forest_v1.py`, `train_isolation_forest_v2.py`: Mã nguồn huấn luyện đơn lẻ V1 và V2 (đã hợp nhất vào `train_model.py`).
- `feature_ablation_v2.py`: Nghiên cứu so sánh 5 bộ đặc trưng (đã hợp nhất vào `evaluate_model.py --ablation` và `test_motor_pipeline.py` T10).
- `analyze_threshold_v2.py`, `fine_tune_threshold_v2.py`: Khảo sát ngưỡng tối ưu -0.0613 (đã hợp nhất vào `evaluate_model.py --threshold-sweep`).
- `analyze_stall_v2.py`, `check_stall_events.py`: Phân tích sự kiện kẹt trục (đã hợp nhất vào `evaluate_model.py --stall-events`).
- `evaluate_physical_rules.py`, `evaluate_hybrid_validation.py`, `test_hybrid_boundaries.py`, `test_rule_boundaries.py`: Nghiên cứu và chứng minh quy tắc vật lý kết hợp AI (đã tích hợp vào `motor_pipeline.py` và `test_motor_pipeline.py` T05).
- `test_temporal_filter.py`: Kiểm thử sơ bộ bộ lọc trượt 3/5, 4/5, 5/5 (đã tích hợp vào `alarm_filter.py` và `test_motor_pipeline.py` T01, T12).
- Các script phân tích phân bố: `analyze_alert_sequences.py`, `analyze_distribution_shift.py`, `analyze_hybrid_disagreement.py`, `analyze_normal_regions.py`, `analyze_validation.py`, `check_feature_separation.py`, `check_light_coverage.py`, `check_motor_relationship.py`, `check_normal_coverage.py`, `check_out_of_distribution.py`, `check_pre_stall.py`, `check_split_independence.py`, `inspect_ai_only_coverage.py`, `inspect_filtered_alerts.py`.

### 3. `v3_research/` (18 file)
Chứa các nghiên cứu và thực nghiệm thế hệ V3 (Normal V3 độc lập phiên, phân tích biên 2D, suy giảm False Positive):
- `generate_normal_v3.py`, `split_normal_v3.py`, `validate_new_normal.py`: Sinh và phân tách tập dữ liệu Normal V3.
- `check_v3_session_shift.py`, `check_voltage_coverage_v3.py`, `compare_v3_candidates.py`: Chứng minh tính độc lập phiên và độ bao phủ điện áp.
- `check_2d_boundary_v3.py`, `find_transition_boundary_v3.py`: Khảo sát ranh giới phân loại 2D (mA x rpm) và điểm chuyển tiếp biên (đã tích hợp vào `test_motor_pipeline.py` T11).
- `analyze_v3_normal_false_positives.py`: Phân tích nguồn gốc FP trên Normal V3.
- `analyze_v3_alarm_duration.py`, `compare_v3_alarm_state_validation.py`: Khảo sát thời lượng cảnh báo, chứng minh số liệu chuẩn mực (Ground Truth: Raw FP = 187, Sliding 3/5 = 20 FP, Runs = 7). Đã tích hợp vào `test_motor_pipeline.py` T13.
- Các script kiểm thử nguyên mẫu V3: `test_v3_alarm_recurrence.py`, `test_v3_alarm_state_machine.py`, `test_v3_end_to_end_alarm.py`, `test_v3_feature_robustness.py`, `test_v3_intermittent_detection.py`, `test_v3_temporal_detection.py`, `test_v3_transition.py`.

---

## Hướng dẫn tái lập và tra cứu

- Để tra cứu chi tiết từng file, xem bảng ánh xạ tại: `archive/MANIFEST.json`.
- Mọi file trong archive đều giữ nguyên 100% nội dung mã nguồn gốc để có thể chạy lại bất cứ khi nào cần.
- Lưu ý: Khi chạy script từ thư mục con trong `archive/`, đảm bảo cập nhật đường dẫn tương đối tới `../data` và `../models` nếu cần thực thi độc lập.
