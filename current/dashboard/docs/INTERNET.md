# IoT Monitoring qua Internet — WEB-005

Đường dẫn hiện hành: `http://127.0.0.1:8765/iot-monitoring/` và
`https://iot-monitoring.<your-domain>/iot-monitoring/`. `/` và `/iot-monitoring`
chuyển hướng đến `/iot-monitoring/`; API vẫn ở `/api/*`, không ghép thêm tiền tố.
Phần mô tả Quick Tunnel bên dưới vẫn áp dụng; Named Tunnel là lựa chọn dùng lâu dài.

## Named Tunnel với hostname cố định

1. Đưa tên miền vào Cloudflare. Tạo Cloudflare Tunnel loại cloudflared và lấy connector token.
2. Trong Published application routes, đặt subdomain `iot-monitoring`, domain của bạn,
   service **HTTP**, URL **127.0.0.1:8765**. Để trống bộ lọc Path để chuyển tiếp cả
   `/iot-monitoring/*` lẫn `/api/*`. Chỉ publish riêng `/iot-monitoring` sẽ làm API lỗi.
3. Sao chép `.env.example` ở gốc thành `.env` nếu chưa có; không ghi đè file đang dùng.
   Điền `CLOUDFLARE_TUNNEL_TOKEN` và `CLOUDFLARE_PUBLIC_HOSTNAME=iot-monitoring.ten-mien.vn`.
   Hostname không chứa `https://` hoặc path. Không đưa token vào Git hoặc biến `VITE_*`.
4. Chạy local lần đầu: ` .\current\tools\start_web.ps1`; đăng nhập bằng Admin
   đã cấp (cài mới: `admin` / `MotorAdmin!2026`), đổi mật khẩu tạm. Dừng bằng Ctrl+C.
5. Chạy ` .\current\tools\start_web.ps1 -Internet`. Có token thì script tự dùng
   Named Tunnel; không có token thì dùng Quick Tunnel. Có thể truyền `-TunnelToken`
   và `-PublicHostname`, nhưng nên dùng `.env` để tránh token lưu trong lịch sử shell.
6. Mở URL đầy đủ script in ra. `current/.local/web/latest.json` lưu URL có
   `/iot-monitoring/`, mode, PID và thời gian; không lưu token. Named chỉ xác nhận
   connector đã đăng ký, cần kiểm tra route/DNS bằng trình duyệt sau khi agent bắt đầu chạy.

Script dùng biến môi trường `TUNNEL_TOKEN` cho cloudflared, không đưa token vào
command line của tiến trình con. Tự bật Secure cookie cho cả hai chế độ Internet.
Giữ nguyên origin loopback; không mở cổng 8765 trên router. Không chạy đồng thời
script và một connector service khác cho cùng tunnel trừ khi chủ động quản lý replica.
Nếu đã cài connector Windows service bằng Cloudflare, chạy agent với
`start_web.ps1 -SecureCookie` và để service quản lý tunnel riêng; script không quản lý
PID/service đó. Lúc này xem URL cố định theo route đã tạo, không dùng latest.json cũ.

Không đặt Cloudflare cache “Cache Everything” trên ứng dụng/API. HTML/assets dùng
no-cache, API no-store. Sau cập nhật mã, build và khởi động lại agent khi motor đã
dừng an toàn. Mọi phiên cũ mất hiệu lực khi agent khởi động lại; đăng nhập lại là chủ ý.

## Tình trạng, mất mạng và vận hành

- **Connected**: agent trả lời và USB có @STATE; các phép đo vẫn cần chất lượng OK.
- **Stale**: USB còn đồng bộ nhưng mẫu đo quá hạn 0,5 giây; không hiển thị giá trị cũ
  như giá trị trực tiếp. Trạng thái này không tự phát lệnh dừng; Dừng vẫn dùng được nếu
  firmware còn trả trạng thái và tài khoản có quyền.
- **Disconnected**: agent trực tuyến nhưng chưa có USB; khóa điều khiển.
- **Agent Offline**: HTTP timeout/PC/tunnel lỗi; trạng thái motor chưa xác định.
  Giữ thời điểm mẫu cuối, khóa thao tác và tự thử kết nối lại. Lỗi mạng kiểm tra phiên
  không tự xóa danh tính; phản hồi 401 thực sự đưa về Login. Quyền được đọc lại từ DB
  trên mọi yêu cầu, polling phiên 2 giây và kiểm tra lại trước ghi USB.
- **Pending / ACK / Timeout / Denied**: đang đợi / STM32 đã chấp nhận / kết quả chưa
  xác định / bị từ chối. Không tự gửi lại lệnh chạy khi timeout. Xác nhận bằng @STATE/RPM.

Đăng xuất hoặc đóng tab **không dừng motor**: agent vẫn gửi `Q` mỗi giây.
`Q` là heartbeat/truy vấn theo firmware hiện hành, không phải lệnh STOP. Dùng nút
Dừng, kiểm tra trạng thái thực trước khi dừng agent/tunnel. Watchdog phần cứng phải
được nghiệm thu tại bàn thử; không xem kết nối Internet là nút dừng khẩn vật lý.

## Supabase tùy chọn

Xem [đồng bộ và quản lý lịch sử](CLOUD_DATA.md) và chạy [SQL](supabase_schema.sql).
Tắt cloud hoặc lỗi Internet không chặn USB/CSV/SQLite. Không cần Supabase để đăng nhập.

Tham khảo chính thức: [Cloudflare routing](https://developers.cloudflare.com/tunnel/concepts/routing/),
[tham số cloudflared](https://developers.cloudflare.com/tunnel/reference/run-parameters/).

---

## Ghi chú vận hành Quick Tunnel

Xem thêm [hướng dẫn tổng hợp về web và dữ liệu](../../../HUONG_DAN_WEB_VA_DU_LIEU.md)
để quản lý tài khoản, lưu CSV, sao lưu và khôi phục DB/dữ liệu đo.

PC nối STM32 vẫn chạy motor agent để lấy dữ liệu USB và điều khiển thiết bị.
Cloudflare Tunnel đưa giao diện/API của agent lên một URL HTTPS để mở trên
điện thoại hoặc máy khác qua Internet. Không cần thêm phần cứng hay mở cổng
router. Chỉ đưa `dist/` lên hosting tĩnh sẽ không có đường USB hai chiều.

## Chạy với một lệnh

Đầu tiên đăng nhập local và đổi mật khẩu Admin ban đầu nếu chưa thực hiện.
Dừng agent local cũ bằng Ctrl+C để giải phóng cổng 8765. Từ gốc repository:

```powershell
.\current\tools\start_web.ps1 -Internet
```

Script kiểm tra DB tài khoản ở đúng đường dẫn đang cấu hình, từ chối mở
Internet nếu thiếu Admin, Admin chưa đổi mật khẩu hoặc còn dùng mật khẩu
mặc định. Sau đó build dashboard, dùng `cloudflared` trong PATH hoặc tải bản
portable chính thức vào `current/.local/bin/`. Không cài driver/system service.
Script khởi động tunnel và agent với cookie Secure, in dòng **WEB INTERNET**
chứa URL `https://...trycloudflare.com`. Mở URL này và đăng nhập bằng tài
khoản hiện có; không dùng mã chung hoặc đăng ký mới.

URL mới nhất được ghi ở `current/.local/web/latest.json`; log trong cùng
thư mục. `.local/` được bỏ qua Git. PC cần giữ Internet, không sleep và tiếp
tục chạy agent/tunnel. Nhấn Ctrl+C tại cửa sổ chạy script để dừng cả hai.
Không chạy thêm agent/collector khác chiếm COM. Có thể thêm `-PortName COM8`
nếu đã xác nhận đúng cổng bo. Không kết hợp `-Internet` với `-Lan`.

Tunnel dùng HTTP/2 tới Cloudflare, origin chỉ bind loopback; browser dùng
HTTPS và cookie Secure. Đăng nhập/phân quyền và liên động firmware giữ như
cũ. Không nhận được USB vẫn hiện chưa kết nối, không tự sinh dữ liệu.
Khởi động lại agent thu hồi phiên đăng nhập, không xóa tài khoản.

Nếu phiên được khởi động nền, dừng bằng `current/tools/stop_internet.ps1`
từ gốc repository. Script đối chiếu PID và tên/lệnh tiến trình của phiên
đã ghi nhận để tránh dừng nhầm ứng dụng khác. Dừng motor và xác nhận trạng
thái trước khi tắt dịch vụ điều khiển.

## URL tạm và địa chỉ cố định

Quick Tunnel không cần tài khoản/tên miền, nhưng URL đổi khi chạy lại và
không có cam kết uptime. Dùng để thử truy cập Internet. Tham khảo
[Quick Tunnels chính thức](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

Muốn một địa chỉ cố định để dùng lâu dài:

1. Trong tài khoản Cloudflare của chủ dự án, tạo Cloudflare Tunnel và cấu
   hình published application hostname theo tên miền của chủ dự án.
2. Trỏ service tới `http://127.0.0.1:8765` trên PC giữ USB.
3. Chạy agent bằng `start_web.ps1 -SecureCookie` và connector theo lệnh
   Cloudflare cung cấp. Giữ token tunnel riêng, không đưa vào VITE_* hoặc Git.
4. Kiểm tra đăng nhập/quyền từ thiết bị khác rồi mới nghiệm thu triển khai.

Xem [cấu hình tunnel chính thức](https://developers.cloudflare.com/tunnel/get-started/)
và [bản tải cloudflared](https://developers.cloudflare.com/tunnel/downloads/).
Phiên Quick Tunnel không cấu hình thay tài khoản/tên miền cho chủ dự án.

## Lỗi thường gặp

- **Cổng 8765 đang dùng:** dừng agent local cũ rồi chạy lệnh Internet.
- **Chưa mở Internet do Admin:** chạy local không có `-Internet`, đăng nhập,
  đổi mật khẩu bootstrap, dừng local rồi chạy Internet.
- **Không tải được cloudflared:** kiểm tra mạng/proxy hoặc tải bản Windows
  amd64 từ kho Cloudflare chính thức, đặt ở `current/.local/bin/cloudflared.exe`.
- **URL lỗi 502:** xem log tunnel/agent, xác nhận agent vẫn hoạt động và PC
  có Internet; không thay bằng dữ liệu mô phỏng.
- **Trang mở được nhưng chưa có số đo:** kiểm tra USB/nguồn/COM và firmware
  theo hướng dẫn phần cứng. Web Internet không thay thế kết nối USB của PC.

Đóng trang, đăng xuất hoặc mất Internet phía trình duyệt không tự dừng
motor khi agent vẫn gửi Q. Dừng và xác nhận trạng thái/RPM trước khi kết
thúc vận hành. Mất Q dừng phiên chạy từ xa theo watchdog firmware hiện có;
các bước nạp bo và nghiệm thu bảo vệ vẫn cần bàn thử.
