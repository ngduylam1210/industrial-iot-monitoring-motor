# Kế hoạch nâng cấp hệ thống giám sát động cơ

Trạng thái **PROPOSED**. Kế hoạch này dùng để triển khai theo từng giai đoạn. [Backlog](../backlog.yaml) và [Sprint hiện tại](SPRINT.md) là nơi theo dõi công việc đang thực hiện. P0 của STM32 được ưu tiên. ESP32 và điều khiển qua web thuộc giai đoạn mở rộng sau V1.

## Giai đoạn 1 · Xác nhận phần cứng V1 (#10)

- Đối chiếu clock TIM2 và đo PWM tại PA0 ở vài mức duty. Ghi tần số, duty thực và ảnh oscilloscope so với mục tiêu 20 kHz.
- Kiểm tra IN1/IN2 của DRV8871 khi khởi động, dừng và gặp lỗi. Ghi trạng thái ngõ ra và phản ứng thực của động cơ.
- Thử mất INA219 và lỗi riêng ở lần đọc dòng. Rà soát R-009 vì hàm đọc hiện trả `-1 A` khi lỗi, trong khi điều kiện kiểm tra dùng `i_a < -10 A`. Ghi thời gian đến khi dừng, chỉ báo LCD, bản ghi CDC nếu có và kết quả pass/fail.
- Xác nhận biến thể GA25-370, điện trở `RILIM`, nguồn 12 V và giới hạn thử được chủ dự án duyệt trước khi đo dòng khởi động hoặc kẹt trục.

**Đầu ra** — ảnh phép đo, thông tin board/firmware và kết quả có ngày trong [TEST_LOG](../engineering/TEST_LOG.md). Theo dõi các vấn đề mở trong [RISKS](../engineering/RISKS.md).

## Giai đoạn 2 · Tầng công suất, LTspice và SI/EMI (#4–6)

- Dùng cấu hình board thực để phân tích dòng khởi động, dòng kẹt, dòng RMS và giới hạn DRV8871 theo `RILIM`. Mức 1,3 A là mục tiêu thiết kế. Mức 3,6 A trong datasheet là dòng đỉnh công bố. Ước lượng tổn hao và nhiệt độ mối nối theo tải, điều kiện môi trường và khả năng tản nhiệt của PCB. Kết luận về heatsink dựa trên các điều kiện đó.
- Mô phỏng nguồn 12 V, cầu H và motor trong LTspice. Ghi giả định về điện trở, điện cảm, sức điện động phản kháng và trạng thái cầu H. Xuất điện áp bus, điện áp hai đầu motor và dòng cuộn dây lúc khởi động, ổn định và tắt PWM. Nếu dùng mô hình cầu H tương đương, nêu các chức năng DRV8871 mà mô hình chưa bao quát. Đối chiếu waveform với phép đo khi có.
- INA219 đang đo điện áp bus của V1. Mạch chia áp 12 V vào ADC chỉ đưa vào nếu có yêu cầu thiết kế riêng. Mô phỏng nhánh 5 V/3,3 V khi xác nhận được regulator và tải của board.
- Tính bề rộng đường công suất theo IPC-2152 khi có stackup, độ dày đồng, lớp routing, dòng và mức tăng nhiệt cho phép. Nếu thiếu dữ liệu PCB, ghi giả định và đánh dấu kết quả là ước lượng.
- Encoder A/B hiện có pull-up nội và bộ lọc số TIM3. Kiểm tra kiểu ngõ ra, mức logic và dạng xung khi motor chạy trước khi chọn pull-up ngoài hay RC. Xem cạnh PWM, vòng dòng và dây motor khi phân tích EMI. Cân nhắc ferrite, TVS hoặc snubber theo vị trí và dạng nhiễu đo được. Thay đổi phần cứng cần hạng mục backlog và quyết định riêng.

**Đầu ra** — một Simulation Report ngắn gồm mục tiêu, sơ đồ, giả định, waveform, đối chiếu phép đo và kết luận về dòng, nhiệt, bảo vệ và EMI. [Datasheet DRV8871](https://www.ti.com/lit/ds/symlink/drv8871.pdf) · [LTspice](https://ltspice.analog.com/) · [Hướng dẫn đường dẫn dòng của Altium](https://resources.altium.com/p/right-way-define-pcb-trace-width)

## Giai đoạn 3 · Phân tích log và hỗ trợ kiểm thử (#7–8)

- Tạo một công cụ Python offline đọc `TEST_LOG.md` và CSV `ms,mV,mA,mW,rpm`. Báo lỗi dữ liệu, `ERR`, gián đoạn mẫu và sự kiện theo ngưỡng đã được xác nhận. Kết quả trỏ về tệp, dòng hoặc timestamp gốc.
- Sinh ca kiểm thử biên từ cấu hình điện áp, dòng và RPM. Mỗi ca có điều kiện, kết quả mong đợi và bằng chứng cần thu. Rule xác định pass/fail khi dữ liệu đủ. Isolation Forest có thể xếp hạng đoạn log cần xem. Thiếu dữ liệu hoặc ngưỡng chưa chốt được báo `VERIFY_REQUIRED`.
- Kiểm thử công cụ bằng các ví dụ có kết quả biết trước, gồm log thiếu mẫu, dòng không hợp lệ và lỗi cảm biến. Ghi rõ hạn chế của dữ liệu và phần cần người kiểm tra xác nhận.
- Khi có BOM thật, bổ sung kiểm tra mã nhà sản xuất, footprint, mã tham chiếu trùng và lifecycle từ nguồn hãng. Mô tả tính năng này là prototype kiểm tra theo luật nếu chỉ triển khai rule.

**Đầu ra** — công cụ Python, cấu hình test case và báo cáo mẫu từ log có sẵn.

## Giai đoạn 4 · Kiểm chứng ML và demo dữ liệu thật (#9, #11–12)

- Tổng hợp confusion matrix, precision–recall, FPR và kết quả theo sự kiện từ [hồ sơ V4/V5](../engineering/DATA-001-VERIFICATION.md). Trên tập test lịch sử chung, V4 và V5 phát hiện 2/2 sự kiện. Số mẫu báo nhầm giảm từ 2.126 xuống 121. Việc thay dữ liệu huấn luyện và hiệu chỉnh ngưỡng cùng đóng góp vào kết quả.
- Khi DATA-002 được mở lại, ưu tiên 2–3 phiên độc lập ban đầu với Normal tải vừa. Giữ cố định mô hình và ngưỡng trước khi đánh giá. Báo cảnh báo giả mỗi giờ, tỷ lệ phát hiện theo sự kiện và độ trễ nếu phiên có lỗi được gắn nhãn. Ghi rõ phạm vi dữ liệu và điều kiện thử.
- Demo dashboard chỉ đọc từ COM sau khi xác nhận telemetry, xử lý R-010 về parser `START`/`STOP` và kiểm tra build. Hiển thị V, I, P, RPM và trạng thái mất dữ liệu. Ghi rõ nguồn là COM trực tiếp hoặc phát lại CSV, kèm ngày và ảnh minh chứng. [Hợp đồng dashboard](../current/dashboard/docs/API.md)

## Giai đoạn 5 · Điều khiển qua web bằng ESP32

**Có thể điều khiển qua web mà không cần RS485.** RS485 là lớp truyền tín hiệu giữa hai thiết bị. ESP32 có thể cung cấp HTTP/WebSocket qua Wi-Fi và trao đổi với STM32 bằng **UART logic 3,3 V** nếu hai board ở gần nhau và đường truyền phù hợp. RS485 đáng cân nhắc khi cần đi dây xa hoặc môi trường gần động cơ có nhiễu ảnh hưởng đến UART. [ESP-IDF HTTP Server và WebSocket](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/esp_http_server.html)

```text
Trình duyệt ⇄ Wi-Fi LAN / HTTP + WebSocket ⇄ ESP32 ⇄ UART 3,3 V ⇄ STM32 → DRV8871 → motor
```

- Audit chân và đường nối thực tế, đặc biệt khả năng USART1 PA9/PA10 đang dùng chung với mạch onboard. Với UART trực tiếp, xác nhận mức logic, nối TX sang RX và dùng GND chung. Telemetry V1 hiện dùng USB CDC. Demo qua COM ở giai đoạn 4 có thể dùng PC làm cầu nối chỉ đọc.
- Triển khai telemetry trên ESP32 trước. Sau khi luồng ổn định và chủ dự án duyệt mở rộng, bổ sung lệnh chạy, dừng và đặt duty bằng giao thức riêng có kiểm tra tham số, mã yêu cầu và ACK trạng thái do STM32 trả về. `START`/`STOP` qua USB hiện thuộc giao thức ghi dữ liệu.
- STM32 tiếp tục điều khiển PWM và thực thi bảo vệ tại chỗ. Trước khi bật điều khiển thật, xác nhận trạng thái khi mất Wi-Fi/UART, khi khởi động lại và khi nhận lệnh trễ/trùng. UI cần hiển thị trạng thái chưa xác nhận khi thiếu ACK. Đường dừng tại chỗ phải hoạt động khi gateway mất kết nối.

**Đầu ra** — demo trên LAN, ảnh telemetry, bằng chứng ACK và kết quả thử mất kết nối trước khi mở tính năng điều khiển motor qua web.

## Hạng mục bổ sung cho hồ sơ ứng tuyển (#13–14)

- **Automotive:** Liên hệ phát hiện mất INA219 với yêu cầu trạng thái an toàn và thử nghiệm. So sánh DRV8871 với DRV8871-Q1 ở cấp linh kiện. Dùng ISO 26262 làm tham chiếu khái niệm và ghi CAN/LIN là hướng mở rộng. [Datasheet DRV8871-Q1](https://www.ti.com/lit/ds/symlink/drv8871-q1.pdf) · [ISO 26262](https://www.iso.org/publication/PUB200262.html)
- **Cadence:** Nếu phù hợp vị trí ứng tuyển, vẽ khối nguồn/driver trong OrCAD X và lưu schematic, kết quả ERC và BOM làm minh chứng thực hành. [Cadence Academic Center](https://resources.academic.cadence.com/academic-home-page)
