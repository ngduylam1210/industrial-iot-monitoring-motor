# Dashboard giám sát mới — WEB-002

Thiết kế hiện hành WEB-004: nền tối charcoal/slate đồng màu, viền rõ,
không gradient/blur/glow; tất cả nút có cạnh nổi và hành trình nhấn. Menu
Tài khoản gọn thay thanh thao tác tài khoản riêng. Mô tả màu kem/sáng-tối
phía dưới là hồ sơ thiết kế cũ, đã được thay theo yêu cầu chủ dự án.

Cập nhật giao diện gọn: chỉ dùng màn hình phần cứng và quản trị tài khoản;
đã bỏ tiêu đề giới thiệu lớn, thanh chọn nguồn, mô phỏng và Dashboard trước.
Các tham số `demo`/`legacy` không còn chọn giao diện riêng. Nội dung về
hai màn hình này phía dưới giữ làm lịch sử, không phải tính năng hiện hành.

WEB-003: đăng nhập hiện dùng username/password, không còn mã chung hoặc
API loopback không xác thực. Admin cài mới: `admin` / `MotorAdmin!2026`,
bắt buộc đổi mật khẩu. Xem [hướng dẫn tài khoản và phân quyền](AUTHENTICATION.md)
để chạy ứng dụng và cấp quyền; ghi chú mã chung bên dưới giữ làm lịch sử.

Giao diện mặc định ở `/`, dùng phong cách kem/xanh lá, chữ tiêu đề serif,
thẻ bo tròn và nhóm thao tác ngắn từ `current/designs/templates/ui-ux.jpg`.
Ảnh tham chiếu là ứng dụng chăm cây; dashboard chuyển ngôn ngữ thiết kế đó
sang giám sát động cơ, không thêm chỉ số hoặc chức năng không có trên bo.

## Nút nổi và thao tác trên điện thoại

Các nút của màn hình mới có mặt nổi với mép sáng, gờ đáy, bóng chiều sâu
và hành trình nhấn xuống 3 px khi giữ chuột/chạm. Trạng thái chọn PWM/chiều
dùng nền và viền riêng. Đèn trạng thái cạnh Chạy/Dừng và dòng trạng thái
động cơ lấy từ readback STM32; hiệu ứng nhấn hoặc ACK không tự bật đèn Chạy.
Nút đang chờ phản hồi có viền đứt; nút bị khóa mất bóng nổi và không nhận lệnh.
Tùy chọn giảm chuyển động bỏ chuyển tiếp, vẫn giữ phản hồi nhấn tĩnh.
Đây là mô phỏng cảm giác thị giác, không phát rung hoặc âm thanh.

Vùng chạm tối thiểu 44 × 44 px; Chạy/Dừng xếp riêng từng hàng với chiều cao
52 px trên điện thoại. Ở màn hình hẹp, năm mức PWM xếp ba cột để giữ đủ
diện tích chạm. Giao diện vẫn giữ số đo và giới hạn điều khiển thực tế.

Trên màn hình rộng, điều hướng nằm bên trái. Ở chiều rộng ≤ 760 px hoặc
thiết bị cảm ứng ≤ 1024 px (bao gồm điện thoại xoay ngang), cùng thanh điều
hướng chuyển xuống đáy cố định: Tổng quan, Điều khiển, Tín hiệu, Nhật ký.
Mục được chọn theo vùng nội dung khi cuộn; nhấn mục để đến vùng tương ứng.
Thanh chỉ điều hướng, không gửi lệnh vận hành. Mọi lệnh motor vẫn nằm
trong bảng điều khiển có ACK để tránh thao tác nhầm khi đổi mục.

CSS chừa khoảng cuối trang và dùng `env(safe-area-inset-*)`; viewport bật
`viewport-fit=cover` để tránh che nội dung bởi vùng home indicator/notch.
Đã kiểm tra bằng Chrome giả lập cảm ứng; cần xem thêm trên điện thoại thật
để xác nhận vùng an toàn riêng của Safari và thiết bị đang sử dụng.

## Chạy trên PC nối USB

Từ gốc repository, chuẩn bị thư viện nếu máy chưa có:

```powershell
python -m pip install -r requirements.txt
Push-Location current/dashboard
npm.cmd install
Pop-Location
```

Chạy bản web có đăng nhập:

```powershell
.\current\tools\start_web.ps1
```

Script build IoT Monitoring. Mở `http://127.0.0.1:8765/iot-monitoring/` và
đăng nhập tài khoản Admin cấp; cài mới `admin` / `MotorAdmin!2026`, bắt buộc đổi
mật khẩu tạm. Xem AUTHENTICATION.md và INTERNET.md. Chỉ một agent/collector
được giữ cổng COM. Agent tự tìm USB CDC VID:PID `0483:5740`; nếu có nhiều bo,
chọn đúng cổng với `-PortName COM8` (thay bằng cổng thực của bo).

Để phát triển giao diện, dùng hai cửa sổ PowerShell:

```powershell
# Cửa sổ 1, tại gốc repository
python -B current/STM32_Project/scripts/motor_agent.py

# Cửa sổ 2, tại gốc repository
Push-Location current/dashboard
npm.cmd run dev
```

Mở `http://127.0.0.1:18764/`. Vite chuyển tiếp `/api` đến agent loopback 8765.
Chế độ phát triển mặc định không yêu cầu đăng nhập nếu chưa đặt
`MOTOR_WEB_TOKEN`. Dùng `start_web.ps1 -Lan` cho LAN có xác thực; xem
[hướng dẫn triển khai](WEB_DEPLOYMENT.md) cho cấu hình LAN/HTTPS sẵn có.
Phiên triển khai này không xuất bản URL Internet.

## Các màn hình

| Đường dẫn | Chức năng |
|---|---|
| `/` | Giao diện mới, dữ liệu và điều khiển USB thật |
| `/?legacy=1` | Giao diện giám sát trước, giữ để đối chiếu |
| `/?demo=1` | Dashboard mô phỏng cũ với khởi động/dừng/tạo lỗi riêng |

Thanh chọn nguồn luôn hiển thị. Mất agent không tự chuyển sang mô phỏng.
Mô phỏng không mở COM và không gửi lệnh vận hành đến bo thật. Các chế độ
Tự động/Kiểm thử và tạo lỗi chỉ thuộc demo. Giao diện thật chỉ có lệnh
đã được firmware hỗ trợ. P0-011 chỉ cho quay thuận, PWM 0/75/100%, Chạy/Dừng.
Không có nút ML trên web; bật/tắt ML bằng PB13 tại bo.

## Luồng dữ liệu và lệnh

```text
Trình duyệt React → HTTP cùng origin → motor_agent.py / motor_web.py
                                             ↕ worker duy nhất giữ COM
                                       USB CDC ↔ STM32 ↔ DRV8871
                                                   ↑ INA219 / encoder
```

Đây là agent PC đã có từ WEB-001, không bổ sung backend độc lập, MQTT,
ESP32 hoặc thay đổi firmware V1 trong WEB-002.

| Thành phần giao diện | Nguồn và ý nghĩa |
|---|---|
| Điện áp | CSV `mV / 1000`, đơn vị V |
| Dòng điện | CSV `mA`, đơn vị mA |
| Công suất | CSV `mW / 1000`, đơn vị W |
| Tốc độ | CSV `rpm`, giữ dấu và giá trị gốc |
| Chạy/dừng, lỗi, PB13 | `@STATE v=1`, không suy đoán từ dòng/RPM |
| PWM đặt, PWM đầu ra, chiều, retry | Trường mở rộng `pwm/out/dir/retry` |
| Điểm ML, ngưỡng và thời gian bất thường | Model/registry đang dùng tại agent PC |

Giao diện đọc `GET /api/motor/live` tuần tự, nghỉ 350 ms sau mỗi phản hồi;
đây không phải chu kỳ lấy mẫu bo. Bo đo mỗi 100 ms. Yêu cầu HTTP quá
2,5 giây sẽ hết hạn và khóa điều khiển. Agent loại phép đo cũ sau 0,5 giây.
Chỉ hiển thị KPI khi kết nối là `Connected` và chất lượng là `OK`;
lỗi/thiếu dữ liệu hiển thị `—`, không thay thành số 0.

Biểu đồ dùng bốn thang riêng và cửa sổ 30/60 giây theo chênh lệch tick STM32
(có xử lý wrap uint32). Bộ đệm agent tăng từ 120 lên 600 mẫu, tương đương
xấp xỉ 60 giây ở 10 Hz. Reconnect bắt đầu phiên mới; không nối biểu đồ
hai phiên. Lịch sử cũ có thể vẫn hiển thị khi mất USB nhưng KPI đã vô hiệu.

Các nút gửi `POST /api/motor/command` với header `X-Motor-Agent: 1`:

```json
{"type":"pwm","value":75}
{"type":"run"}
{"type":"halt"}
```

Giữ nguyên giao thức WEB-001 `M<id> ...` và `@ACK id=... ok=...`.
Thông báo thành công yêu cầu HTTP thành công và `accepted:true`.
Nút không tự cập nhật PWM/chiều/chạy khi nhấn; readback chỉ lấy từ agent.
Một lệnh vận hành chờ tại một thời điểm; Dừng vẫn được phép ưu tiên
ngắt lệnh khác. Phản hồi cũ không ghi đè thông báo của lệnh Dừng mới hơn.
Hết hạn hoặc mất mạng là **kết quả chưa xác định**, không tự gửi lại RUN.

PWM 0% dừng; chọn 75% hoặc 100% khi đang dừng không tự chạy. Chỉ quay thuận;
không có nút đổi chiều và API từ chối lệnh chiều quay.
Lỗi/retry khóa lệnh vận hành, giữ Dừng khi đường điều khiển còn sẵn sàng.
Firmware không có capability mở rộng vẫn được giám sát và khóa điều khiển.

ML bật/tắt bằng PB13. P0-011 đã bỏ nút ML trên web và lệnh đổi chiều;
nạp bản Release và khởi động lại motor_agent để dùng phạm vi mới.
P0-012 khôi phục chấm điểm gốc ở mọi mức PWM khi ML ON: `NORMAL`/`ANOMALY`,
không còn trạng thái chưa hiệu chuẩn hoặc chờ ổn định. Các dòng ANOMALY và
kết luận hiện tại dùng chữ đỏ ở cả giao diện sáng/tối. Model/ngưỡng giữ nguyên;
hai giây xác nhận bất thường liên tục trước lệnh A vẫn được giữ.
`Reset cảnh báo PC` chỉ gọi
`POST /api/motor/reset-alarm`; không xóa lỗi bảo vệ STM32, không gửi RUN,
không tự gửi N. Reset bảo vệ thực hiện bằng PB12 tại bo theo quy trình cũ.

**Đóng tab hoặc mất mạng Internet không tự dừng động cơ khi agent vẫn gửi Q.**
Watchdog firmware hiện có dừng phiên RUN từ xa khi mất Q quá 3,5 giây.
Lệnh Dừng qua web không thay thế ngắt nguồn tại chỗ.

Nhật ký trình duyệt giữ 200 sự kiện: thay đổi trạng thái, yêu cầu điều khiển,
ACK và lỗi. Tab mẫu đo cho xem 100 dòng mới nhất và xuất toàn bộ bộ đệm
ra CSV với đơn vị gốc. Sự kiện chỉ tồn tại trong phiên trang; agent vẫn ghi
CSV giám sát ở `current/STM32_Project/reports/live_monitor/`.

## Kiểm tra phần mềm

```powershell
python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_motor_agent.py current/STM32_Project/scripts/tests/test_motor_web.py --basetemp=current/dashboard/.verification/pytest-monitor
Push-Location current/dashboard
node --test --test-isolation=none tests/core.test.ts
npm.cmd run build
npm.cmd run test:e2e
Pop-Location
```

Playwright dùng Chrome đã cài, chụp màn hình trong `test-results/`.
API giả lập trong kiểm thử trình duyệt không phải bằng chứng điều khiển bo.
Xem [biên bản WEB-002](../../../engineering/WEB-002-VERIFICATION.md).

## Phần chủ dự án cần làm trên bàn thử

1. Xác nhận dây DIR thực tế: mã nguồn dùng PB0, hồ sơ PA1 cũ có mâu thuẫn.
   Xác nhận MCU/Flash và dùng cấu hình Release phù hợp; Debug cũ vượt 64 KiB.
2. Build/nạp firmware có lệnh WEB-001 và ACK bằng công cụ STM32 sẵn có.
   WEB-002 không chỉnh chân, timer, hiệu chuẩn INA219 hoặc firmware.
3. Cắm USB và nguồn 12 V theo mạch hiện có, chọn đúng COM nếu cần.
4. Kiểm chứng từng PWM, chiều thuận/nghịch, PWM 0, Dừng khi retry,
   mất USB/Q, bảo vệ cảm biến/quá dòng/điện áp và reset PB12.
5. So V/I/RPM với thiết bị tham chiếu; ghi đo vào `engineering/TEST_LOG.md`.
   Sau đó mới nghiệm thu phần cứng. Các P0 hiện có vẫn mở.
# WEB-006 — Chuyển sáng/tối

Header chỉ giữ **IoT Monitoring**. Nút mặt trời/mặt trăng ở cạnh nút Tài khoản
chuyển giao diện sáng/tối và nhớ lựa chọn khi tải lại trang. Login và trang Admin
cũng có nút này, dùng chung lựa chọn. Cả hai chế độ giữ bề mặt đồng màu và nút nổi.
Các ghi chú “chỉ dark” bên trên là trạng thái trước yêu cầu WEB-006.
# WEB-007 — Minh họa động cơ đang quay

Hình thiết bị dùng thân motor cố định và rotor lớn có dấu màu để dễ quan sát chiều
quay. Animation hoạt động khi USB Connected, trạng thái điều khiển firmware còn mới
và motor_running=true; mất trạng thái thì dừng hình và ghi “Chưa xác nhận chuyển động”.
GA25-370 vẫn là tên phần cứng thực. Tốc độ animation không theo tỷ lệ RPM; xem số đo
encoder để xác nhận chuyển động thực tế. Hỗ trợ sáng/tối và tắt chuyển động khi hệ
điều hành bật reduced-motion.
