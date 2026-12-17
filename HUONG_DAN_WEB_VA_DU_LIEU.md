# Hướng dẫn đưa dashboard lên web và quản lý dữ liệu

WEB-005 hiện hành: **IoT Monitoring** tại `/iot-monitoring/`. Xem
[Named/Quick Tunnel](current/dashboard/docs/INTERNET.md) và
[Supabase/audit/giới hạn đồng bộ](current/dashboard/docs/CLOUD_DATA.md).

Kế hoạch giai đoạn hiện tại: [bổ sung tầng mạng, đo kiểm và MQTT trên PC](current/dashboard/docs/IOT_NETWORK_PLAN.md).
**Bỏ qua ESP32**; giữ STM32 + gateway PC. Nhánh MQTT là đề xuất chưa triển khai,
chỉ giám sát telemetry/trạng thái sau các gate P0; điều khiển vẫn dùng REST hiện có.

## Tóm tắt vận hành IoT Monitoring

**Vận hành:** từ gốc repository chạy ` .\current\tools\start_web.ps1 -Internet`,
mở URL có `/iot-monitoring/` mà script in ra. Chưa dùng tên miền riêng và chưa
cấu hình token Named Tunnel thì script dùng Quick Tunnel miễn phí, URL đổi khi
chạy lại. Luôn dừng motor và xác nhận trạng thái an toàn trước khi tắt/restart
agent hoặc PC. Đóng tab/đăng xuất không dừng motor; agent vẫn gửi heartbeat `Q`.

**Supabase:** bật Data API cho schema `public`, chạy
[`current/dashboard/docs/supabase_schema.sql`](current/dashboard/docs/supabase_schema.sql)
để tạo `iot_telemetry`, `iot_audit` và bật RLS. Dùng **legacy `service_role` JWT**,
chỉ đặt trong `.env` ở gốc repo trên PC agent; không dùng key public/client hoặc
đưa key vào `VITE_*`. `service_role` bỏ qua RLS; schema vẫn chặn truy cập anon/client.

```dotenv
SUPABASE_SYNC_ENABLED=true
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<legacy-service_role-JWT>
SUPABASE_DEVICE_ID=iot-monitoring-pc
```

**Tự chạy trên Windows:** trong Task Scheduler chọn **At startup** hoặc **At log on**,
có thể thêm delay chờ mạng. Action chạy `powershell.exe` với arguments
`-NoProfile -File "<repo>\current\tools\start_web.ps1" -Internet`; **Start in** là
thư mục gốc repo. Dùng tài khoản đã có Python/npm, chọn không tạo instance mới
nếu task đang chạy. Hoặc lưu file `.bat` ngay tại gốc repo với nội dung:

```bat
@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -File ".\current\tools\start_web.ps1" -Internet
```

Laptop cần duy trì hoạt động, tránh Sleep khi vận hành và kiểm tra USB/nguồn motor.
Các bước Data API, Task Scheduler và `.bat` ở trên là hướng dẫn cấu hình; chưa có
bằng chứng chúng đã được áp dụng trên tài khoản Supabase hoặc máy Windows thực.

Tài liệu vận hành hiện hành cho dashboard STM32 + INA219. Thực hiện các
lệnh PowerShell từ thư mục gốc repository, trừ khi có ghi chú khác:

```powershell
Set-Location D:\HK1_Nam5\Du-an-cua-toi\motor_INA219_roadmap\embedded_motor_roadmap
```

## 1. Web hoạt động như thế nào?

```text
Trình duyệt ở bất kỳ đâu
        ↕ HTTPS, tài khoản và quyền
Cloudflare Tunnel
        ↕ HTTP trên loopback 127.0.0.1:8765
PC chạy motor_agent.py
        ↕ USB CDC
STM32 → DRV8871 → động cơ
  ↑ INA219 và encoder
```

PC giữ USB vẫn phải bật, có Internet và không sleep. Dữ liệu/tài khoản hiện
lưu trên PC này; tunnel không chuyển chúng sang một cơ sở dữ liệu cloud.
Đưa riêng `current/dashboard/dist/` lên hosting tĩnh không cung cấp API và
đường điều khiển USB. Giao diện hiện chỉ có phần cứng thật và quản trị tài
khoản; mô phỏng và Dashboard trước đã được bỏ khỏi web.

## 2. Chuẩn bị lần đầu

Chuẩn bị Python, Node/npm và thư viện dự án nếu máy chưa có:

```powershell
python -m pip install -r requirements.txt
Push-Location current/dashboard
npm.cmd install
Pop-Location
```

Đóng collector/agent khác đang giữ COM. Kiểm tra USB, nguồn và firmware có
ACK theo hồ sơ phần cứng trước vận hành motor. Web có thể mở khi chưa cắm
bo, nhưng sẽ hiển thị chưa kết nối và không có phép đo thật.

Chạy local để cấu hình Admin:

```powershell
.\current\tools\start_web.ps1
```

Mở `http://127.0.0.1:8765/`. **Chỉ trên DB cài mới**, tài khoản ban đầu là
`admin` / `MotorAdmin!2026`; Admin bắt buộc đổi mật khẩu trước khi sử dụng.
Nếu đã đổi trước đó, dùng mật khẩu riêng hiện tại. Không dùng mật khẩu
mặc định để thử thay cho mật khẩu đã đổi.

Có thể cấu hình Admin ban đầu qua `.env` gốc, dựa trên `.env.example`.
Các biến này chỉ dùng khi tạo DB lần đầu, không reset tài khoản đã có:

| Biến | Mục đích |
|---|---|
| `MOTOR_ADMIN_USER` | Tên Admin bootstrap |
| `MOTOR_ADMIN_PASSWORD` | Mật khẩu bootstrap riêng, 12–128 ký tự |
| `MOTOR_AUTH_DB` | Đường dẫn DB tài khoản tùy chọn |

Không đưa mật khẩu/DB/token vào `VITE_*`, `public/` hoặc Git. Script `.ps1`
phải giữ UTF-8 **có BOM** để Windows PowerShell 5.1 đọc đúng tiếng Việt.

## 3. Đưa lên Internet

Sau khi cấu hình Admin, nhấn Ctrl+C để dừng agent local rồi chạy:

```powershell
.\current\tools\start_web.ps1 -Internet
```

Script tự kiểm tra Admin đã đổi mật khẩu, build giao diện, tìm/tải
`cloudflared` portable và khởi động HTTPS tunnel cùng agent. Đọc dòng
**WEB INTERNET: https://...trycloudflare.com** rồi mở URL trên điện thoại
hoặc máy khác. Đăng nhập bằng tài khoản hiện có; các quyền giữ nguyên.

Nếu có nhiều bo, chỉ định đúng COM đã xác nhận:

```powershell
.\current\tools\start_web.ps1 -Internet -PortName COM8
```

`COM8` là ví dụ, cần thay bằng cổng thật. Không chạy đồng thời hai agent,
không kết hợp `-Internet` với `-Lan`.

Lấy URL được ghi nhận gần nhất:

```powershell
Get-Content -Raw -Encoding utf8 current/.local/web/latest.json |
    ConvertFrom-Json |
    Select-Object url, created_at
```

`latest.json` là bản ghi phiên gần nhất, không phải phép kiểm tra dịch vụ
đang sống. URL cũ có thể hết hiệu lực khi tunnel đã dừng. Quick Tunnel là
URL tạm, đổi khi chạy lại và không có cam kết uptime.

Để dừng phiên chạy trong cửa sổ hiện tại, nhấn Ctrl+C. Nếu chạy nền:

```powershell
.\current\tools\stop_internet.ps1
```

Trước khi tắt dịch vụ, nhấn Dừng motor và xác nhận trạng thái/RPM. Đóng
tab, đăng xuất hoặc thu hồi quyền không tự dừng motor khi agent vẫn gửi Q.

Muốn URL cố định: tạo tunnel và hostname trong tài khoản Cloudflare của
chủ dự án, trỏ service tới `http://127.0.0.1:8765`, chạy agent bằng
`start_web.ps1 -SecureCookie` cùng connector do Cloudflare cung cấp. Không
chia sẻ token tunnel. Xem [hướng dẫn Internet chi tiết](current/dashboard/docs/INTERNET.md)
và [tài liệu Cloudflare](https://developers.cloudflare.com/tunnel/get-started/).

## 4. Quản lý tài khoản và quyền

Đăng nhập Admin → **Tài khoản → Quản lý tài khoản**:

1. Nhập tên và mật khẩu được cấp để tạo tài khoản. Tài khoản thường mới
   mặc định chỉ xem dữ liệu; không có tự đăng ký.
2. Bật các quyền cần thiết trong thẻ người dùng, nhấn **Lưu tài khoản**.
3. Nhập mật khẩu mới ở thẻ để Admin reset mật khẩu; các phiên của tài khoản
   đó bị thu hồi. Không thể xem lại mật khẩu cũ từ DB.
4. Bỏ **Tài khoản hoạt động** rồi lưu để khóa. Không khóa Admin cuối cùng.

| Quyền trên giao diện | Điều cần nhớ |
|---|---|
| Xem telemetry và biểu đồ | Cho xem dữ liệu và trạng thái thiết bị |
| Chạy / Dừng | Quyền Chạy phải kèm quyền Dừng; vẫn chịu liên động firmware |
| Thay đổi PWM / Đổi chiều | Chỉ cấp cho người hiểu quy trình vận hành |
| Reset bộ đếm PC | Không xóa lỗi bảo vệ STM32 hoặc dữ liệu CSV |
| Xuất CSV trên giao diện | Cho tải bộ đệm hiện tại; không phải toàn bộ log trên PC |
| Cho phép tự đổi mật khẩu | Tắt mặc định với tài khoản thường; chỉ Admin cấp được |

Mọi tài khoản được cấp/reset phải đổi mật khẩu tạm một lần trước khi dùng.
Sau đó Admin được tự đổi; tài khoản thường cần quyền **Cho phép tự đổi mật
khẩu** để tự đổi thêm. Đổi mật khẩu/đăng xuất nằm trong menu Tài khoản.
Người quên mật khẩu cần nhờ Admin reset. Quyền
được kiểm tra tại API và trước khi ghi lệnh USB, không chỉ bằng trạng thái nút.
Quyền xuất CSV không ngăn người được xem tự lưu dữ liệu đã nhận bằng công cụ khác.

Khởi động lại agent làm hết phiên đăng nhập, **không xóa tài khoản/quyền**.
Chi tiết: [AUTHENTICATION.md](current/dashboard/docs/AUTHENTICATION.md).

## 5. Dữ liệu nằm ở đâu?

Các đường dẫn trong bảng tính từ gốc repository:

| Loại | Vị trí | Có lưu lâu dài không? |
|---|---|---|
| Tài khoản, băm mật khẩu, quyền | `current/.local/motor-auth.sqlite3` hoặc `MOTOR_AUTH_DB` | Có, SQLite trên PC |
| Phiên đăng nhập | RAM của agent | Không; hết hạn/thu hồi/restart sẽ mất |
| Cấu hình bootstrap | `.env` gốc, nếu có | Có; chứa thông tin riêng, không commit |
| URL/PID và log tunnel | `current/.local/web/` | File phiên trên PC; không phải dữ liệu đo |
| Log giám sát của agent | `current/STM32_Project/reports/live_monitor/telemetry_*.csv` | Có, file mới mỗi lần chạy agent |
| Bộ đệm biểu đồ | RAM agent, tối đa 600 mẫu | Không; khoảng 60 giây ở 10 Hz, reconnect bắt đầu phiên mới |
| Sự kiện yêu cầu/ACK/lỗi trên web | RAM trình duyệt, tối đa 200 sự kiện | Không; tải lại trang sẽ mất |
| CSV tải từ web | Thư mục tải xuống của trình duyệt | Có sau khi người dùng tải và lưu file |
| Đo thu thập có nhãn | `current/STM32_Project/data/raw/measurements/` | Có; giữ dữ liệu gốc |
| Log suy luận realtime riêng | `current/STM32_Project/data/raw/realtime_logs/` | Có; khác log agent dashboard |
| Dữ liệu xử lý/train/test | `current/STM32_Project/data/in-progress/` | Có; dẫn xuất, không ghi đè raw |
| Model và scaler | `current/STM32_Project/models/` và các đường dẫn trong registry | Có; phải giữ đúng cặp/version |
| Registry model | `current/STM32_Project/reports/model_registry.json` | Có; nguồn tham chiếu model/dataset/ngưỡng |

Các thư mục `.local`, `.env`, build và kết quả kiểm thử được bỏ qua Git;
Git không thay thế sao lưu tài khoản hoặc dữ liệu vận hành. Một số model
được lưu theo đường dẫn thí nghiệm trong `data/in-progress/`/`reports/`, vì
vậy cần đọc registry, không chỉ sao chép thư mục `models/`.

## 6. Xem và xuất dữ liệu đo

Trên web, vào **Nhật ký phiên**:

- Tab **Sự kiện**: xem tối đa 40 sự kiện phù hợp bộ lọc; CSV xuất tối đa
  200 sự kiện đang giữ trong trình duyệt. Có thời gian, mức lỗi và thông điệp.
- Tab **Mẫu đo**: bảng hiện tối đa 100 dòng mới nhất; **Xuất CSV** tải toàn
  bộ bộ đệm hiện tại của agent, tối đa 600 mẫu, không chỉ các dòng đang nhìn.
- Ô tìm kiếm chỉ lọc phần hiển thị; xuất CSV vẫn lấy toàn bộ bộ đệm tương ứng.

CSV mẫu đo tải từ web có cột:

```text
received_at,session,ms,mV,mA,mW,rpm,ml_enabled,alarm
```

Log giám sát dài hạn của agent có thêm thông tin chất lượng và suy luận:

```text
received_at,session,ms,mV,mA,mW,rpm,ml_enabled,decision_function,threshold,consecutive,anomaly_seconds,alarm,quality,error
```

`received_at` là giờ nhận trên PC có múi giờ; `ms` là tick STM32, không phải
thời gian lịch. Mỗi file agent có thể chứa nhiều phiên kết nối; khi đối
chiếu phải giữ **tên file + session + ms**, không ghép chỉ theo `ms`.
`mV/mA/mW` là đơn vị gốc; web đổi mV→V và mW→W để hiển thị. RPM giữ dấu.

Mất cảm biến, dữ liệu lỗi hoặc cũ không phải số đo 0. Giữ `quality/error`
và các ô thiếu trong log, không điền 0 để làm đẹp biểu đồ. Log CSV agent
không phải bản ghi đầy đủ mọi byte USB hoặc mọi thao tác quản trị. Nhật ký
lệnh trên trình duyệt chưa có kho audit dài hạn riêng.

Web hiện chưa có màn hình đọc/xóa mọi CSV cũ trên PC, upload dataset hoặc
khôi phục DB. Các công việc đó thực hiện ở máy lưu dữ liệu. Cần lưu cả
phiên dài thì lấy CSV tại `reports/live_monitor/`, không dựa vào nút xuất
bộ đệm. Xem các file gần nhất bằng:

```powershell
Get-ChildItem -LiteralPath current/STM32_Project/reports/live_monitor -Filter 'telemetry_*.csv' |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 10 Name, Length, LastWriteTime
```

Nếu thu thập dataset có nhãn bằng collector, dừng agent để giải phóng COM:

```powershell
python -B current/STM32_Project/scripts/collect_data.py COM8
```

Theo hướng dẫn collector để chọn kịch bản/nhãn. `START/STOP` của collector
là bật/tắt ghi telemetry, không phải lệnh chạy/dừng motor. File dataset có
schema `ms,mV,mA,mW,rpm,label,scenario`; log agent chưa phải dataset có nhãn.
Không dùng kết luận ML để tự thay nhãn thực nghiệm.

## 7. Sao lưu

Sao lưu sau phiên đo quan trọng và trước khi đổi cấu hình/tài khoản/model.
Dự án chưa có tự sao lưu, tự đồng bộ cloud hoặc tự xóa theo số ngày. Chủ
dự án quyết định nơi giữ bản sao và thời gian lưu; giữ raw và bằng chứng đo.

Ví dụ **sao lưu khi agent đã dừng**. Trước hết dừng motor, dừng script/agent
và collector. Không chạy đoạn này khi chương trình còn đang ghi DB/CSV.
Thay `D:\MotorBackups` bằng ổ/thư mục riêng của bạn:

```powershell
$snapshotFolder = Join-Path 'D:\MotorBackups' (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
New-Item -ItemType Directory -Path $snapshotFolder -ErrorAction Stop | Out-Null

$accountDatabase = Join-Path (Get-Location) 'current/.local/motor-auth.sqlite3'
# Nếu cấu hình MOTOR_AUTH_DB riêng, thay biến trên bằng đúng đường dẫn đó.
Copy-Item -LiteralPath $accountDatabase -Destination (Join-Path $snapshotFolder 'accounts.sqlite3') -ErrorAction Stop
Copy-Item -LiteralPath 'current/STM32_Project/data' -Destination (Join-Path $snapshotFolder 'data') -Recurse -ErrorAction Stop
Copy-Item -LiteralPath 'current/STM32_Project/models' -Destination (Join-Path $snapshotFolder 'models') -Recurse -ErrorAction Stop
Copy-Item -LiteralPath 'current/STM32_Project/reports' -Destination (Join-Path $snapshotFolder 'reports') -Recurse -ErrorAction Stop
if (Test-Path -LiteralPath '.env') {
    Copy-Item -LiteralPath '.env' -Destination (Join-Path $snapshotFolder '.env') -ErrorAction Stop
}
Get-ChildItem -LiteralPath $snapshotFolder -Recurse -File |
    Get-FileHash -Algorithm SHA256 |
    Select-Object Path, Hash |
    Export-Csv -LiteralPath (Join-Path $snapshotFolder 'sha256.csv') -NoTypeInformation -Encoding UTF8
Write-Output $snapshotFolder
```

DB backup chứa danh sách user/quyền/băm mật khẩu; `.env` có thể chứa mật
khẩu bootstrap và đường dẫn riêng. Giữ bản sao ở nơi hạn chế quyền đọc,
không đưa lên thư mục web công khai hoặc commit. Giữ thêm phiên bản mã
nguồn/registry tương ứng với bản dữ liệu. Kiểm tra lệnh copy không báo lỗi,
dung lượng và một vài CSV đọc được trước khi coi bản sao là sử dụng được.

Không cần sao lưu `node_modules`, `dist` hoặc file chương trình cloudflared
để giữ phép đo; chúng có thể cài/build lại. Bản lưu URL tạm không làm URL
hoạt động lại sau restart. Không chép DB đang ghi bằng Copy-Item; nếu cần
sao lưu online phải dùng SQLite backup API hoặc công cụ snapshot phù hợp.

## 8. Khôi phục tài khoản hoặc dữ liệu

Chỉ thực hiện khi thật sự cần phục hồi. Dừng motor và toàn bộ agent/
collector trước; giữ thêm bản sao hiện trạng trước khi thay bất kỳ file nào.

1. Chọn đúng thư mục snapshot; kiểm tra file/hashes và ngày phiên cần lấy.
2. Với tài khoản, kiểm tra bản sao `accounts.sqlite3` bằng SQLite trước:

   ```powershell
   python -B -c "import sqlite3; from pathlib import Path; p=Path(r'D:\MotorBackups\THU_MUC_SAO_LUU\accounts.sqlite3').resolve(); c=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True); print(c.execute('PRAGMA integrity_check').fetchone()[0]); c.close()"
   ```

   Thay `THU_MUC_SAO_LUU` bằng thư mục thật; chỉ tiếp tục nếu trả `ok`.
3. Sao lưu DB hiện tại sang tên khác, rồi thay bằng bản đã kiểm tra tại
   đúng `MOTOR_AUTH_DB` đang dùng, hoặc đường dẫn mặc định trong bảng trên.
   Không ghi đè DB khi agent đang chạy. Nếu có file journal/WAL của một
   lần dừng bất thường, cần phục hồi SQLite đúng cách, không tự xóa chúng.
4. Khởi động agent và đăng nhập lại. Mật khẩu/quyền trở về thời điểm backup;
   kiểm tra lại các tài khoản đã từng bị khóa hoặc thu hồi sau thời điểm đó.
5. Với CSV/raw, ưu tiên chép vào thư mục đối chiếu mới để so sánh trước khi
   thay file. Model, scaler, registry và dataset phải cùng phiên bản; không
   chọn file mới nhất theo tên rồi ghép tùy ý.

Sửa `.env` không đổi mật khẩu của DB đã có. Không xóa `.local/` để “làm
mới web”: có thể mất toàn bộ tài khoản/quyền và tạo lại Admin bootstrap.
Đổi giao diện hoặc build lại không đòi xóa DB/log/dataset.

## 9. Lỗi thường gặp

| Hiện tượng | Cách kiểm tra |
|---|---|
| Cổng 8765 bận | Dừng agent cũ, không mở thêm agent tranh cổng |
| URL cũ không mở | Đọc URL mới trong terminal/latest.json; kiểm tra PC/tunnel |
| 502 từ tunnel | Kiểm tra agent còn chạy và log trong `.local/web/` |
| 401 ở API khi chưa login | Đúng cơ chế đóng; đăng nhập tài khoản hiện có |
| 403 hoặc nút bị khóa | Kiểm tra quyền với Admin; quyền không bỏ qua lỗi firmware |
| Nút đổi mật khẩu bị khóa trong menu | Tài khoản thường chưa được cấp `change_password`; lần đổi mật khẩu tạm bắt buộc thực hiện ở màn hình riêng |
| CSV web không đủ cả phiên | Đó là bộ đệm; lấy file dài hạn trong `reports/live_monitor/` |
| Tải lại trang mất sự kiện | Nhật ký trình duyệt không lưu bền; xuất trước khi tải lại |
| Log chỉ có header | Có thể agent chưa nhận telemetry; kiểm tra USB/COM/trạng thái bo |
| Không thấy số đo trên web | Kiểm tra bo/USB/nguồn/firmware, không điền số 0 hoặc bật mô phỏng |
| PowerShell hiển thị chữ lỗi | Giữ `.ps1` UTF-8 BOM và dùng script khởi động hiện hành |

Các thao tác trên là hướng dẫn; tài liệu này không tự dừng phiên Internet,
không sao lưu/xóa/khôi phục dữ liệu và không thay cấu hình phần cứng.
# Cập nhật WEB-005: IoT Monitoring

Ứng dụng hiện tại ở **http://127.0.0.1:8765/iot-monitoring/**, Internet dùng
**https://iot-monitoring.<your-domain>/iot-monitoring/**. Root `/` chuyển hướng
tự động; API vẫn `/api/*`. Tài nguyên được build với base `/iot-monitoring/`.
Hướng dẫn chuẩn mới: [Named/Quick Tunnel](current/dashboard/docs/INTERNET.md),
[Supabase, audit và giới hạn đồng bộ](current/dashboard/docs/CLOUD_DATA.md),
[SQL một lần](current/dashboard/docs/supabase_schema.sql).

SQLite có thêm bảng `audit` lưu nhật ký POST; chỉ Admin đọc 100 sự kiện gần nhất
trên trang quản lý. Bản cloud chỉ là bản sao tùy chọn, có thể thiếu sự kiện khi queue
đầy/restart; tiếp tục sao lưu CSV/SQLite cục bộ theo hướng dẫn bên dưới. Không đưa
key cloud vào frontend. Những URL gốc cũ trong ghi chú bên dưới tự chuyển hướng.

