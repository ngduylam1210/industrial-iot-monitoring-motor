# Motor INA219 — Trạm giám sát

WEB-004: giao diện hiện dùng nền tối đồng màu, viền rõ và nút nổi cạnh
cứng trên mọi màn hình. Nút **Tài khoản** mở menu thông tin/đổi mật khẩu/
đăng xuất và lối vào quản trị Admin. Không có lựa chọn theme sáng, gradient,
blur hoặc glow. Cấp/reset tài khoản buộc đổi mật khẩu tạm một lần; các lần
tự đổi sau vẫn cần Admin hoặc quyền `change_password`.

Hướng dẫn tổng hợp: [Đưa lên web và quản lý dữ liệu](../../HUONG_DAN_WEB_VA_DU_LIEU.md).
Bao gồm tài khoản/quyền, CSV/log, vị trí dữ liệu và sao lưu/khôi phục.

Để truy cập qua Internet: dừng agent local cũ, chạy
`current/tools/start_web.ps1 -Internet` từ gốc repository rồi mở URL HTTPS
được in ra. Xem [hướng dẫn Internet](docs/INTERNET.md). PC giữ USB vẫn phải
chạy; URL Quick Tunnel là địa chỉ tạm, đổi khi chạy lại.

Cập nhật theo yêu cầu chủ dự án: giao diện chỉ còn giám sát/điều khiển phần
cứng và quản trị tài khoản. Đã bỏ banner giới thiệu lớn, thanh chọn nguồn,
mô phỏng và Dashboard trước. `?demo=1`/`?legacy=1` không mở giao diện riêng
nữa; những mô tả demo/legacy phía dưới là hồ sơ lịch sử.

## Tài khoản Admin và phân quyền — WEB-003

Mọi màn hình/API hiện bắt buộc đăng nhập; mã truy cập chung WEB-001 đã được
thay bằng tài khoản riêng. Cài mới: **admin / MotorAdmin!2026**, phải đổi
mật khẩu trước khi sử dụng. Chỉ Admin cấp tài khoản, khóa và reset mật khẩu;
vào **Tài khoản → Quản lý tài khoản** để chỉnh quyền từng tính năng. Hướng dẫn hiện hành:
[AUTHENTICATION.md](docs/AUTHENTICATION.md). Các đoạn mô tả mã truy cập chung
bên dưới là lịch sử trước WEB-003 và không còn là quy trình đăng nhập.

## Dashboard mới theo ui-ux.jpg — WEB-002

Mở `/` để dùng giao diện mới nền tối đồng màu: bốn KPI thực, điều khiển có
ACK, biểu đồ 30/60 giây, trạng thái bảo vệ/ML và nhật ký xuất CSV.
Chỉ có màn hình phần cứng và Admin; không có route demo/legacy riêng.
Các nút màn hình mới có mặt nổi 3D và phản hồi nhấn xuống; điện thoại có
thanh điều hướng cố định đáy, vùng chạm từ 44 px và khoảng chừa vùng an toàn.
Hướng dẫn hiện hành: [NEW_DASHBOARD.md](docs/NEW_DASHBOARD.md).
Các phần mô tả UI-001 bên dưới là tính năng của màn hình mô phỏng cũ.

## Truy cập từ web và điều khiển PWM/đảo chiều

Đã bổ sung mã phục vụ giao diện cùng API, đăng nhập bằng mã truy cập và các
nút PWM 0/25/50/75/100%, chạy/dừng, thuận/nghịch qua giao thức USB có ACK.
Xem [hướng dẫn triển khai Internet/LAN](docs/WEB_DEPLOYMENT.md). Cần firmware
mới; firmware cũ chỉ giám sát. Chưa xuất bản URL công khai hoặc kiểm chứng
điều khiển trên bo thật. Phần hướng dẫn local bên dưới vẫn dùng để phát triển.

Ứng dụng React + TypeScript để giám sát **STM32 qua motor agent trên PC**. Màn hình chính hiện bốn kênh INA219/encoder, trạng thái USB CDC và PB13, điểm Isolation Forest, ngưỡng và log. Mở `/?demo=1` để chạy màn hình mô phỏng của UI-001.

## Chạy ứng dụng

Chạy motor agent từ gốc repository trong PowerShell:

```powershell
python -B .\current\STM32_Project\scripts\motor_agent.py
```

Mở PowerShell thứ hai, cũng từ gốc repository:

```powershell
Set-Location .\current\dashboard
npm.cmd install
npm.cmd run dev
```

Mở `http://127.0.0.1:18764/` để xem **phần cứng thật**; dùng thanh **Nguồn dữ liệu**
để chuyển qua lại với mô phỏng (`/?demo=1`). Cổng riêng 18764 tránh nhầm với
ứng dụng khác đang dùng 5173; nếu cổng bị chiếm, Vite báo lỗi thay vì tự đổi cổng.
Vite chuyển tiếp API tới agent trên loopback
`127.0.0.1:8765`. Nhấn PB12 để bật motor, chờ khoảng 2 giây để STM32 phát
telemetry, rồi nhấn PB13 để đổi ML ON/OFF. Nút **Reset cảnh báo PC** chỉ xóa
bộ đếm ML của agent. Dừng agent trước khi mở `collect_data.py` để cổng COM
được giải phóng. Với `/?demo=1`, nút **Khởi động** điều khiển motor mô phỏng.

```powershell
# Kiểm thử lõi, không cần cài thư viện giao diện khi dùng Node.js 24.
npm test

# Kiểm tra kiểu TypeScript và tạo bản triển khai tĩnh trong dist/.
npm run build

# Xem bản đã biên dịch.
npm run preview

# Kiểm thử giao diện; cấu hình mặc định dùng Google Chrome đã cài trên máy.
npm run test:e2e
```

Nếu máy chưa có Chrome, cài Chrome hoặc đổi `channel` trong `playwright.config.ts` để dùng trình duyệt Playwright được cài trong môi trường của bạn. Không cần cài trình duyệt để chạy kiểm thử lõi.

Phông Be Vietnam Pro được tải qua Google Fonts; nếu mạng chặn dịch vụ này, trình duyệt sử dụng Segoe UI. Để chạy hoàn toàn ngoại tuyến, tự lưu các tệp WOFF2 có đủ ký tự tiếng Việt vào `public/fonts/`, khai báo `@font-face` và thay dòng `@import` đầu `src/styles.css`.

## Tính năng của màn hình mô phỏng

- Các KPI đo lường và PWM có biểu tượng, đơn vị, biến thiên so với mẫu trước và sparkline 10 mẫu gần nhất.
- Biểu đồ Recharts ba kênh điện áp/dòng/công suất, cửa sổ 30 hoặc 60 giây, nhận mẫu mỗi 300 ms trong chế độ mô phỏng. Ba kênh dùng thang đo độc lập vì khác đơn vị.
- Đồng hồ PWM đầu ra; thanh chỉnh PWM đặt trước 0–100%, nút tăng/giảm 5%.
- Khởi động, tạm dừng/tiếp tục, dừng khẩn và đặt lại. Dừng khẩn khóa chạy lại đến khi đặt lại, đồng thời hủy lệnh khởi động đang chờ.
- Chọn chiều thuận/nghịch và Thủ công/Tự động/Kiểm thử. Chỉ thay chiều hoặc chế độ khi động cơ đã dừng/tạm dừng. Chế độ tự động mô phỏng biến thiên PWM quanh mức đặt trước; khóa chỉnh tay.
- Kiểm thử quá dòng và mất cảm biến trong chế độ Kiểm thử khi động cơ mô phỏng đang chạy.
- Kết nối/ngắt thiết bị, trạng thái chờ ACK, cảnh báo dữ liệu cũ sau 2,5 giây. Mất cảm biến được biểu diễn bằng `null`, giao diện hiển thị `—`.
- Nhật ký có thời gian, mức độ, nguồn, lọc/tìm kiếm, xem thêm và tải CSV. Giữ tối đa 500 sự kiện trong bộ nhớ mỗi phiên; chưa có lưu nhật ký máy chủ.
- Giao diện sáng/tối được lưu trong trình duyệt; sidebar thu gọn; header cố định; thanh điều khiển nhanh cố định ở đáy trên điện thoại.
- Các mục điều hướng đưa đến đúng vùng nội dung; Cài đặt mở hộp thoại chỉnh ngưỡng hiển thị. Không có trang giả hoặc nút không xử lý.
- Hỗ trợ bàn phím, vòng lấy nét, tooltip, trạng thái vô hiệu hóa/đang xử lý và tùy chọn giảm chuyển động của hệ điều hành.

Suy luận trên màn hình chính do agent chạy trên PC. Các cảnh báo trong trang mô phỏng dựa trên ngưỡng của demo.

## Cấu trúc

```text
src/
  components/
    Header.tsx, Sidebar.tsx, KpiCard.tsx
    ControlPanel.tsx, MotorStatus.tsx
    RealTimeChart.tsx, PwmGauge.tsx, CurrentThreshold.tsx
    EventLog.tsx, AlertBanner.tsx, SettingsDialog.tsx
    ui/                      # Nút theo mẫu CVA/shadcn và tooltip Radix
  hooks/
    useMotorData.ts           # Vòng đời kết nối, đồng hồ giao diện
    useMotorControl.ts        # Điều kiện cho phép thao tác
  mock/mockMotorAPI.ts        # Socket mô phỏng và trạng thái động cơ
  services/webSocketMotorAPI.ts
  store/motorStore.ts         # Zustand, nhật ký, dữ liệu 60 giây gần nhất
  types/motor.ts             # Hợp đồng dữ liệu và giao tiếp
  lib/utils.ts
  App.tsx, main.tsx, styles.css
tests/
  core.test.ts               # Kiểm thử hợp đồng và tình huống điều khiển
  browser/dashboard.spec.ts  # Tương tác, 6 kích thước màn hình, sáng/tối
docs/
  API.md                    # Giao thức thay thế bộ mô phỏng
  DESIGN.md                 # Khung bố cục và thông số thiết kế
  VERIFICATION.md            # Bằng chứng thực thi và giới hạn kiểm tra
```

## WebSocket tùy chọn cho màn hình mô phỏng

1. Xây dựng máy chủ/gateway thực hiện giao thức JSON mô tả trong [docs/API.md](docs/API.md).
2. Sao chép `.env.example` thành `.env.local`, đặt `VITE_MOTOR_TRANSPORT=websocket` và địa chỉ `VITE_MOTOR_WS_URL`. Dùng `wss://` khi trang được phục vụ qua HTTPS.
3. Chạy lại Vite hoặc biên dịch lại. Biến `VITE_*` là cấu hình công khai trong bản dựng; không đặt khóa bí mật vào đây.
4. Kiểm tra lần lượt bản tin trạng thái, dữ liệu đo, ACK, mất kết nối và lệnh dừng/đặt lại trước khi nối cơ cấu chấp hành.

Chỉ `src/store/motorStore.ts` chọn bộ chuyển tiếp. Các component không gọi trực tiếp socket hoặc thao tác phần cứng. Nếu dùng REST, tạo một lớp thực hiện `MotorTransport` với `connect`, `disconnect`, `send`, `subscribe`, sau đó thay bộ chọn ở vị trí này.

**Không ánh xạ trực tiếp chuỗi `START`/`STOP` của firmware hiện tại thành lệnh chạy/dừng động cơ.** Hai chuỗi đó đang điều khiển luồng ghi dữ liệu USB CDC. Giao thức điều khiển cơ cấu chấp hành cần được xác minh riêng trong backlog phần cứng.

## Trạng thái bàn giao

Xem [docs/VERIFICATION.md](docs/VERIFICATION.md) để phân biệt kiểm thử đã chạy với kịch bản mới chuẩn bị. Không coi việc có mã giao diện là bằng chứng phần cứng đã được nghiệm thu.
# IoT Monitoring — cập nhật WEB-005

URL production `/iot-monitoring/`, API `/api/*`; Vite dev cũng dùng base này.
Chạy từ gốc: ` .\current\tools\start_web.ps1`; mở
`http://127.0.0.1:8765/iot-monitoring/`. [Named Tunnel](docs/INTERNET.md),
[Supabase và audit](docs/CLOUD_DATA.md). Không đặt key cloud trong frontend.
