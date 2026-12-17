# Truy cập web và điều khiển động cơ — WEB-001

WEB-005 hiện hành: **IoT Monitoring**, URL `/iot-monitoring/`; root chuyển hướng,
API giữ `/api/*`. Hỗ trợ Named Tunnel qua `.env` hoặc connector service riêng.
Xem [INTERNET.md](INTERNET.md) và [CLOUD_DATA.md](CLOUD_DATA.md) trước khi dùng
các ghi chú triển khai lịch sử bên dưới.

Đã bổ sung chế độ tự chạy HTTPS Internet:
`start_web.ps1 -Internet`. Xem [hướng dẫn hiện hành](INTERNET.md), gồm
kiểm tra Admin đã đổi mật khẩu, cloudflared portable, URL HTTPS và cách dừng.
Các ghi nhận “chưa có cloudflared/chưa tạo tunnel” phía dưới là hồ sơ trước
lần triển khai này; trạng thái thực tế ở project_state.yaml và biên bản WEB-001.

WEB-003 thay mã truy cập chung bằng tài khoản Admin cấp. Mọi API đều cần
phiên/quyền, kể cả loopback. Chạy `start_web.ps1`, đăng nhập cài mới bằng
`admin` / `MotorAdmin!2026` rồi đổi mật khẩu ngay trên loopback trước khi mở
LAN/HTTPS. Xem [hướng dẫn hiện hành](AUTHENTICATION.md). Các đoạn cấu hình
`MOTOR_WEB_TOKEN` trong hồ sơ bên dưới không còn được agent sử dụng.

Giao diện và API được phục vụ chung bởi motor agent. Trình duyệt có thể ở
điện thoại hoặc máy tính khác; PC nối USB với STM32 vẫn phải bật và chạy agent.
Không cần thêm ESP32. Chỉ tải thư mục `dist` lên hosting tĩnh sẽ không cung cấp
API hoặc đường truyền điều khiển đến bo USB.

```text
Điện thoại/trình duyệt → HTTPS tunnel → PC:8765 → USB CDC → STM32 → DRV8871
```

## Chuẩn bị và chạy

Từ thư mục `embedded_motor_roadmap`, cài dependency nếu chưa có:

```powershell
python -m pip install -r requirements.txt
Push-Location current/dashboard
npm.cmd install
Pop-Location
```

Đóng agent/collector cũ đang giữ cổng COM. Build và khởi động bản web bằng:

```powershell
.\current\tools\start_web.ps1
```

Script yêu cầu tự đặt mã truy cập riêng ít nhất 20 ký tự, dùng mã đó để đăng
nhập trên trang web. Mã chỉ được truyền qua biến môi trường `MOTOR_WEB_TOKEN`,
không đưa vào mã React, URL hoặc Git. Nếu cần chọn bo, thêm `-PortName COM8`.
Cookie phiên là HttpOnly/SameSite=Strict và mất hiệu lực khi agent khởi động lại.

## Truy cập từ Internet

Dùng Cloudflare Tunnel trỏ vào `http://127.0.0.1:8765`. Với hostname ổn định,
tạo tunnel trong tài khoản Cloudflare và thêm published application route tới
địa chỉ này. Có thể thêm Cloudflare Access giới hạn người được truy cập.
Làm theo [hướng dẫn tunnel](https://developers.cloudflare.com/tunnel/get-started/)
và [truy cập ứng dụng riêng](https://developers.cloudflare.com/cloudflare-one/setup/secure-private-apps/private-web-app/).

Chạy agent cho HTTPS:

```powershell
.\current\tools\start_web.ps1 -SecureCookie
```

Trong cửa sổ khác, sau khi đã cài `cloudflared`, có thể tạo URL thử nghiệm:

```powershell
cloudflared tunnel --url http://127.0.0.1:8765
```

Mở URL HTTPS mà lệnh in ra và đăng nhập bằng mã vừa đặt. URL thử nghiệm có thể
đổi mỗi lần chạy; [Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)
dành cho thử nghiệm. Bản có domain ổn định cần cấu hình tài khoản/domain của chủ dự án.
Tunnel và agent đều cần tiếp tục chạy. Không cần chuyển tiếp cổng router.

Phiên này **chưa tạo tunnel, chưa xuất bản URL**: chưa có cấu hình hosting/tunnel
của chủ dự án và `cloudflared` chưa có trong PATH.

## Truy cập cùng Wi-Fi/LAN

```powershell
.\current\tools\start_web.ps1 -Lan
ipconfig
```

Lấy IPv4 của PC nối USB, mở `http://<IPv4-PC>:8765` trên điện thoại cùng mạng.
Nếu Windows Firewall chặn, cho phép cổng 8765 trên mạng Private. HTTP LAN chỉ
dùng mạng tin cậy; dùng HTTPS tunnel cho truy cập Internet. Không bật
`-SecureCookie` cho HTTP LAN vì trình duyệt sẽ không gửi cookie Secure.

## Nút điều khiển thật

- PWM 0/25/50/75/100%: đặt mức đầu ra yêu cầu. PWM 0% dừng; chọn mức khác
  không tự khởi động lại. Mức 50% là duty, không phải cam kết RPM bằng nửa.
- Chạy động cơ: cần USB và bản tin điều khiển mới, không có lỗi, không trong
  retry và mức PWM lớn hơn 0.
- Dừng động cơ: ưu tiên hơn lệnh web đang chờ, hủy tự retry đang diễn ra và
  giữ lỗi bảo vệ. Đây là lệnh phần mềm qua mạng, không thay thế ngắt nguồn tại chỗ.
- Thuận/nghịch: chỉ chấp nhận khi đã dừng ít nhất 2 giây và `|RPM| < 1` theo
  encoder. Sau đổi chiều cần nhấn Chạy. Nút PB12 reset lỗi tại thiết bị;
  reset cảnh báo PC không xóa lỗi STM32.
- Hiển thị mức đặt và duty đầu ra từ STM32. Bảo vệ quá tải có thể giảm đầu
  ra xuống tối đa 50%; retry sử dụng mức đặt hiện tại.

Giao diện chỉ báo nhận lệnh sau ACK, không cập nhật trạng thái dự đoán. ACK
xác nhận firmware chấp nhận lệnh; RPM/đo thực mới xác nhận chuyển động cơ khí.
Hết thời gian chờ là kết quả chưa xác định; không tự gửi lại lệnh Chạy.

Firmware cũ không có trường điều khiển thì các nút bị khóa, giám sát vẫn hoạt
động. Cần build/nạp firmware mới và kiểm chứng trên bàn thử trước sử dụng thật.
Chân DIR hiện có trong `main.h/.ioc` là **PB0**; ghi chú PA1 cũ chưa khớp dây
thật. Thay đổi này giữ nguyên mapping ngoại vi. PWM nghịch đã bù theo
[bảng IN1/IN2 của TI DRV8871](https://www.ti.com/lit/ds/symlink/drv8871.pdf).

Agent gửi Q mỗi giây; firmware dừng lệnh chạy từ web khi quá 3,5 giây không
nhận Q. Đóng trình duyệt hoặc mất Internet trong khi agent vẫn chạy **không
tự dừng động cơ**. Hành vi này cần được người vận hành hiểu rõ; khi muốn dừng,
nhấn Dừng và kiểm tra trạng thái/RPM hoặc dùng điều khiển tại chỗ.

## Kiểm chứng

```powershell
python -B -m pytest -q -p no:cacheprovider current/STM32_Project/scripts/tests/test_motor_agent.py current/STM32_Project/scripts/tests/test_motor_web.py
python -B current/tools/build_firmware.py
Push-Location current/dashboard
npx.cmd tsc -b
node --test --test-isolation=none tests/core.test.ts
npm.cmd run build
npm.cmd run test:e2e
Pop-Location
```

Bằng chứng và các mục còn chờ: [WEB-001-VERIFICATION.md](../../../engineering/WEB-001-VERIFICATION.md).
