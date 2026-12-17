# Kế hoạch bổ sung tầng mạng cho IoT Monitoring

Phạm vi được chủ dự án xác nhận: **giữ STM32 + gateway PC, bỏ qua ESP32 trong
giai đoạn hiện tại**. Tài liệu này ghi kế hoạch; chưa triển khai MQTT hoặc thay firmware.

## Hiện trạng đã có trong mã

- INA219/LCD ↔ STM32: I2C; encoder AB, PWM/GPIO phục vụ đo và điều khiển tại bo.
- STM32 ↔ PC: USB CDC, telemetry CSV, `@STATE`, lệnh có ID và `@ACK`, heartbeat `Q`.
- PC ↔ dashboard `/iot-monitoring/`: HTTP/REST polling, tài khoản và quyền tại agent.
- Internet: script hỗ trợ Quick/Named Tunnel; URL công khai HTTPS, origin HTTP loopback.
- Supabase tùy chọn: HTTPS REST qua worker nền; CSV và SQLite lưu cục bộ.
- Chưa có MQTT trong luồng hiện hành. Adapter WebSocket kế thừa không phải đường chạy
  của dashboard hiện tại. Chưa xác nhận Named Tunnel/Supabase và điều khiển bo đầu-cuối
  bằng phép thử thực trong hồ sơ hiện có.

Căn cứ: `motor_agent.py`, `motor_web.py`, `motor_cloud.py`, `motor_auth.py` trong
`current/STM32_Project/scripts/`; `current/tools/start_web.ps1`;
`src/App.tsx`, `src/hooks/useLiveMonitor.ts` và `supabase_schema.sql` của dashboard.
Xem thêm [biên bản WEB-005](../../../engineering/WEB-005-VERIFICATION.md).

## Thứ tự công việc đề xuất

| Thứ tự | Nội dung cần bổ sung | Kết quả cần có |
|---|---|---|
| 1 — P0 | Hoàn tất xác minh phần cứng/firmware đang mở: DIR, Flash/linker, tham số đo và bảo vệ liên quan. | Hồ sơ phiên bản firmware, đấu dây và kết quả bàn thử; không coi build thành nghiệm thu bo. |
| 2 — P1 | Lập sơ đồ mạng và ranh giới bảo mật từ bo đến trình duyệt/cloud. | Ghi rõ USB, gateway PC, kết nối mạng thực của PC, router, Cloudflare, Supabase, hostname/IP/cổng và chiều kết nối; chưa đo/xác nhận thì ghi VERIFY_REQUIRED. |
| 3 — P1 | Ghi thời điểm gửi/nhận, ID lệnh và bộ đếm lỗi để đo mạng. | RTT, độ trễ readback, tỷ lệ timeout/khung lỗi, thời gian phát hiện lỗi và phục hồi; lưu log làm bằng chứng. |
| 4 — P1 | Kiểm chứng HTTPS, phân quyền, offline và Supabase thực. | Kịch bản thử có kết quả, đối chiếu CSV/SQLite/cloud và chỉ rõ dữ liệu thiếu. |
| 5 — P2 | Sau các P0 còn actionable, bổ sung MQTT tại PC cho telemetry/trạng thái. | Có broker/client thử nghiệm, TLS, ACL, Last Will và đánh giá QoS 0/1. Đây là đề xuất chưa triển khai. |

## MQTT đề xuất: chỉ giám sát, giữ REST để điều khiển

```text
STM32 ↔ USB CDC ↔ Agent PC ↔ HTTPS/REST ↔ Dashboard
                       ├→ CSV / SQLite
                       ├→ HTTPS REST → Supabase (tùy chọn)
                       └→ MQTT qua TLS → Broker → Client giám sát thử nghiệm
                          [nhánh đề xuất, chưa có trong mã]
```

- Dùng lại dữ liệu agent đã phân tích; không mở thêm tiến trình tranh cổng COM.
- Worker/hàng đợi MQTT riêng, có giới hạn; lỗi broker không chặn luồng USB.
- Topic đề xuất: `iot/<device_id>/telemetry` và `iot/<device_id>/status`.
  Payload cần ID thiết bị, sequence, timestamp/nguồn thời gian và chất lượng dữ liệu.
- Broker có xác thực, TLS và ACL theo topic; giữ thông tin xác thực phía PC,
  không commit bí mật, không bỏ kiểm tra chứng chỉ để chạy thử cho qua.
- Thử QoS 0 và QoS 1; dùng sequence/ID để đếm thiếu/trùng. Không coi QoS 1
  là bảo đảm exactly-once đầu-cuối.
- Last Will báo gateway mất kết nối broker, **không có nghĩa motor đã dừng**.
  Client phải xét timestamp/chất lượng để tránh hiển thị dữ liệu cũ như dữ liệu mới.
- Chưa thêm topic điều khiển, MQTT vào firmware, ESP32 hoặc WebSocket mới.
  REST giữ kiểm tra quyền trước queue/USB, ACK và các liên động hiện có.

## Kịch bản đo và tiêu chí kiểm chứng

| Kịch bản | Cần ghi nhận |
|---|---|
| Local và Internet | Ít nhất 100 lệnh an toàn, chẳng hạn đổi PWM khi motor đã dừng; đo RTT ACK và thời gian readback, báo cáo p50/p95/max và số timeout. Chạy motor chỉ sau gate P0, với quy trình bàn thử. |
| Mất Internet nhưng USB còn | Thời gian UI khóa/phục hồi; CSV/USB có tiếp tục không; agent còn gửi Q hay không. Không kỳ vọng đóng tab/logout hoặc mất WAN tự dừng motor. |
| Mất USB hoặc ngừng Q | Tách hai phép thử; giữ MCU được cấp nguồn đúng thiết kế khi kiểm tra watchdog. Đo trạng thái thực và thời gian phản ứng; watchdog remote_owned không đại diện mọi chế độ chạy. |
| Mất cloud/broker | Ngắt 30 giây và thời gian dài hơn dung lượng queue ở tốc độ thử; ghi số đợi, bỏ, thiếu/trùng và thời gian bắt kịp sau reconnect. Restart để xác nhận giới hạn lưu RAM. |
| Phân quyền | 401 khi chưa đăng nhập, 403 khi thiếu quyền; thu hồi quyền lúc lệnh chờ và xác nhận không ghi USB. Với MQTT, thử tài khoản/topic trái ACL khi nhánh này được triển khai. |

Đo RTT bằng đồng hồ monotonic cùng máy. Không lấy UTC PC trừ trực tiếp `ms` từ
STM32; đo sensor-to-screen cần mốc thời gian chung được mô tả rõ. Khi đếm mất mẫu,
loại các giai đoạn firmware chủ động không gửi CSV (dừng/khởi động/bảo vệ).
Ngưỡng đạt theo rubric và yêu cầu vận hành cần chốt trước đo, không tự đặt số để báo cáo đẹp.

Nếu cần lịch sử cloud đầy đủ, đề xuất thêm outbox bền trên đĩa, replay theo UUID
và giới hạn dung lượng, với I/O tách khỏi luồng USB. Hiện queue Supabase ở RAM,
đầy/restart có thể thiếu bản cloud và chưa tự backfill; không ghi tính năng này là đã có.

Phạm vi hoàn thành của lần cập nhật này chỉ là **ghi kế hoạch**. Các hạng mục kỹ thuật
trên chưa được đánh dấu Done và không đóng bất kỳ P0/nghiệm thu phần cứng nào.
