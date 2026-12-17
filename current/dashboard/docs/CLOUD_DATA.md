# Đồng bộ Supabase và quản lý dữ liệu — WEB-005

## Nguồn dữ liệu

SQLite `current/.local/motor-auth.sqlite3` giữ tài khoản, quyền và bảng `audit`
ghi các POST API thành công/thất bại. Không đồng bộ mật khẩu, hash, cookie hoặc token.
Admin mở **Tài khoản → Quản lý tài khoản → Tải nhật ký và trạng thái cloud** để đọc
100 sự kiện gần nhất và trạng thái hàng đợi. API `/api/admin/audit` chỉ Admin có quyền.
Nhật ký ghi actor (hoặc anonymous), endpoint, username đích/lệnh/tham số được lọc,
HTTP status và ACK/Timeout/Denied/OK. ACK phản ánh chấp nhận lệnh, không chứng minh motor chạy.
Không ghi nội dung trường password/current_password. Đây là nhật ký API, không bao gồm
tác động nút vật lý, mọi thao tác firmware hay sửa DB bằng công cụ bên ngoài.

CSV `current/STM32_Project/reports/live_monitor/telemetry_*.csv` là bản đo cục bộ
đầy đủ theo phiên. RAM UI chỉ giữ 600 mẫu và nhật ký trình duyệt không thay thế CSV/audit.
Supabase là bản sao tùy chọn để truy vấn lịch sử; không trở thành nguồn xác thực/điều khiển.

## Thiết lập

1. Tạo dự án Supabase. Dán toàn bộ `supabase_schema.sql` cùng thư mục vào SQL Editor và Run.
2. Điền `.env` ở gốc repository (không phải file Vite):

   ```dotenv
   SUPABASE_SYNC_ENABLED=true
   SUPABASE_URL=https://<project-ref>.supabase.co
   SUPABASE_SERVICE_ROLE_KEY=<legacy-service_role-JWT>
   SUPABASE_DEVICE_ID=iot-monitoring-pc
   ```

3. Khởi động bằng `start_web.ps1` để nạp các biến. Nếu chạy Python trực tiếp, phải tự đặt
   biến môi trường trước. Biến đã có trong shell được ưu tiên hơn `.env`.
4. Tạo phép đo/lệnh thử trên thiết bị đã được kiểm tra an toàn. Mở trang Admin để tải
   trạng thái cloud, sau đó xem bảng `iot_telemetry`, `iot_audit` trong Supabase.

Sử dụng **legacy service_role JWT** với REST hiện tại. Không dùng `sb_publishable_*`
hoặc nhầm token Cloudflare. `SUPABASE_ANON_KEY` là fallback được nhận nếu không có
service_role, nhưng schema mặc định không cấp quyền anon; cần JWT/policy riêng được
chủ dự án thiết kế. Không giải quyết lỗi RLS bằng cách cho phép đọc/ghi công khai.
Service role bỏ qua RLS và chỉ được giữ trên PC agent; tuyệt đối không đặt trong VITE_*.
[Supabase hướng dẫn bảo vệ key/RLS](https://supabase.com/docs/guides/database/secure-data).

## Cách đồng bộ và giới hạn

Agent chỉ `put_nowait` vào queue tối đa 2.000 sự kiện, worker nền gom tối đa 100
sự kiện/lượt, chờ gom khoảng 0,3 giây, HTTP timeout 5 giây. Khi lỗi, giữ batch và retry
backoff 1→2→4… tối đa 30 giây. UUID + `on_conflict=id`/ignore-duplicates ngăn trùng
khi batch đã đến server nhưng mất phản hồi. Hai bảng nhận payload JSONB nguyên đơn vị:
mV, mA, mW, RPM có dấu; thiếu cảm biến không chuyển thành số 0.

Queue đầy bỏ **sự kiện cloud mới**, tăng `dropped`; CSV/SQLite tiếp tục ghi độc lập.
Queue ở RAM, không bền qua restart; batch/queue chưa gửi có thể mất khi dừng. Không tự
đẩy lại CSV/audit cũ sau downtime. Muốn lịch sử tuyệt đối đầy đủ phải lưu bản cục bộ,
đối chiếu và import phần thiếu thủ công; bản nâng cấp này không hứa giao nhận exactly-once.
`queued` không gồm batch worker đang giữ; `failures` là số lần gửi lỗi từ khi chạy,
`last_sync` là lần gửi thành công gần nhất. Tắt hoặc thiếu cấu hình thì không tạo worker.
Không có truy vấn Supabase trực tiếp từ trình duyệt, không tải cloud history vào biểu đồ trực tiếp.

## Sao lưu, truy vấn và thời hạn lưu

Khi motor đã dừng và xác nhận an toàn, dừng agent trước khi sao chép SQLite để được
bản nhất quán; lưu cả CSV, cấu hình `.env` vào nơi riêng được bảo vệ. Không đưa bản
sao DB, key hoặc CSV nhạy cảm vào Git. Khôi phục DB không khôi phục phiên RAM; cần
đăng nhập lại. Quy trình đầy đủ: [hướng dẫn gốc](../../../HUONG_DAN_WEB_VA_DU_LIEU.md).

Truy vấn tại Supabase SQL Editor:

```sql
select received_at, payload->>'rpm' as rpm, payload->>'quality' as quality
from public.iot_telemetry where device_id = 'iot-monitoring-pc'
order by received_at desc limit 1000;

select received_at, payload from public.iot_audit
order by received_at desc limit 100;
```

Chủ dự án chọn thời hạn lưu theo dung lượng thực tế (10 Hz tương đương 864.000 mẫu/ngày
nếu liên tục). Theo dõi quota; xuất CSV/backup trước khi xóa. Không tự xóa dữ liệu đang
có. Có thể đặt lịch retention trong Supabase sau khi chủ dự án xác định thời hạn;
code không tự bật cron hoặc tạo dịch vụ trả phí.
