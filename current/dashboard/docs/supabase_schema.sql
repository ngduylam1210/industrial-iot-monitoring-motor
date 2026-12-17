-- Dán toàn bộ vào Supabase SQL Editor. Chỉ agent PC giữ service_role key.
begin;
create table if not exists public.iot_telemetry (
  id uuid primary key,
  device_id text not null,
  received_at timestamptz not null,
  payload jsonb not null
);
create table if not exists public.iot_audit (
  id uuid primary key,
  device_id text not null,
  received_at timestamptz not null,
  payload jsonb not null
);
create index if not exists iot_telemetry_time on public.iot_telemetry(device_id, received_at desc);
create index if not exists iot_audit_time on public.iot_audit(device_id, received_at desc);
alter table public.iot_telemetry enable row level security;
alter table public.iot_audit enable row level security;
revoke all on public.iot_telemetry, public.iot_audit from anon, authenticated;
grant all on public.iot_telemetry, public.iot_audit to service_role;
commit;
-- Mặc định không tạo policy công khai. service_role bỏ qua RLS; không đưa key vào VITE_*.
-- SUPABASE_ANON_KEY được hỗ trợ ở agent nhưng schema này chủ động từ chối anon.
-- Nếu dùng anon, cần thiết kế JWT/policy riêng; KHÔNG mở INSERT/SELECT vô điều kiện.
-- Lịch sử có thể đọc/xuất từ SQL Editor bởi chủ dự án, ví dụ:
-- select received_at, payload from public.iot_telemetry
-- where device_id = 'iot-monitoring-pc' order by received_at desc limit 1000;
-- Sau khi sao lưu và phê duyệt thời hạn lưu trữ, chủ dự án có thể đặt lịch xóa dữ liệu cũ.
