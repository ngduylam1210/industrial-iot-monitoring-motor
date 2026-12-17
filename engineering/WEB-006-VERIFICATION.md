# WEB-006 — Bỏ nhãn phụ, khôi phục sáng/tối

Yêu cầu chủ dự án: bỏ motor/INA219, KHÔNG GIAN THIẾT BỊ và thêm lại nút sáng/tối.
Đã đọc trạng thái/backlog/Sprint và ADR liên quan. Tiêu chí: header gọn, nút nổi
đổi bảng màu, lưu qua reload, dùng chung Login/dashboard/Admin, không tràn mobile.

Header hiện hành chỉ giữ IoT Monitoring; bỏ nhãn phụ STM32 · INA219. Dashboard
không dựng component legacy. Không xóa tên cảm biến trong thông số/lỗi kỹ thuật.
ThemeProvider dùng chung, localStorage iot-monitoring-theme; đọc sớm trong HTML.
Nút mặt trời/mặt trăng có nhãn tiếng Việt, focus/touch và trạng thái pressed.
Hai chế độ đồng màu, màu đường biểu đồ được điều chỉnh tương phản theo nền,
giữ nút 3D và mobile bottom nav. Không thay xác thực, API, lệnh hoặc firmware.

Ngày 2026-12-14:

- Production build PASS, 1.989 modules.
- Toàn suite Chrome: **34 PASS**, 48,4 giây; gồm auth, ACK, offline, menu, nút 3D,
  mobile và ba ca theme 320/390/1440 px (không tràn, giữ lựa chọn sau reload).
- Sau thêm ca dùng chung Login/Admin: chạy `npm.cmd run test:e2e -- theme.spec.ts`,
  **4 PASS**, 13,4 giây. Kiểm tra dialog nền sáng, hit target ≥44 px và offline vẫn khóa lệnh.
- Không chạy lại Python vì không thay backend/firmware. Không mở COM hoặc restart
  agent thật. Các P0 phần cứng giữ nguyên. Chưa tạo Git commit.

Trạng thái VERIFIED_SOFTWARE_PENDING_GIT. Commit đề xuất:
`WEB-006: restore persistent light/dark toggle and simplify dashboard branding`.
Người dùng khởi động lại web khi motor đã dừng an toàn, mở /iot-monitoring/ và
Ctrl+F5 nếu trình duyệt còn hiện giao diện cũ.
