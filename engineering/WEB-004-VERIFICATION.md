# WEB-004 — Dark solid, nút nổi và Account Menu

Trạng thái: **VERIFIED_SOFTWARE_PENDING_BENCH_AND_GIT**.

## Audit và phạm vi

Đã đọc AGENTS, skill task-execution, state/backlog/sprint, quyết định kỹ
thuật, hướng dẫn tài khoản/triển khai và mã dashboard/agent/auth/kiểm thử;
xem lại ảnh `current/designs/templates/ui-ux.jpg`. Dùng bố cục thẻ bo tròn
và điều hướng gọn của ảnh; bảng màu tối đồng màu theo yêu cầu mới thay màu
kem trước đó. Giữ các thay đổi sẵn có trong workspace.

Không đổi chân, timer, hiệu chuẩn INA219, RPM, model, lệnh firmware hoặc
trạng thái nghiệm thu P0. Luồng `CSV → agent → REST → UI`, ACK cho các lệnh
điều khiển, kiểm tra quyền trước queue/trước USB, liên động, reset PC và Q
giữ như cũ. Không khôi phục trang demo/legacy đã bỏ.

## Giao diện

- Dashboard, Login, form đổi mật khẩu bắt buộc và Admin dùng nền tối
  charcoal/slate đồng màu. Không dùng chuyển sáng/tối; bỏ gradient nền,
  bóng mờ/glow, bộ lọc blur/drop-shadow và gradient của SVG motor đang hiển thị.
- Nút nổi dùng highlight 1 px và bóng đáy cạnh cứng, blur bằng 0. Tab/nav,
  nút tài khoản, hành động trong dialog, summary, Login và Admin dùng chung
  hiệu ứng. Nhấn xuống 3 px, active khác trạng thái nghỉ, disabled mất bóng,
  focus bàn phím rõ. PWM/chiều/đèn chạy vẫn lấy từ readback, không dự đoán.
- Màu biểu đồ được tăng độ sáng để đọc trên nền tối, bốn kênh vẫn có đơn
  vị riêng. V/I/P/RPM và lỗi thiếu mẫu giữ nguyên ý nghĩa.
- Một nút **Tài khoản** thay thanh tài khoản tách rời: thông tin, đổi mật
  khẩu, đăng xuất và liên kết Admin quản lý user/quyền. Dùng dialog native,
  desktop góc phải, mobile sheet có safe-area/scroll. Hỗ trợ Escape, nút
  đóng, trả focus, Tab/Shift+Tab và tự đóng form đổi mật khẩu khi mất quyền.
- Menu vẫn cho đăng xuất ở màn hình đổi mật khẩu bắt buộc; không mở quản
  trị trước khi hoàn tất mật khẩu tạm. Nút đổi mật khẩu trong menu bị khóa
  khi user không có quyền, kèm hướng dẫn liên hệ Admin.
- Giữ nav đáy mobile và touch target từ 44 px; trạng thái USB/COM được
  đưa vào hàng trạng thái gọn khi header trên điện thoại ẩn badge cho vừa.

## Chính sách tài khoản

Theo yêu cầu mới, mọi tài khoản vừa được cấp hoặc Admin reset phải đổi mật
khẩu tạm một lần trước khi xem dữ liệu/điều khiển. Phải nhập đúng mật khẩu
hiện tại; sau đổi, mọi phiên của user bị thu hồi. Cờ tạm chỉ cho phép đúng
lần đổi bắt buộc, không tự cấp quyền `change_password` lâu dài. Sau đó
user thường cần quyền này để tự đổi thêm; Admin luôn có quyền. Không có
reset hàng loạt hoặc đổi mật khẩu trực tiếp trong DB thật của người dùng.

Policy mới thay phần miễn đổi mật khẩu tạm cho user thường trước WEB-004;
không thay API cấp tài khoản/khóa/quyền và không có đăng ký công khai.
Admin thấy các quyền telemetry/start/stop/pwm/direction/reset_pc/export/
change_password và `demo` có chú thích kế thừa. `demo` không mở màn hình
hoặc lệnh nào; không thêm hiệu chuẩn/đổi ngưỡng chưa có trong firmware.

## Kiểm chứng

| Kiểm tra | Kết quả |
|---|---|
| TypeScript và Vite production build | PASS |
| Python agent/web/auth/public guard | **34 PASS**, 53,54 giây; một cảnh báo pytz có trước |
| Toàn bộ Chrome sau hoàn thiện menu/focus | **29 PASS**, 53,5 giây |
| Kiểm tra lại Account Menu và hover sau bỏ kiểu bóng mờ cũ | **5 PASS**, 5,8 giây |
| Các kích thước desktop/mobile | 1440/1280/1024/768/390/320 px, không tràn ngang |
| Cảm ứng và footer không bị nav che | 320×740, 390×844, 844×390 PASS |
| Mật khẩu tạm của Admin và người dùng thường | Đều buộc đổi trước telemetry, thu hồi phiên sau đổi |
| CSS đang hiển thị | Không background gradient/blur; SVG không gradient; nút có bóng cạnh cứng cả khi hover |
| Đọc ảnh UI desktop, menu 320 px và Login 320 px | Đã kiểm tra |
| Tương tác COM, RUN/HALT trên thiết bị thật hoặc nạp firmware | CHƯA THỰC HIỆN trong WEB-004 |

Lần kiểm tra bàn phím phát hiện vòng Shift+Tab native chưa đáp ứng phép
kiểm tra; đã bổ sung vòng focus rõ ràng và kiểm tra lại. Kiểm tra cuối
cũng phát hiện kiểu hover cũ của nút primary có bóng blur; đã bỏ và kiểm
tra blur bằng 0. Không hạ yêu cầu để bỏ qua các lỗi này.

Browser dùng fixture API; Python dùng DB thử và HTTP/USB giả. Ảnh sinh trong
`current/dashboard/test-results/`, không phải số đo hoặc phiên bo thật:
`monitor-1440-dark.png`, `monitor-390-dark.png`, `account-menu-320.png`,
`login-dark-320.png`, `auth-admin-mobile.png`.

## Chạy và bàn giao

Từ gốc repository, dùng lệnh đang có:

```powershell
.\current\tools\start_web.ps1
# Hoặc truy cập Internet:
.\current\tools\start_web.ps1 -Internet
```

Nếu agent đang chạy cần dừng phiên vận hành đúng quy trình rồi khởi động
lại để nạp policy mật khẩu Python mới. Dùng `stop_internet.ps1` cho phiên
nền, sau đó chạy lại `-Internet`; URL Quick Tunnel có thể thay đổi. Tải lại
trang bằng Ctrl+F5. Không xóa DB/log để cập nhật UI. Chưa kiểm chứng phiên
HTTPS/bo thật sau thay đổi này; nghiệm thu điều khiển vật lý vẫn cần bàn thử.

```powershell
python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_motor_auth.py current/STM32_Project/scripts/tests/test_motor_web.py current/STM32_Project/scripts/tests/test_motor_agent.py current/STM32_Project/scripts/tests/test_public_web.py --basetemp=current/dashboard/.verification/pytest-dark-menu
Push-Location current/dashboard
npm.cmd run build
npm.cmd run test:e2e
Pop-Location
```

Các P0 và truy vết Git vẫn mở; không đánh dấu Done. Commit đề xuất:
`WEB-004: giao diện tối đồng màu, nút nổi và menu tài khoản gọn`.
