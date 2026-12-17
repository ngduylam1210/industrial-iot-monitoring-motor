# WEB-007 — Minh họa động cơ quay rõ hơn

Ngày 2026-12-14, theo yêu cầu chủ dự án thay hình GA25-370 bằng động cơ quay dễ
quan sát. Đã đối chiếu trạng thái/backlog/Sprint/ADR và đường render hiện hành.
Không thay loại motor thật, thông số đo, API hoặc firmware.

Tiêu chí: rotor lớn có dấu chiều, thân đứng yên; chạy theo trạng thái còn mới,
không suy đoán motor dừng khi mất USB; sáng/tối/mobile/reduced-motion hoạt động.

MotorAnimation.tsx dùng SVG đồng màu: thân motor và chân đế cố định, rotor bốn
cánh và một dấu màu quay 1,6 giây/vòng minh họa. Đây không phải phép đo RPM hay
bản vẽ kết cấu GA25-370. Tên thiết bị GA25-370 giữ đúng cấu hình phần cứng.
Chỉ animate khi Connected, control_supported=true (trạng thái còn mới) và
motor_running=true; đảo chiều theo direction. Nếu thiếu đồng bộ thì dừng animation
và ghi chưa xác nhận chuyển động. Khi người dùng yêu cầu reduced-motion, hình tĩnh
nhưng nhãn trạng thái vẫn đúng. Không phát lệnh hoặc tự chạy thiết bị từ hình vẽ.

Kiểm chứng:

- `npm.cmd run build`: PASS, 1.980 modules.
- `npm.cmd run test:e2e -- motor-animation.spec.ts monitor.spec.ts account-menu.spec.ts`:
  **22 PASS**, 34,6 giây. Kiểm tra computed transform thay đổi qua nhiều frame,
  reverse, paused khi state quá hạn/mất USB, reduced-motion, sáng/tối và mobile 320 px;
  đồng thời kiểm tra lại các nút, menu, quyền, CSV, offline và responsive.
- Đã mở và xem ảnh `current/dashboard/test-results/motor-animation-light.png`:
  rotor lớn, nhãn đọc được, không tràn mobile. Ảnh trong thư mục kiểm thử được bỏ qua Git.
- Không thay backend nên không chạy lại Python; không mở USB/khởi động lại agent thực.
  Các P0 và nghiệm thu bàn thử giữ nguyên; chưa tạo Git commit.

Trạng thái VERIFIED_SOFTWARE_PENDING_GIT. Commit đề xuất:
`WEB-007: add clear state-driven motor rotor animation`.
