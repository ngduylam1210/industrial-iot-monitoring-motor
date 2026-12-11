# Risk Register

| ID | Risk | Impact | Probability | Mitigation | Status |
|---|---|---|---|---|---|
| R-001 | PWM actually 1 kHz instead of 20 kHz | High | High | Verify RCC/APB/TIM2 and measure | OPEN |
| R-002 | Encoder mode/CPR mismatch | High | High | Verify datasheet + TIM3 config + measured counts | OPEN |
| R-003 | INA219 calibration mismatch | High | Medium | Recompute from Rshunt/Current_LSB and compare to reference | OPEN |
| R-004 | INA219 failure represented as zero | High | Medium | Add sensor fault state | OPEN |
| R-005 | Protection threshold exceeds practical driver/motor limit | High | Medium | verify motor + DRV8871 + RILIM + PSU | OPEN |
| R-006 | LCD or blocking delay disturbs sampling | Medium | Medium | measure loop jitter; separate display update | OPEN |
| R-007 | Dashboard UI-001: TypeScript và kiểm thử lõi đã PASS sau di chuyển; Vite build bị spawn EPERM, chưa có kiểm thử trình duyệt | Medium | High | Chạy build/Playwright trong môi trường cho phép esbuild tạo tiến trình; xem current/dashboard/docs/VERIFICATION.md | OPEN |
| R-008 | Nhầm START/STOP ghi dữ liệu với lệnh cơ cấu chấp hành khi tích hợp dashboard | High | Medium | Xác minh giao thức motor riêng, ACK và ưu tiên dừng; xem dashboard/docs/API.md | OPEN |
| R-009 | Driver trả -1.0 A khi đọc dòng lỗi nhưng Read_INA219 kiểm tra i_a < -10.0 A; có thể lọt lỗi đọc dòng riêng | High | High | Tạo thay đổi P0 riêng để thống nhất trạng thái lỗi và kiểm thử mất cảm biến; ORG-001 không thay firmware | OPEN |
| R-010 | CDC cần phân biệt START và STOP ghi telemetry từ công cụ cũ | High | High | P1-004 phân tích lệnh theo dòng. STOP tắt stream và giữ khóa lỗi. Kiểm chứng trên bo vẫn chờ. | VERIFY_REQUIRED |
| R-011 | Model lưu bởi scikit-learn 1.9.1 trong khi môi trường kiểm tra là 1.9.0; có cảnh báo khi nạp V2 | Medium | High | Ghi môi trường tái lập và kiểm tra tương thích riêng; không tự retrain hoặc ghi đè model | OPEN |
| R-012 | Root chưa là Git repository nên chưa có commit truy vết ORG-001 | Medium | High | Giữ manifest, hash, log và trạng thái VERIFIED_PENDING_GIT; chưa đánh dấu Done theo DoD | OPEN |
| R-013 | DATA-001 chỉ có các đoạn thời gian cùng phiên; chưa kiểm chứng phiên độc lập, nguồn thực nghiệm XLSX và nhãn kế thừa | High | High | Giữ nguồn/dòng/hash, embargo 5 s, công bố giới hạn; thu thêm phiên độc lập trước nghiệm thu ML | OPEN |
| R-014 | Giảm tỷ lệ anomaly hoặc đổi ngưỡng có thể che mất recall và gây hiểu nhầm cải thiện do dữ liệu | High | High | So sánh V4/V5 trên cùng test, giữ mọi ngưỡng và legacy stress test; báo recall từng loại lỗi, sự kiện, PR-AUC và FPR | OPEN |
