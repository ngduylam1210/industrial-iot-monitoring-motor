# WEB-003 — Tài khoản đóng và phân quyền theo tính năng

Ngày: 2026-12-14. Trạng thái: **VERIFIED_SOFTWARE_PENDING_BENCH_AND_GIT**.
Phần mềm đã kiểm tra; không đánh dấu Done phần cứng hoặc truy vết Git.

## Quyền tự đổi mật khẩu theo yêu cầu chủ dự án

Chỉ Admin được tự đổi mật khẩu mặc định. Thêm `change_password` vào quyền
Admin có thể cấp/thu hồi cho tài khoản thường; kiểm tra trong phương thức
backend `change_password`, không chỉ ẩn nút. Thiếu quyền trả 403. UI không
hiện nút và đóng form nếu quyền bị thu hồi. Admin vẫn reset được mọi user.
Tài khoản thường không được cấp quyền dùng mật khẩu Admin đặt, không bị
buộc đổi lần đầu/reset; cờ tạm cũ trong DB chỉ có hiệu lực khi có quyền.

Kiểm chứng: **29 kiểm thử Python PASS** (15,12 giây), gồm HTTP bypass bị
từ chối, cấp quyền cho đổi được, thu hồi chặn lại, cờ DB cũ không gây kẹt
đăng nhập và phiên bị thu hồi sau đổi; **5 kiểm thử auth Chrome PASS**
(11,5 giây), gồm nút ẩn/hiện, thu hồi đóng form và checkbox Admin lưu quyền.
TypeScript/Vite production build PASS. Không đổi schema DB hoặc firmware.
Cần khởi động lại agent để nạp chính sách Python mới và tải lại trình duyệt.

## Sửa script khởi động trên Windows PowerShell 5.1

Chủ dự án chạy `start_web.ps1`: build PASS nhưng dòng thông báo tiếng Việt
bị đọc sai và phần sau dấu `;` thành lệnh `báº¯t`, khiến agent chưa khởi động.
Nguyên nhân xác nhận: file UTF-8 không có BOM, Windows PowerShell 5.1 đọc
theo bảng mã ANSI; byte của chữ tiếng Việt có thể thành dấu nháy thông minh.
Kiểm tra Parser trước đây chưa đủ để chứng minh script thực thi đúng.

Đã lưu lại `current/tools/start_web.ps1` bằng UTF-8 có BOM (`EF-BB-BF`),
giữ nguyên nội dung và hành vi. Kiểm tra thực thi bằng
`powershell.exe -NoProfile -NonInteractive -File current/dashboard/.verification/verify-web-launcher.ps1`
trên PowerShell **5.1.26100.10248**: PASS. Harness thay `npm.cmd` và `python`
bằng stub, xác nhận đúng một lần build/một lần gọi agent, toàn bộ câu tiếng
Việt được giữ nguyên, các tham số LAN/SecureCookie/port đúng và thư mục
làm việc được khôi phục. Không build lại frontend, mở COM hoặc chạy motor.
Harness sinh trong `.verification/`, bỏ qua Git; không tuyên bố đã chạy
agent thật từ phép thử này. Khi sửa script tiếp theo cần giữ UTF-8 có BOM.

## Phạm vi và audit

Đã kiểm tra lại AGENTS, skill task-execution, project_state/backlog/sprint,
quyết định/rủi ro, mã agent/web, dashboard/giao thức API và script khởi động;
xem lại `current/designs/templates/ui-ux.jpg`. Dùng kết quả đối chiếu
firmware/INA219/encoder/CDC của WEB-001/002. Giữ các thay đổi chưa commit
trong repository, không chỉnh firmware, pin, timer, hiệu chuẩn hay model.

Cơ chế cũ: một token chung, API loopback có thể không xác thực. Cơ chế mới:
username/password do Admin cấp, mọi API cần phiên/quyền và cổng đăng nhập
bao phủ cả màn hình mới, legacy, demo và quản trị. Không có đăng ký công khai.

## Triển khai

- `motor_auth.py`: SQLite chuẩn Python, salt 16 byte, PBKDF2-HMAC-SHA256
  600.000 vòng; mặc định `current/.local/motor-auth.sqlite3` bỏ qua Git.
  Không lưu mật khẩu thuần. Bootstrap `admin / MotorAdmin!2026`, buộc đổi
  trước mọi tính năng; môi trường cấu hình riêng khi DB chưa có tài khoản.
- Token phiên ngẫu nhiên riêng, chỉ giữ SHA-256 của token trong RAM;
  cookie HttpOnly/SameSite=Strict, tùy chọn Secure, hạn tuyệt đối 8 giờ.
  Tối đa tám phiên mỗi tài khoản; restart, logout, đổi/reset mật khẩu hoặc
  khóa tài khoản thu hồi phiên theo phạm vi tương ứng. Hạn chế đăng nhập
  sau 10 lần sai/IP trong 60 giây. Không cho khóa Admin hoạt động cuối cùng.
- Admin tạo user/Admin, đặt mật khẩu tạm, bật/tắt quyền và khóa tài khoản.
  Các quyền: telemetry/start/stop/pwm/direction/reset_pc/export/demo.
  `start` cần kèm `stop`. Chỉ reset PC hiện có; không có checkbox giả cho
  hiệu chuẩn/đổi ngưỡng/chỉnh cấu hình phần cứng chưa có giao thức hỗ trợ.
- API kiểm tra quyền trước queue. Worker kiểm tra lại trước ghi USB để
  hủy lệnh chưa gửi khi quyền/phiên đã thu hồi. Lệnh đã gửi không thể được
  thu hồi bằng cập nhật tài khoản. ACK, interlock và bảo vệ cũ giữ nguyên.
- Frontend khóa/hướng dẫn liên hệ Admin; đồng bộ quyền khoảng hai giây.
  Cổng legacy chỉ dành Admin, demo chỉ dùng mock có quyền. WebSocket đề xuất
  trước đây không được bật qua cổng này nếu chưa có máy chủ cùng xác thực.
- Mật khẩu cá nhân đổi bằng mật khẩu hiện tại; Admin reset bằng mật khẩu
  tạm và buộc đổi. Chặn phản hồi phiên cũ ghi đè trạng thái sau logout/đổi
  mật khẩu bằng số thế hệ yêu cầu và vô hiệu phiên trên UI ngay khi thành công.
- Giữ nút nổi 3D, touch target, safe-area và mobile bottom navigation.
  Có trang quản trị responsive dùng cùng ngôn ngữ thiết kế; đã xem ảnh mobile.
- `reset-alarm` chỉ trả `{ok:true}`, tránh lộ snapshot cho user không có
  quyền xem. Quyền export chỉ là tiện ích UI: người được xem dữ liệu vẫn
  có thể lưu dữ liệu đã nhận; không tuyên bố chống sao chép.

## Bằng chứng

| Kiểm tra | Kết quả |
|---|---|
| `test_motor_agent.py`, `test_motor_web.py`, `test_motor_auth.py` | **28 PASS**, 15,02 giây; một cảnh báo pytz đã có |
| Toàn bộ `npm.cmd run test:e2e` | **34 PASS**, Chrome, khoảng 1,1 phút |
| Sau sửa race phiên cũ: `test:e2e -- auth.spec.ts` | **4 PASS**, 7,1 giây |
| `node --test --test-isolation=none tests/core.test.ts` | **15 PASS** |
| `npm.cmd run build` gồm TypeScript | PASS |
| PowerShell Parser cho `current/tools/start_web.ps1` | PASS |
| PyYAML state/backlog và diff-check phạm vi thay đổi | PASS |
| Nạp bo, mở COM hoặc phiên phần cứng thật | CHƯA THỰC HIỆN |
| URL Internet hoặc chứng nhận an toàn | CHƯA THỰC HIỆN |

Python kiểm tra: bootstrap/đổi mật khẩu bắt buộc, hash không chứa mật khẩu
thuần trong DB, persistence không reset bootstrap, session hết hạn/thu hồi,
khóa tài khoản, reset bắt buộc đổi lại, rate limit, không khóa Admin cuối,
quyền bất hợp lệ, HTTP 401/403, user không nâng quyền, không có lệnh trái
quyền vào queue, lệnh đã queue nhưng bị thu hồi không ghi USB, cookie/CSRF,
static traversal và các kiểm thử điều khiển trước đây.

Chrome kiểm tra: chưa đăng nhập chỉ thấy Login trên bốn màn hình, không gọi
live API; buộc đổi mật khẩu trước telemetry; readonly khóa RUN/HALT/PWM/
chiều/reset/CSV; thu hồi quyền xem ẩn dashboard; Admin tạo user, chỉnh quyền
và mật khẩu tạm trên mobile. Các kiểm thử cũ về ACK, HALT ưu tiên, dữ liệu
cũ/cảm biến, sáu kích thước sáng/tối và cảm ứng dọc/ngang đều đạt.

Các lỗi phát hiện và sửa được giữ rõ: HTTP POST bị từ chối trước đọc body
có thể reset kết nối trên Windows — hiện đọc/giới hạn JSON một lần; locator
theme cần phân biệt vùng tài khoản với dashboard; fixture xác thực cần
auto-fixture riêng cho từng test thay vì hook bị cache giữa tệp. Sửa root
scroll-behavior khi giảm chuyển động để kiểm tra nhấn nút ổn định. Không
hạ tiêu chí kiểm thử để bỏ qua lỗi. API/USB trong test là giả, không phải bo.

Ảnh đã xem: `current/dashboard/test-results/auth-admin-mobile.png` (sinh tự
động, không commit). Không đưa DB hoặc mật khẩu cá nhân vào Git. Hướng dẫn:
[AUTHENTICATION.md](../current/dashboard/docs/AUTHENTICATION.md).

## Bàn giao

Chạy script khởi động, đổi mật khẩu bootstrap trên loopback, tạo tài khoản
chỉ xem/vận hành để kiểm tra quyền. Sau khi xác minh dây DIR PB0, Flash và
nạp firmware hỗ trợ ACK theo WEB-001, cắm USB/nguồn, kiểm tra live/điều khiển
và thu hồi quyền trên bàn thử. Ghi đo thực vào TEST_LOG trước nghiệm thu.
Các P0 về đo/sentinel INA219, Flash/linker, giới hạn động cơ/retry vẫn mở.
Đăng xuất hoặc đóng tab không tự dừng motor khi agent vẫn gửi Q.

Truy vết Git chưa hoàn tất vì repository chứa nhiều thay đổi của các hạng
mục trước; không tự gộp chúng thành một commit. Commit đề xuất:
`WEB-003: thêm tài khoản Admin cấp và phân quyền trước khi ghi USB`.
