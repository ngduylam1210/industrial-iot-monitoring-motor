# Tài khoản và phân quyền — WEB-003

WEB-005: ứng dụng đổi tên **IoT Monitoring**, tại `/iot-monitoring/`; cookie vẫn
`Path=/` để bao phủ cả `/api/*`, HttpOnly, SameSite=Strict và Secure khi HTTPS.
Danh tính tài khoản/quyền bền trong SQLite; phiên ở RAM hết hiệu lực khi agent restart.
Mạng chập chờn giữ danh tính UI nhưng khóa thao tác đến khi xác minh lại; 401 đưa về Login.
Nhật ký POST không chứa mật khẩu được lưu bảng `audit`; Admin xem trong trang quản lý.
Supabase tùy chọn không xác thực người dùng và không nhận DB tài khoản.
Xem [Cloud và dữ liệu](CLOUD_DATA.md), [Internet/Named Tunnel](INTERNET.md).

Quy trình sao lưu/khôi phục DB tài khoản và dữ liệu đo:
[Hướng dẫn web và quản lý dữ liệu](../../../HUONG_DAN_WEB_VA_DU_LIEU.md).

Cập nhật theo yêu cầu chủ dự án: đã bỏ mô phỏng, Dashboard trước và thanh
chọn nguồn khỏi web. Bảng quản trị WEB-004 hiện trường `demo` có chú thích
là quyền kế thừa để tương thích DB; quyền này không mở màn hình hoặc lệnh
mô phỏng nào. Mô tả legacy/demo phía dưới là lịch sử.

Mọi màn hình thật, mô phỏng, dashboard trước và quản trị đều yêu cầu đăng
nhập. Không có tự đăng ký. Agent kiểm tra phiên và quyền trên từng API;
ẩn/khóa nút chỉ là lớp phản hồi trên giao diện. Firmware và ngoại vi giữ
nguyên. Bảo vệ điện/cảm biến, liên động đảo chiều và ACK tiếp tục theo WEB-001.

## Admin ban đầu và chạy ứng dụng

Cài mới, tài khoản bootstrap là **`admin` / `MotorAdmin!2026`**.
Đăng nhập đầu tiên bắt buộc đổi mật khẩu trước khi xem dữ liệu, quản trị
hoặc gửi lệnh. Sau đổi, đăng nhập lại bằng mật khẩu mới. Mật khẩu mặc định
không còn hiệu lực và không được đặt lại mỗi lần khởi động.

Từ gốc repository:

```powershell
.\current\tools\start_web.ps1
```

Mở `http://127.0.0.1:8765/`. Script build rồi chạy agent; không còn hỏi mã
truy cập chung. Chỉ một agent/collector giữ COM. Thêm `-PortName COM8` nếu
cần chọn đúng bo. `-Lan` và `-SecureCookie` giữ chức năng trước; xem tài liệu
triển khai. Đổi mật khẩu bootstrap trên loopback trước khi mở LAN/Internet.

`start_web.ps1` được lưu UTF-8 **có BOM** để Windows PowerShell 5.1 đọc đúng
tiếng Việt. Khi chỉnh file, giữ mã hóa này; đổi sang UTF-8 không BOM có thể
khiến thông báo bị hiểu thành lệnh và agent không khởi động.

Để đặt thông tin Admin riêng trước lần khởi tạo đầu:

```powershell
Copy-Item -LiteralPath .env.example -Destination .env
```

Sửa `MOTOR_ADMIN_USER`, `MOTOR_ADMIN_PASSWORD` trong `.env` (mật khẩu 12–128
ký tự). `start_web.ps1` đọc ba biến được cho phép ở file này, không thực thi
nội dung file. Biến môi trường đã đặt ở shell được ưu tiên. Đường dẫn DB
tùy chọn bằng `MOTOR_AUTH_DB`. Chạy trực tiếp `motor_agent.py` cần đặt biến
môi trường ở shell vì Python không tự đọc `.env`.

DB mặc định: `current/.local/motor-auth.sqlite3`, đã bỏ qua Git. Chỉ lưu
salt ngẫu nhiên và băm PBKDF2-HMAC-SHA256 600.000 vòng; không lưu mật khẩu
thuần. Cấu hình môi trường chỉ dùng để bootstrap khi DB chưa có tài khoản.
Sao lưu DB vào nơi riêng và giới hạn quyền file ở hệ điều hành khi triển khai.
Không đưa DB, `.env` hoặc mật khẩu vào `VITE_*`/bundle/public.

## Cấp tài khoản và chỉnh quyền

Đăng nhập Admin, mở **Tài khoản → Quản lý tài khoản** hoặc mở `/?admin=1`.
Menu Tài khoản gom thông tin người dùng, đổi mật khẩu và đăng xuất trong
một dialog; Escape hoặc nút Đóng sẽ đóng và trả focus về nút mở. Điện
thoại dùng sheet ở đáy, có vùng an toàn và cuộn khi nội dung dài.

1. Nhập tên và mật khẩu tạm, chọn vai trò Admin chỉ khi cần toàn quyền.
   Tài khoản vận hành mới mặc định chỉ được xem dữ liệu.
2. Tại thẻ của từng người dùng, bật/tắt các quyền và nhấn **Lưu tài khoản**.
3. Để reset mật khẩu, nhập mật khẩu tạm mới ở thẻ đó rồi lưu. Các phiên
   của người dùng bị thu hồi. Mọi tài khoản được cấp/reset mật khẩu tạm
   phải đổi đúng một lần ở lần đăng nhập tiếp theo, trước khi xem dữ liệu
   hoặc gửi lệnh. Người dùng vẫn phải nhập đúng mật khẩu tạm Admin đã cấp.
4. Bỏ chọn **Tài khoản hoạt động** để khóa tài khoản và thu hồi phiên.
   Không thể khóa Admin hoạt động cuối cùng. Vai trò Admin không có chức
   năng tự nâng quyền hoặc thay đổi qua API người dùng thông thường.

Mặc định **chỉ Admin được tự đổi mật khẩu sau đăng nhập**. Muốn cho tài khoản
thường tự đổi, Admin vào thẻ tài khoản, bật **Cho phép tự đổi mật khẩu** rồi
nhấn **Lưu tài khoản**. Quyền này mặc định tắt. Thu hồi quyền sẽ khóa nút
trong menu và đóng form đang mở; API trả 403 nếu cố tự đổi về sau.
Người dùng được cấp quyền vẫn phải nhập mật khẩu hiện tại. Người quên mật
khẩu cần Admin reset. Đổi mật khẩu thu hồi tất cả phiên của tài khoản đó.
Ngoại lệ duy nhất là lần đổi mật khẩu tạm bắt buộc do Admin cấp/reset.
Sau lần đó, tài khoản thường không được tự đổi thêm nếu thiếu quyền.
Chính sách này cập nhật theo yêu cầu WEB-004, thay cơ chế miễn đổi lần đầu
cho user thường trước đây; không tự reset các tài khoản đang ổn định.
Nên cấp một Admin dự phòng riêng; không xóa DB để reset một người dùng vì
việc đó làm mất toàn bộ tài khoản/quyền và tạo lại bootstrap.

| Quyền | Tác dụng |
|---|---|
| `telemetry` | Xem V/I/P/RPM, biểu đồ, trạng thái và ML qua API live |
| `start` | Gửi RUN; chỉ cấp kèm `stop` |
| `stop` | Gửi HALT; vẫn cần kết nối/control capability hợp lệ |
| `pwm` | Đặt duty PWM, gồm 0% dừng |
| `direction`, `ml` | Quyền cũ chỉ giữ tương thích dữ liệu tài khoản; P0-011 đã bỏ checkbox và API điều khiển tương ứng, kể cả Admin |
| `reset_pc` | Xóa bộ đếm cảnh báo trên PC; không reset lỗi STM32 |
| `export` | Hiện chức năng xuất CSV trên trình duyệt |
| `change_password` | Admin cho phép tài khoản thường tự đổi mật khẩu của mình |
| `demo` | Quyền kế thừa có chú thích; không có màn hình mô phỏng trong web hiện tại |
| Vai trò Admin | Quản lý tài khoản, reset mật khẩu, đầy đủ quyền tính năng |

Quyền xem cung cấp dữ liệu thô cho trình duyệt; người được xem vẫn có thể
tự lưu dữ liệu bằng công cụ ngoài UI. `export` chỉ điều khiển tiện ích CSV,
không phải cơ chế ngăn sao chép dữ liệu đã được phép xem.

Các lệnh điều khiển vẫn cần trạng thái từ bo; cấp quyền không bỏ qua lỗi,
retry hoặc firmware cũ. Người không có quyền xem sẽ thấy thông báo liên hệ
Admin thay dashboard; nên cấp `telemetry` cùng các quyền vận hành cần thiết.
Dashboard trước chỉ dành cho Admin. Demo giữ chức năng mô phỏng cũ nhưng
chỉ dùng mock; WebSocket đề xuất trước đây bị khóa ở cổng giao diện này vì
chưa có máy chủ WebSocket thực hiện cơ chế tài khoản mới.

**Không có API chỉnh ngưỡng bảo vệ, hiệu chuẩn INA219, reset lỗi STM32,
chỉnh chân/timer hoặc cấu hình hệ thống phần cứng.** Các chức năng đó không
được đưa thành checkbox quyền giả hoặc lệnh mới. PB12/PB13 giữ vai trò cũ.

## Phiên, API và thu hồi quyền

Phiên dùng token ngẫu nhiên riêng, chỉ giữ băm token trong RAM agent,
cookie HttpOnly/SameSite=Strict, thời hạn tuyệt đối 8 giờ. Dùng `Secure`
cookie khi chạy HTTPS. Khởi động lại agent thu hồi mọi phiên. Tối đa tám
phiên/tài khoản. Sau 10 lần sai cùng địa chỉ trong một phút, đăng nhập trả
429; sau cửa sổ giới hạn có thể thử lại. Không tự gửi lại lệnh điều khiển.

Các POST yêu cầu `X-Motor-Agent: 1`; không bật CORS. API trả 401 nếu chưa
đăng nhập/phiên hết hạn, 403 nếu thiếu quyền hoặc phải đổi mật khẩu.
Không có chế độ API loopback không xác thực nữa. Luồng serial/ML độc lập
vẫn giữ hành vi đã có; đăng xuất hoặc thu hồi quyền không tự dừng motor.
Lệnh đã tới firmware không thể được thu hồi bằng thay quyền trên PC.

| Endpoint | Điều kiện |
|---|---|
| `POST /api/auth/login` | Username/password; `/api/motor/login` là alias cùng cơ chế mới |
| `GET /api/auth/session` | Phiên hợp lệ; cho biết cả yêu cầu đổi mật khẩu |
| `POST /api/auth/password` | Admin hoặc `change_password`, mật khẩu hiện tại; thu hồi phiên sau đổi |
| `POST /api/auth/logout` | Hủy phiên cookie hiện tại |
| `GET /api/admin/users` | Admin đã đổi mật khẩu |
| `POST /api/admin/users` | Admin cấp tài khoản mới |
| `POST /api/admin/user` | Admin đổi quyền, khóa hoặc reset mật khẩu |
| `GET /api/motor/live` | `telemetry` |
| `POST /api/motor/command` | Tùy lệnh: `start`, `stop`, `pwm`, `direction` |
| `POST /api/motor/reset-alarm` | `reset_pc`; phản hồi `{ok:true}`, không kèm telemetry |

Backend kiểm tra quyền trước khi xếp lệnh. Worker kiểm tra lại phiên/quyền
ngay trước khi ghi USB; nếu quyền/phiên đã thu hồi, lệnh chưa gửi bị hủy.
Giao diện đồng bộ phiên/quyền khoảng hai giây một lần và khóa nút tương ứng.

## Kiểm thử và phần cần làm tại thiết bị

```powershell
python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_motor_auth.py current/STM32_Project/scripts/tests/test_motor_web.py current/STM32_Project/scripts/tests/test_motor_agent.py --basetemp=current/dashboard/.verification/pytest-auth-final
Push-Location current/dashboard
npm.cmd run build
npm.cmd run test:e2e
Pop-Location
```

Kiểm thử Python dùng DB riêng và HTTP/USB giả; kiểm thử trình duyệt dùng
fixture API. Cần xác nhận quyền với tài khoản thật trên phiên live sau khi
cắm USB/nạp firmware có ACK, kiểm tra dây DIR PB0 và dung lượng Flash như
WEB-001. Thử người chỉ xem, tài khoản vận hành và thu hồi quyền trước khi
nghiệm thu. Không đổi ngưỡng hay đóng các P0 còn mở bởi việc thêm xác thực.
