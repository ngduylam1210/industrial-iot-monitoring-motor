# Hợp đồng API động cơ

## USB CDC trên màn hình chính

Vite chuyển tiếp hai endpoint local sang motor agent ở `127.0.0.1:8765`.

- `GET /api/motor/live` trả trạng thái kết nối, cổng COM, trạng thái PB13, mẫu mới
  nhất và lịch sử gần đây. Telemetry dùng `ms,mV,mA,mW,rpm`. Kết quả AI gồm
  `decision_function`, `threshold`, `consecutive`, `anomaly_seconds` và `alarm`
  (`NORMAL`, `ANOMALY`, `ML_OFF` hoặc `null` khi chưa chấm được).
- `POST /api/motor/reset-alarm` với header `X-Motor-Agent: 1` xóa bộ đếm trên PC.
  Agent chỉ gửi `Q\n` qua CDC để đăng ký luồng dữ liệu và `@STATE`.

## WebSocket tùy chọn cho trang demo

## 1. Ranh giới trách nhiệm

`MotorTransport` trong `src/types/motor.ts` là giao diện dùng chung. Bộ mô phỏng và WebSocket thực cùng thực hiện giao diện này. Giao diện chỉ đổi trạng thái động cơ sau khi nhận trạng thái/ACK từ bộ chuyển tiếp; không coi thao tác nhấn nút là lệnh đã hoàn tất.

Đây là **giao thức đề xuất cho máy chủ mới**, chưa phải giao thức mà STM32 hiện tại hỗ trợ. Không có thay đổi firmware trong hạng mục dashboard.

## 2. Cấu hình

```dotenv
VITE_MOTOR_TRANSPORT=websocket
VITE_MOTOR_WS_URL=wss://dia-chi-may-chu.example/motor
```

Máy chủ cần kiểm tra nguồn truy cập, xác thực người vận hành theo môi trường triển khai và gửi dữ liệu cho đúng thiết bị. Không đưa mật khẩu vào biến `VITE_*`. Dashboard tĩnh không có máy chủ REST đi kèm.

## 3. Bản tin trạng thái

Sau khi mở kết nối, máy chủ phải gửi ngay trạng thái đầy đủ. Trước khi có trạng thái xác nhận và dữ liệu mới, dashboard khóa các lệnh vận hành thông thường.

```json
{
  "type": "state",
  "payload": {
    "status": "stopped",
    "mode": "manual",
    "direction": "cw",
    "targetDuty": 65,
    "emergencyLatched": false,
    "fault": null,
    "startedAt": null
  }
}
```

- `status`: `running`, `paused`, `stopped`, `fault`.
- `mode`: `manual`, `auto`, `test`; `test` trên thiết bị thực không bật chức năng tạo lỗi của bộ mô phỏng.
- `direction`: `cw`, `ccw`.
- `targetDuty`: giá trị đặt 0–100%; khác với PWM đầu ra khi động cơ đang dừng.
- `fault`: `null`, `overcurrent`, `sensor`.
- `startedAt`: thời gian bắt đầu chạy theo epoch mili giây hoặc `null`.

## 4. Bản tin phép đo

```json
{
  "type": "reading",
  "payload": {
    "timestamp": 1794100000000,
    "sequence": 1234,
    "voltage": 12.04,
    "current": 215.3,
    "power": 2.592,
    "rpm": 148,
    "duty": 65,
    "simulated": false
  }
}
```

| Trường        | Đơn vị / ý nghĩa                                                               |
| ------------- | ------------------------------------------------------------------------------ |
| `timestamp`   | Epoch mili giây để căn cửa sổ trên trình duyệt; gateway phải đồng bộ thời gian |
| `sequence`    | Số thứ tự nguyên tăng dần trong phiên để phát hiện thiếu mẫu                   |
| `voltage`     | V                                                                              |
| `current`     | mA                                                                             |
| `power`       | W                                                                              |
| `rpm`         | Vòng/phút có dấu theo chiều quay                                               |
| `duty`        | PWM đầu ra thực tế 0–100%; không suy đoán từ RPM                               |
| `simulated`   | Bộ chuyển tiếp WebSocket luôn đánh dấu dữ liệu thực là `false`                 |

Các kênh `voltage`, `current`, `power`, `rpm` chấp nhận `null`. Không gửi
chuỗi `ERR`, `NaN`, `Infinity` hoặc số 0 thay lỗi đo. Luồng đo quá 2,5 giây
không có dữ liệu mới sẽ bị đánh dấu cũ.

Máy chủ phải công bố mất cảm biến trong `state.fault` và gửi `null` cho kênh bị lỗi. Nếu gói tin sai cấu trúc, dashboard loại bỏ và ghi cảnh báo; không thay bằng số 0.

## 5. Lệnh và ACK

Dashboard gửi:

```json
{
  "type": "command",
  "id": "ma-yeu-cau-duy-nhat",
  "command": { "type": "duty", "value": 70 }
}
```

Các lệnh:

```json
{ "type": "start" }
{ "type": "pause" }
{ "type": "stop" }
{ "type": "reset" }
{ "type": "duty", "value": 70 }
{ "type": "direction", "value": "cw" }
{ "type": "mode", "value": "manual" }
```

Khi phần cứng đã xác nhận kết quả, máy chủ trả:

```json
{
  "type": "ack",
  "id": "ma-yeu-cau-duy-nhat",
  "ok": true,
  "state": {
    "status": "stopped",
    "mode": "manual",
    "direction": "cw",
    "targetDuty": 70,
    "emergencyLatched": false,
    "fault": null,
    "startedAt": null
  }
}
```

Khi bị từ chối:

```json
{
  "type": "ack",
  "id": "ma-yeu-cau-duy-nhat",
  "ok": false,
  "error": "Động cơ phải dừng trước khi đổi chiều."
}
```

Dashboard chờ ACK tối đa 3 giây. Hết thời gian chờ có nghĩa kết quả **chưa xác định**; không tự gửi lại lệnh khởi động. Máy chủ cần khử trùng theo `id`, giữ thứ tự lệnh và ưu tiên dừng khẩn hơn mọi lệnh đang chờ. `reset` chỉ xóa khóa khi đã đủ điều kiện; không tự khởi động động cơ.

Lệnh `inject` chỉ có trong bộ mô phỏng và bị bộ chuyển tiếp WebSocket từ chối.

## 6. Chuyển đổi dữ liệu STM32 hiện tại

Luồng USB CDC trong mã nguồn hiện có dùng:

```text
ms,mV,mA,mW,rpm
```

Gateway cần đổi `mV / 1000 → voltage`, giữ nguyên `mA → current`, đổi `mW / 1000 → power`. Thời gian `ms` của STM32 là thời gian từ lúc khởi động, không phải epoch; gateway phải chuyển sang cùng miền thời gian với trình duyệt và bảo toàn thời gian gốc trong bản ghi máy chủ nếu cần phân tích.

Luồng CSV hiện chưa cung cấp đầy đủ `sequence`, `duty`, `mode`, `motor status` và ACK điều khiển. Không được suy đoán các trường này từ một mẫu dòng điện. Cần hoàn thiện giao thức thiết bị/gateway trong một hạng mục được duyệt trước khi bật điều khiển phần cứng thật.

Chuỗi USB `START`/`STOP` hiện bật/tắt **ghi dữ liệu**, không đồng nghĩa khởi động/dừng khẩn động cơ. Các lệnh AI `A`/`N` cũng không thay thế giao thức điều khiển tổng quát.

## 7. Kiểm tra trước khi thay bộ mô phỏng

1. Nhận được trạng thái ban đầu đúng với thiết bị đang dừng.
2. V/I/P đúng đơn vị, thời gian và chiều RPM đúng quy ước.
3. Mất INA219 được biểu diễn thành lỗi riêng, với các phép đo thiếu hiển thị `—`.
4. ACK khởi động, tạm dừng, dừng và đặt lại đúng trạng thái đã đo.
5. Dừng khẩn ưu tiên lệnh khởi động đang chờ; ACK cũ không được làm thiết bị chạy lại.
6. Mất kết nối không được báo động cơ thực đã dừng nếu chưa có xác nhận. Firmware/gateway phải có chính sách độc lập khi mất liên lạc.
7. Ngưỡng được cài trên dashboard chỉ phục vụ hiển thị. Chúng không thay đổi giới hạn bảo vệ phần cứng.
