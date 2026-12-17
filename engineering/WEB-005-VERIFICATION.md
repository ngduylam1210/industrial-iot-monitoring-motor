# WEB-005 — IoT Monitoring, Internet và Supabase

Ngày kiểm chứng: 2026-12-14. Trạng thái: VERIFIED_SOFTWARE_PENDING_CLOUD_BENCH_AND_GIT.
Áp dụng task-execution; phạm vi theo yêu cầu chủ dự án, không sửa firmware ở công việc này.
Các thay đổi firmware/thiết kế có sẵn trong working tree được giữ nguyên.

## Đối chiếu và tiêu chí

Đã đối chiếu AGENTS, project_state, backlog, Sprint, ADR, script agent/auth/web,
launcher/cleanup, dashboard, tài liệu vận hành và ảnh ui-ux.jpg. Giữ protocol @STATE v1,
@ACK, M{id} RUN/HALT/PWM/CW/CCW, kiểm tra quyền trước queue/USB, yêu cầu start kèm stop,
reset-alarm chỉ tác động bộ đếm PC và heartbeat Q của agent. Không thay pin/timer,
PPR/calibration/ngưỡng hoặc bổ sung lệnh firmware.

Tiêu chí: brand/base path nhất quán; redirect/query/assets đúng; API/cookie cùng origin;
Named/Quick launcher và PS BOM; optional cloud không chặn USB/local; audit hạn chế Admin;
mất mạng khóa UI và phục hồi; hướng dẫn cấu hình thực tế và giới hạn cloud rõ ràng.

## Kết quả phần mềm

- `python -B -m pytest current/STM32_Project/scripts/tests -q -rs`: **51 PASS, 2 SKIP**,
  32,41 giây. Hai module ARM remote/stall bỏ qua do chưa cài Unicorn; không tính là PASS
  phần cứng. Bao phủ auth/thu hồi/quyền trước queue và USB, ACK, redirect giữ query,
  static traversal, production HTML/assets/manifest ở base path, audit không chứa password,
  timestamp còn sau stale/fault/disconnect và cloud disabled/overflow/slow/retry/routing.
- `node --test --test-isolation=none current/dashboard/tests/core.test.ts`: **15 PASS**.
  Hợp đồng/mock kế thừa vẫn chạy; không phục hồi màn hình demo cho người vận hành.
- `npm.cmd run build` trong current/dashboard: **PASS**, 1.988 modules. Bản cuối
  index.html 1,21 kB, CSS 66,76 kB, main JS 287,73 kB; base /iot-monitoring/.
- `npm.cmd run test:e2e`: **31 PASS**, 42,8 giây, Chrome thật với API giả lập.
  Sau chỉnh H1/metadata cuối, chạy lại ba ca Login 320 px, mất agent/timestamp, mất mạng
  phiên/401: **3 PASS**, 10,8 giây. Toàn suite bao gồm mobile bottom nav, 3D/focus/menu,
  quyền, reset tạm, command feedback và không tự gửi lại lệnh.
- Parser Windows PowerShell **5.1.26100.10248** và BOM **EF-BB-BF**: PASS cả
  start_web.ps1, stop_internet.ps1. Harness launcher stub npm/python: PASS, kiểm tra
  roundtrip tiếng Việt, args, cwd. Harness cleanup: PASS, dừng khớp PID/lệnh và từ chối
  tiến trình không liên quan; toàn bộ Stop-Process được stub, không dừng agent thực.
- Chrome lần đầu sandbox EPERM; chạy lại ngoài sandbox thành công. Không giảm assertion.
- Trình cloudflared portable có hỗ trợ token môi trường TUNNEL_TOKEN; không đặt token
  trong command line tiến trình con. Chưa tạo connector Named thực trong lần kiểm chứng này.

## Phần chưa thể nghiệm thu

Chưa có khóa Cloudflare/Supabase để đăng ký Named Tunnel hoặc ghi vào Postgres thật.
SQL/RLS cung cấp sẵn nhưng chưa chạy trên Supabase. Không tự thay mật khẩu/DB tài khoản
đang dùng, không ghi token giả vào .env, không dừng/khởi động lại agent thực hoặc mở COM
để giả vờ đã có bằng chứng điều khiển bo. Chủ dự án cấu hình rồi kiểm tra qua mạng di động.
Không đổi trạng thái các P0 bàn thử, đặc biệt DIR PB0 và linker/Flash C8 đang chờ xác nhận.
Working tree có thay đổi trước đó, chưa tạo commit; đề xuất `WEB-005: IoT Monitoring base path, named tunnel and optional async cloud sync`.

Supabase là bản sao best-effort: queue 2.000 + batch tối đa 100 trong RAM, đầy thì bỏ
sự kiện cloud mới, restart mất phần chưa gửi, không tự backfill. CSV và SQLite/audit
vẫn là dữ liệu cục bộ cần sao lưu. Không tuyên bố exactly-once hoặc lịch sử cloud đầy đủ.
Đóng tab/logout không dừng motor; agent tiếp tục Q. Dừng và xác nhận @STATE/RPM trước
khi kết thúc dịch vụ. Xem INTERNET.md, CLOUD_DATA.md và ADR-019.
